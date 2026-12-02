"""Check readable Czech help and unchanged SIM800 wire protocol without a build."""
import ast
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
UPSTREAM = '789ec24e18b20f4bba9fd0873ce5f668b832bcb0'
LITERAL = re.compile(r'"(?:\\.|[^"\\])*"')


def font_widths(name):
    source = (ROOT/'lib/u8g2/u8g2_fonts.c').read_text(encoding='latin1')
    block = re.search(r'const uint8_t '+name+r'\[\d+\].*?=\s*'
                      r'((?:"(?:\\.|[^"\\])*"\s*)+);', source, re.S)[1]
    data = b''.join(ast.literal_eval(s).encode('latin1') for s in LITERAL.findall(block))
    result, pos = {}, 23
    offset, bits = sum(data[4:8]), data[8]
    while data[pos+1]:
        size = data[pos+1]
        glyph = int.from_bytes(data[pos+2:pos+size], 'little')
        result[chr(data[pos])] = ((glyph >> offset) & ((1 << bits)-1)) - (1 << (bits-1))
        pos += size
    return result


def array_strings(source, name):
    block = re.search(name+r'\[.*?\]\s*=\s*\{(.*?)\};', source, re.S)[1]
    groups = re.split(r',\s*(?="|$)', block.strip())
    return [''.join(ast.literal_eval(s) for s in LITERAL.findall(g))
            for g in groups if g.strip()]


class Sim800LocalizationTests(unittest.TestCase):
    def test_help_fits_native_fonts_and_display(self):
        source = (ROOT/'applications/system/sim800/views/sim800_howto_view.c').read_text()
        count = int(re.search(r'#define SIM800_HOWTO_PAGES (\d+)', source)[1])
        for array, font, limit in [
            ('sim800_howto_titles', 'u8g2_font_helvB08_tr', 88),
            ('sim800_howto_text', 'u8g2_font_haxrcorp4089_tr', 124),
        ]:
            widths = font_widths(font)
            values = array_strings(source, array)
            self.assertEqual(len(values), count)
            for page, value in enumerate(values):
                with self.subTest(array=array, page=page):
                    for line in value.split('\n'):
                        self.assertLessEqual(sum(widths[c] for c in line), limit, line)
                    if array.endswith('text'):
                        self.assertLessEqual(len(value.splitlines()), 5)

    def test_modem_commands_and_response_tokens_are_unchanged(self):
        prefix = ROOT/'applications/system/sim800'
        def wire_tokens(text):
            return [s for s in LITERAL.findall(text)
                    if s.startswith(('"AT', '"+')) or s in (
                        '"OK"', '"ERROR"', '"READY"', '"RING"', '"BUSY"',
                        '"SEND OK"', '"SEND FAIL"', '"NO CARRIER"',
                        '"NO ANSWER"', '"NO DIALTONE"', '"UNDER"')]
        # Restrict to UART/parsing helpers: translated UI headers such as
        # "AT terminal" live in scenes and are intentionally not wire tokens.
        for path in [prefix/'sim800_app.c', *sorted((prefix/'helpers').glob('*.c'))]:
            relative = path.relative_to(ROOT).as_posix()
            result = subprocess.run(['git', 'show', UPSTREAM+':'+relative],
                                    cwd=ROOT, text=True, capture_output=True)
            if result.returncode:
                self.skipTest('Pinned upstream history is unavailable in this checkout')
            with self.subTest(path=relative):
                self.assertEqual(wire_tokens(result.stdout), wire_tokens(path.read_text()))


if __name__ == '__main__':
    unittest.main()
