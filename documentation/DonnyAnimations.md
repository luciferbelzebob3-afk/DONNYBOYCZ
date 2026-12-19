# DONNY BOY CZ — patnáct animací

Výchozí kolekce motivu DARK SIGNAL obsahuje osm scén Donny Boye, tři
automobilové scény a čtyři cinematic scény. Původní kolekce animací Unleashed se už nebalí.

| Název | Složka v `/ext/dolphin` | Snímky / rychlost |
| --- | --- | --- |
| Kapuce | `DB_DS_Kapuce_128x64` | 32 / 8 fps |
| Vysílání | `DB_DS_Vysilac_128x64` | 32 / 8 fps – DONNY BOY opřený zády o levou hranu, hlava s kapucí lehce skloněná |
| Radar | `DB_DS_Radar_128x64` | 32 / 8 fps |
| DONNY BOY | `DB_DS_Logo_128x64` | 32 / 8 fps |
| Dech a pohled | `DB_Kluk_Dech_128x64` | 40 / 10 fps |
| Matrix | `DB_Kluk_Matrix_128x64` | 40 / 10 fps |
| Kluk ve stínu | `DB_Kluk_Stin_128x64` | 40 / 10 fps |
| Prostorová kapuce | `DB_Kluk_3D_128x64` | 40 / 10 fps |
| Auto – předek/zadek | `DB_Auto_Noc_128x64` | 8 / 6 fps – odlišená přední a zadní část |
| Přístrojová deska | `DB_Auto_Budiky_128x64` | 8 / 6 fps |
| Noční jízda | `DB_Auto_Jizda_128x64` | 8 / 6 fps |

Všech 376 snímků má 128 × 64 pixelů a 1bitové barvy. Horních 13 řádků je
ponechaných stavovému pruhu. Smyčka původních osmi animací trvá 4 sekundy;
automobilové scény mají 8 snímků při 6 fps, tedy přibližně 1,33 sekundy na smyčku.
Vybraná animace se přehrává 12 sekund. Výběr je náhodný a může vybrat stejnou scénu opakovaně.
Všechny jsou povolené na úrovních 1–3 a v rozsahu nálady 0–14.

Všechny postavy používají vzhled Android ikony: kapuce, černý obličej a dvě svislé oči bez úst. Vysílání používá samostatnou 32snímkovou pózu opřenou o levou hranu. Matrix používá padající sloupce pixelových znaků a postavu v kapuci s brýlemi.
Prostorová kapuce má perspektivní otáčení jednoduchého modelu a paralaxu;
zařízení přehrává předem vykreslené bitmapy, nikoli 3D engine.
Starší chůze ani nasazování kapuce nejsou součástí této kolekce.

[Náhledy animací a motivu](https://luciferbelzebob3-afk.github.io/DONNYBOYCZ/)

Barva náhledů pouze napodobuje podsvícení. Skutečný displej je monochromatický.

## Instalace

1. Zálohuj data Flipperu, vlastní `/ext/dolphin` a nastavení plochy.
2. Z příslušného vydání stáhni soubor `flipper-z-f7-update-<verze>.tgz`.
3. Použij aktualizaci ze souboru přes qFlipper. Aktualizační balíček obsahuje
   firmware, aktualizátor a SD prostředky se všemi patnácti animacemi.
4. Nech dokončit i instalaci SD prostředků. Samotné nahrání DFU animace na SD
   nedoplní. Po restartu jsou naše animace výchozí, bez dalšího nastavování.

Při použití vlastního manifestu jej zálohuj a případné vlastní záznamy po
aktualizaci sluč s novým manifestem; aktualizátor spravuje systémové prostředky.
Vestavěný DONNY BOY DARK SIGNAL zůstává dostupný bez SD a při chybě načtení.
Systémová upozornění a zvýšení úrovně mají nadále přednost před běžnou plochou.
Zamykací obrazovka a PIN se nemění.

Pro návrat použij původní firmware a zálohované prostředky. Při přechodu na
firmware před motivem DARK SIGNAL dodrž i [obnovu nastavení plochy](https://github.com/luciferbelzebob3-afk/DONNYBOYCZ/blob/dev/documentation/DarkSignal.md).

## Zdroj a kontrola

Zdrojové PNG a metadata jsou přímo v `assets/dolphin/external`. Standardní
`DolphinExtBuilder` je při sestavení převede do `.bm` a zahrne do SD prostředků.
Výběr plochy již nevrací vždy jednu původní animaci: pokud jsou v manifestu
dostupné nové scény, přednostně losuje mezi nimi. Instalační manifest nyní
obsahuje pouze těchto patnáct scén. Při chybě načtení použije vestavěného Donnyho.

Aktualizátor odstraňuje staré systémové soubory podle `/ext/Manifest`.
Pokud byl manifest ztracen nebo se staré animace kopírovaly ručně, jejich
soubory mohou zůstat na SD, ale nový výchozí manifest je nevybírá.

Build ověřuje všech patnáct animací přímo v dokončeném `.tgz`: rozbalí
`resources.ths`, zkontroluje manifest, metadata a přítomnost 376 bitmap a každou
dekóduje a porovná se zdrojovým PNG po jednotlivých pixelech. Výsledný report je
součástí souborů vydání jako `animace-overeni.json`.
Kontrola zároveň odmítne původní animace navíc v manifestu nebo SD balíčku.

Úspěšné sestavení a kontrola souborů nejsou fyzický test zařízení. Nová verze
zatím nebyla fyzicky otestována; dřívější testy se na ni automaticky nevztahují.

## Cinematic animace

Čtyři nové předrenderované 1bitové scény používají perspektivu a filmový pohyb
kamery. Každá má 16 snímků při 8 fps v rozlišení 128 × 64 px:

| Název | Složka | Efekt |
| --- | --- | --- |
| Perspektivní tunel | `DB_Cinema_Tunel_128x64` | PRULET SIGNALEM: rámy letí ze světla na konci tunelu |
| Rotující kostka | `DB_Cinema_Kostka_128x64` | DEKODUJI DATA: stožár posílá data do otáčející se drátěné kostky |
| Orbit | `DB_Cinema_Planeta_128x64` | SATELIT SPOJEN: planeta s prstencem, satelit a pozemní anténa |
| Noční město | `DB_Cinema_Mesto_128x64` | NOCNI MESTO: dvě vrstvy paralaxy a blikající anténa na střeše |

Scény jsou v motivu DARK SIGNAL (černé pozadí, bílá linková kresba, popisek
písmem TEMNY SIGNAL) a záměrně v nich není postava DONNY BOYE.
Jde o předrenderované 3D/pseudo-3D filmové sekvence, nikoli o běžící 3D engine.
Animace garáže byla odstraněna z manifestu i zdrojových assetů.

Snímky generuje `scripts/donny_cinematic_animations.py` a vygenerované PNG jsou
uložené v repozitáři, protože release workflow generátory nespouští. Generátor
odmítne snímek, který kreslí do horních 13 řádků stavového pruhu.
