# Aktualizace zdrojů DONNY BOY CZ – 2. prosince 2026

Připravený kandidát 1.0.7; dosavadní zveřejněné vydání zůstává 1.0.6.

- Aktualizovaný základ Unleashed dev k 29. listopadu 2026, commit 789ec24e: 55 nových commitů proti předchozímu základu 53818b18. Stabilní release zůstává unlshd-095; API je nadále 88.27.
- Přibalený Sub-GHz RAW Editor 2.0: otevření uloženého RAW přímo z nabídky Další, úpravy se SD pracovní kopií, kopírování, vkládání, historie vracení, dekódování a nalezení části signálu. Rozhraní editoru je přeložené.
- Nová aplikace SIM800 pro externí GSM modul na GPIO UART: hovory, SMS, přijaté zprávy, kontakty, vzory zpráv, USSD, DTMF, zvuk, napájení a terminál AT. Český návod je rozdělen do 13 čitelných stránek.
- Archiv má záložku Telefon pro kontakty SIM800. BadUSB může příkazem DUCKY_LANG zvolit rozložení klávesnice skriptu; opravené je i zpracování příkazů myši bez argumentů.
- Sub-GHz přebírá úpravy FAAC FIX, Alutech AT4L/AT-4N, Stilmatic, KeeLoq HR a Security+ 1.0/2.0, kontrolu součtu Feron a další opravy dekódování a ukládání parametrů. Technické názvy protokolů a datové klíče se nepřekládají.
- Nastavení rádia a signálu Sub-GHz jsou nyní zásuvné .fal moduly načítané jen při otevření příslušné obrazovky. Zachované jsou naše české texty i nové kontroly kompatibility modulů.
- Opravy souběžného přístupu k historii Sub-GHz, dlouhých názvů souborů, kurzoru a dlouhých textů, callbacků GPS a sítě, BLE HID, RFID Gallagher/EM4305 a NFC Texkom.
- JavaScript přidává usbdisk.createImage(path, size) a opravu zjištění externího CC1101. Správa paměti bezpečněji řeší realloc a kontroluje přetečení calloc.
- Ručně přeloženo 350 textových výskytů v nových a změněných obrazovkách; zachované existující překlady a jejich paměť. Kontrola zachovává formátovací parametry, AT příkazy a nativní značky formátování displeje.
- Zachovaný motiv DONNY BOY, nápis NAHRAVAM, portréty nálad a úrovní, vestavěná záloha a výchozí kolekce 12 animací. Původní kolekce delfína se nevrací. Build, GitHub Actions ani release v této přípravě nebyly spuštěné.

## Ověření a stav

49 Python testů prošlo. Ověřené jsou rozměry textů podle nativních fontů, délky stránek návodu, zachování AT příkazů a odpovědí modemu, formátovacích parametrů a 12 výchozích animací. Konflikty v nastavení seedu, názvu souboru a storage CLI zachovávají nové opravy i české texty. Historie aktualizace má oba rodiče, včetně přesného upstream commitu.

Podrobný audit překladů: `.donny/dev-ui-translations-20261202.json`. Překladová paměť je v `.donny/memory.json`. Rozdělení návodu do kratších stránek je vlastní úprava rozvržení; původní dlouhé odstavce se na displej nevešly.

**Kompilace, sestavení FAP/FAL, GitHub Actions, fyzický test ani vydání 1.0.7 neproběhly.** Nová metadata jsou připravená pro pozdější build; publikace do dev používá `[skip ci]`.
