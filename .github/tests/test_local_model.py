import io
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import Mock,patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts/donny'))
import local_inference as local
import model_runtime as runtime
import pipeline
from localization import ModelDeferred, array_schema, validate_json

SCHEMA={'type':'object','properties':{'ok':{'type':'boolean'}},'required':['ok'],'additionalProperties':False}

def response(value=None,finish='stop'):
    return io.BytesIO(json.dumps({'choices':[{'finish_reason':finish,'message':{'content':json.dumps(value if value is not None else {'ok':True})}}]}).encode())

class LocalModelTests(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory();self.addCleanup(folder.cleanup)
        self.root=Path(folder.name)
        self.cache=self.root/'cache.json'
        env=patch.dict(os.environ,{'LOCAL_MODEL_CACHE_PATH':str(self.cache),'OPENAI_API_KEY':'must-not-use','GEMINI_API_KEY':'must-not-use'},clear=True)
        env.start();self.addCleanup(env.stop)
        self.config=runtime.lock_config()

    def test_local_schema_response_and_persistent_cache(self):
        opener=Mock();opener.open.return_value=response()
        with patch.object(local,'ensure_server',return_value=('http://127.0.0.1:8765/v1/chat/completions',self.config)) as ensure,patch.object(local.urllib.request,'build_opener',return_value=opener):
            self.assertEqual(local.model_json('check',[],SCHEMA),{'ok':True})
            req=opener.open.call_args.args[0]
            self.assertEqual(req.full_url,'http://127.0.0.1:8765/v1/chat/completions')
            self.assertNotIn('authorization',{k.lower():v for k,v in req.header_items()})
            self.assertNotIn('must-not-use',req.data.decode())
            self.assertEqual(json.loads(req.data)['response_format']['json_schema']['schema'],SCHEMA)
            self.assertEqual(local.model_json('check',[],SCHEMA),{'ok':True})
            self.assertEqual(ensure.call_count,1)
            self.assertEqual(opener.open.call_count,1)
        self.assertNotIn('must-not-use',self.cache.read_text())

    def test_cannot_redirect_inference_to_remote_provider(self):
        for endpoint in ['https://api.openai.com/v1/chat/completions','http://example.com/v1/chat/completions','http://127.0.0.1:8765/v1/chat/completions?redirect=cloud']:
            with patch.object(local,'ensure_server',return_value=(endpoint,self.config)),patch.object(local.urllib.request,'build_opener') as opener:
                with self.assertRaises(RuntimeError):local.model_json('check',[],SCHEMA)
                opener.assert_not_called()
        self.assertIsNone(local.NoRedirect().redirect_request(None,None,302,'',{},'https://example.com'))

    def test_output_truncation_or_invalid_schema_cannot_be_cached(self):
        for answer in [response(finish='length'),response({'ok':'wrong'})]:
            opener=Mock();opener.open.return_value=answer
            with patch.object(local,'ensure_server',return_value=('http://127.0.0.1:8765/v1/chat/completions',self.config)),patch.object(local.urllib.request,'build_opener',return_value=opener):
                with self.assertRaises(RuntimeError):local.model_json('check',[],SCHEMA)
                self.assertFalse(self.cache.exists())

    def test_batch_schema_binds_exact_ids_and_count(self):
        schema={'type':'object','properties':{'items':{'type':'array','items':{'type':'object','properties':{'id':{'type':'string'}}}}}}
        bounded=local.bounded_schema([{'id':'a'},{'id':'b'}],schema)
        self.assertEqual(bounded['properties']['items']['minItems'],2)
        self.assertEqual(bounded['properties']['items']['maxItems'],2)
        self.assertEqual(bounded['properties']['items']['items']['properties']['id']['enum'],['a','b'])
        self.assertNotIn('minItems',schema['properties']['items'])
        with self.assertRaises(ValueError):local.bounded_schema([{'id':'a'},{'id':'a'}],schema)

    def test_czech_accents_only_are_normalized(self):
        self.assertEqual(local.ascii_czech('"Ulož číslo: %lu\\n"'),'"Uloz cislo: %lu\\n"')
        self.assertEqual(local.ascii_czech('"✓"'),'"✓"')

    def test_program_preserves_format_and_controls_without_model_reproduction(self):
        plan=local.literal_plan({'id':'a','source':'"File %s not found\\r\\n"','limit':32})
        self.assertEqual(plan['fragments'],['File','not found'])
        self.assertEqual(local.render_literal(plan,['Soubor','nenalezen']),'"Soubor %s nenalezen\\r\\n"')
        with self.assertRaises(ValueError):local.render_literal(plan,['Soubor %u','nenalezen'])

    def test_escaped_quotes_and_trailing_punctuation_stay_fixed(self):
        plan=local.literal_plan({'id':'a','source':'"Message: \\\"Hello\\\"!"','limit':48})
        self.assertEqual(plan['fragments'],['Message','Hello'])
        self.assertEqual(local.render_literal(plan,['Zprava','Ahoj']),'"Zprava: \\\"Ahoj\\\"!"')

    def test_per_item_character_budgets_are_enforced(self):
        schema=array_schema({'id':{'type':'string'},'translation':{'type':'string'}})
        bound=local.bounded_schema([{'id':'a','source':'"Save"','limit':6},
                                    {'id':'b','source':'"Value\\n"','limit':12}],schema)
        validate_json({'items':[{'id':'a','translation':'"Ulozit"'},{'id':'b','translation':'"Hodnota\\n"'}]},bound)
        with self.assertRaises(ValueError):
            validate_json({'items':[{'id':'a','translation':'"Velmi dlouhy preklad"'},{'id':'b','translation':'"Hodnota\\n"'}]},bound)

    def test_invalid_format_is_repaired_once_and_then_validated(self):
        data=[{'id':'a','source':'"Value: %lu\\n"','limit':24}]
        schema=array_schema({'id':{'type':'string'},'translation':{'type':'string'}})
        opener=Mock()
        opener.open.side_effect=[response({'items':[{'id':'a','parts':['Hodnota %u']}]}),
                                 response({'items':[{'id':'a','parts':['Hodnota']}]})]
        with patch.object(local,'ensure_server',return_value=('http://127.0.0.1:8765/v1/chat/completions',self.config)),patch.object(local.urllib.request,'build_opener',return_value=opener):
            answer=local.model_json('translate',data,schema)
            self.assertEqual(answer['items'][0]['translation'],'"Hodnota: %lu\\n"')
            self.assertEqual(opener.open.call_count,2)

    def test_bad_repair_cannot_loop_or_allow_publication(self):
        data=[{'id':'a','source':'"Value: %lu\\n"','limit':24}]
        schema=array_schema({'id':{'type':'string'},'translation':{'type':'string'}})
        opener=Mock()
        opener.open.side_effect=[response({'items':[{'id':'a','parts':['Hodnota %u']}]}),
                                 response({'items':[{'id':'a','parts':['Hodnota %u']}]})]
        with patch.object(local,'ensure_server',return_value=('http://127.0.0.1:8765/v1/chat/completions',self.config)),patch.object(local.urllib.request,'build_opener',return_value=opener):
            with self.assertRaises(RuntimeError):local.model_json('translate',data,schema)
            self.assertEqual(opener.open.call_count,2)
            self.assertFalse(self.cache.exists())

    def test_unavailable_runtime_defers_without_external_fallback(self):
        with patch.object(local,'ensure_server',side_effect=runtime.RuntimeUnavailable('download failed')),patch.object(local.urllib.request,'build_opener') as opener:
            with self.assertRaises(ModelDeferred):local.model_json('check',[],SCHEMA)
            opener.assert_not_called()

    def test_wrong_running_model_is_rejected(self):
        wrong=dict(self.config,model_sha256='wrong')
        with patch.object(local,'ensure_server',return_value=('http://127.0.0.1:8765/v1/chat/completions',wrong)):
            with self.assertRaises(RuntimeError):local.model_json('check',[],SCHEMA)

    def test_headless_runtime_disables_remote_prebuilt_ui(self):
        config = dict(self.config, runtime_repository='https://example.invalid/llama.cpp.git',
                      runtime_commit='pinned-commit')
        binary = self.root/'llama.cpp/build/bin/llama-server'

        def fake_run(command, **kwargs):
            if command[:2] == ['cmake', '--build']:
                binary.parent.mkdir(parents=True, exist_ok=True)
                binary.write_bytes(b'fake server')
            return Mock(returncode=0)

        with patch.object(runtime.subprocess, 'run', side_effect=fake_run) as run:
            self.assertEqual(runtime.build_runtime(config, self.root), binary)

        configure = next(call.args[0] for call in run.call_args_list
                         if call.args[0][:2] == ['cmake', '-S'])
        self.assertIn('-DLLAMA_USE_PREBUILT_UI=OFF', configure)

    def test_pinned_weights_have_to_match_sha256(self):
        p=self.root/'weights.gguf';p.write_bytes(b'bad model')
        self.assertFalse(runtime.verify_model(p,self.config['model_sha256']))
        bad=dict(self.config,model_file='bad.gguf',model_sha256='0'*64)
        with patch.object(runtime.urllib.request,'urlopen',return_value=io.BytesIO(b'bad model')):
            with self.assertRaisesRegex(RuntimeError,'SHA-256'):runtime.download_model(bad,self.root)
        self.assertFalse((self.root/'models/bad.gguf').exists())
        self.assertFalse((self.root/'models/bad.download').exists())

    def test_checkpoint_persists_completed_batches_and_retry_time(self):
        root=self.root
        (root/'pending.json').write_text('{}')
        (root/'model-cache.json').write_text('{}')
        deferred=ModelDeferred('quota',900)
        with patch.object(pipeline,'ROOT',root),patch.object(pipeline,'commit',return_value='checkpoint') as commit,patch.object(pipeline,'push_candidate') as push,patch.object(pipeline,'output'):
            pipeline.checkpoint_model('analyze',deferred)
            self.assertEqual(json.loads((root/'deferred.json').read_text())['retry_at'],deferred.retry_at)
            self.assertIn('.donny/model-cache.json',commit.call_args.args[1])
            self.assertIn('.donny/deferred.json',commit.call_args.args[1])
            push.assert_called_once()

    def test_scheduled_run_waits_until_quota_resets(self):
        pending=dict(version='1.0.3',upstream_sha='upstream',base_sha='base')
        deferred=dict(stage='analyze',retry_at=int(time.time())+900)
        def git(*args,**kwargs):
            if args==('rev-parse','FETCH_HEAD^{commit}'):return 'upstream'
            if args==('rev-parse','HEAD'):return 'base'
            if args==('rev-parse','FETCH_HEAD'):return 'candidate'
            return ''
        def read(ref,path):
            return json.dumps(pending) if path.endswith('pending.json') else json.dumps(deferred)
        def api(path,*args,**kwargs):
            if path.endswith('/releases/latest'):return dict(tag_name='unlshd-094',draft=False,prerelease=False)
            if '/branches/' in path:return dict(commit=dict(sha='candidate'))
            raise AssertionError(path)
        with patch.object(pipeline,'ROOT',self.root),patch.object(pipeline,'git',side_effect=git),patch.object(pipeline,'api',side_effect=api),patch.object(pipeline,'find_release',return_value=None),patch.object(pipeline,'read',side_effect=read),patch.object(pipeline,'candidate_has_no_source_changes',return_value=False),patch.object(pipeline,'push_candidate') as push,patch.object(pipeline,'output') as out:
            pipeline.prepare()
            out.assert_called_once_with(changed=False,deferred=True,retry_at=deferred['retry_at'])
            push.assert_not_called()


class SourceSyntaxSafetyTests(unittest.TestCase):
    def facts(self, code, literal):
        from localization import source_constraints, literals
        item = next(x for x in literals(code) if x['literal'] == literal)
        return source_constraints(code, item)

    def test_neighboring_ui_does_not_turn_log_or_file_key_into_ui(self):
        code = 'popup_set_text(p, "Visible"); FURI_LOG_E(TAG, "Write failed"); flipper_format_write_string_cstr(ff, "Protocol", name);'
        self.assertIn('technical', self.facts(code, '"Write failed"'))
        self.assertIn('technical', self.facts(code, '"Protocol"'))
        self.assertNotIn('technical', self.facts(code, '"Visible"'))

    def test_pure_format_is_technical_but_human_label_is_not(self):
        self.assertIn('technical', self.facts('snprintf(b,n,"%s",s);', '"%s"'))
        self.assertNotIn('technical', self.facts('snprintf(b,n,"Value: %lu",n);', '"Value: %lu"'))

    def test_known_buffer_reserves_terminating_nul(self):
        code = 'char text[24]; snprintf(text, sizeof(text), "%s", "Read failed");'
        self.assertEqual(self.facts(code, '"Read failed"'), {'max_bytes': 23})

    def test_uncertain_buffer_flow_does_not_invent_a_limit(self):
        for code in ['char text[24]; snprintf(text, capacity, "%s", "Read failed");',
                     'char text[24]; snprintf(text, sizeof(text), "%s/%s", "Read failed", other);',
                     '/* char text[24]; */ snprintf(text, sizeof(text), "%s", "Read failed");',
                     'char text[24]; { char text[8]; snprintf(text, sizeof(text), "%s", "Read failed"); }']:
            self.assertNotIn('max_bytes', self.facts(code, '"Read failed"'))


if __name__=='__main__':unittest.main()
