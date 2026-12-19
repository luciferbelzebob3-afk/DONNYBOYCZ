# Automatická vydání DONNY BOY CZ

Řídicí workflow `.github/workflows/sync-unleashed.yml` sleduje poslední stabilní
GitHub Release projektu DarkFlippers/unleashed-firmware. Kontrola běží každých
pět minut mimo celou hodinu; GitHub může plánovaný běh opozdit. Okamžitý upstream
webhook není připojen. Podporované ruční spuštění: Actions → DONNY BOY CZ –
automatické stabilní vydání → Run workflow. Oprávněný relay může použít
`repository_dispatch` s typem `unleashed-stable-release`.

Navazující fáze jsou příprava → samostatná analýza → samostatný překlad →
samostatný build → publikace → explicitní nasazení a ověření GitHub Pages.
Celý řetězec používá společný zámek, přesná SHA a jednu rezervovanou patch verzi.
Push nebo release vytvořený `GITHUB_TOKEN` nemusí spustit další workflow;
proto jsou návaznosti vyjádřené přes `needs` a `workflow_call`.

## Trvalá evidence

- `pending.json`: upstream release ID, tag, SHA, společný základ a rezervovaná verze.
- `memory.json`: původní celé literály, české překlady a kontext jejich použití.
- `analysis.json`: úplný seznam nových literálů, klasifikace a otisky zdrojů.
- `translation-report.json`: počty nových, znovu použitých a technických řetězců.
- `completed.json`: zapisuje se teprve po publikaci a ověření živého webu.
- `reviewed.json`: ručně posouzené položky podle přesné identity zdroje a kontextu.
- `upstream-notes-cs.json`: ověřené české přehledy změn podle upstream SHA.
- `templates/`: společné šablony aktuálního README a webu; historii nepřepisují.

Integrační větev `automation/stable-release` uchovává nedokončený výsledek.
Při selhání se vydání neoznačí za dokončené. Opakovaný běh navazuje na stejnou
verzi. Po publikaci se opakuje pouze aktualizace webu, bez nového buildu.
Pokud do větve `dev` přibyly jen změny README nebo webu, příprava je při
dalším běhu připojí k dosud nezveřejněnému kandidátovi bez konceptu vydání,
pokud se dají sloučit bez konfliktu. Změny zdrojů nebo konflikt vyžadují nové
ověření. Staré koncepty a publikovaná vydání se tím nepřepisují.

Pokud stabilní tag proti základu nezměnil žádný soubor mimo evidenci přípravy,
příprava vypíše `no_source_changes=true` a úspěšně skončí bez analýzy, překladu,
buildu nebo nového releasu. Záznam zůstává na integrační větvi. Další odlišné
stabilní vydání se zpracuje z aktuální větve `dev` a předchozí kandidát zůstane
v historii.

## Distribuce a web

Build a tag používají stejný commit a verzi. Povinné jsou firmware DFU, updater
DFU, aktualizační TGZ a metadata. Ověřuje se struktura archivů a SHA-256, včetně
serverových digestů nahraných souborů. Zveřejněné tagy a soubory se nepřepisují.

Jediný v repozitáři doložený vlastní web je
https://luciferbelzebob3-afk.github.io/DONNYBOYCZ/ (zdroj `site/`).
Metadata aktuálního vydání jsou v `site/release.json`. README, jeho odznaky,
odkazy, šablona chyb a index webu se aktualizují společně. Nové fyzické testování
se nepředpokládá na základě výsledku staršího vydání 1.0.1.

## Ověření logiky

```bash
python -m unittest discover -s .github/tests -p 'test_*.py' -v
```

Diagnostické artefakty patří vždy ke konkrétnímu ID a pokusu workflow. Síťové
chyby se nezaměňují za stav „žádná aktualizace“. Koncept vydání lze doplnit,
zveřejněné vydání zůstává při chybě webu dostupné.
