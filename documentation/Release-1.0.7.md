# DONNY BOY CZ 1.0.7 – nový Donny, Unleashed z 19. prosince a české nové aplikace

- **Nový Donny Boy v celém systému.** Sjednocený maskot na ploše, při emulaci, čtení a vysílání, v pasu s náladami a úrovněmi, v průvodci, U2F, Bluetooth a DFU. Obě animace zvýšení úrovně ukazují Donnyho i poté, co je Unleashed přesunul na SD kartu.
- **15 animací ve výchozí kolekci.** DARK SIGNAL, Kluk v kapuci, tři automobilové scény a nově čtyři filmové scény Tunel, Kostka, Planeta a Město. Vše je přímo v aktualizačním balíčku, bez ručního kopírování.
- **Aktuální Unleashed.** Základ je vývojová větev Unleashed z 19. prosince 2026 (commit 3f3cedba), celkem 148 nových commitů od 1.0.6. Obsah posledního stabilního vydání unlshd-097 je v ní zahrnutý.
- **Nová aplikace Main Menu.** V Nastavení si srovnáš a skryješ položky hlavního menu, připneš do něj vlastní aplikace FAP a vybereš styl menu. Výchozí styl je DARK SIGNAL.
- **Rychlé nastavení na ploše.** Místo zamykacího menu je panel s jasem, hlasitostí, vibracemi, Bluetooth, režimem atrapy, ztlumením, přepnutím pro leváky a skrytým režimem.
- **NFC.** Obnova a vrácení klíče padělané karty MIFARE Ultralight-C, režimy nonce pro emulaci MIFARE Classic (Hard, Weak, Static), záznam emulace do souborů Proxmark3 .trace, spolehlivější emulace pro čtečky IronLogic a DESFire a opravy pádů parserů Opal, Myki, ITSO, NDEF a SmartRider.
- **Sub-GHz.** Ruční zadání libovolné frekvence, lepší podpora CAME TWEE a TWIN, nové protokoly PPA, Nero Radio a Holtek, KeeLoq Pecinin, Rosh a Rossi, procházení přijatých signálů šipkami a 11 KB uvolněné flash paměti bez odebrání funkcí. Mouse Jiggler má časovač automatického vypnutí.
- **Další aplikace z aktualizace k 29. 11.** SIM800 pro GSM modul (hovory, SMS, kontakty, USSD, terminál AT, český návod na 13 stránkách), Sub-GHz RAW Editor 2.0, záložka Telefon v Archivu a výběr rozložení klávesnice v BadUSB příkazem DUCKY_LANG.
- **Čeština.** Ručně přeloženo 473 nových textových výskytů bez diakritiky. Šířka textů je změřená podle písem displeje a kde se doslovný překlad nevešel, je zkrácený se stejným významem. Technické názvy, logy a klíče souborů zůstávají anglicky.
- **Ověření.** Kompilace, metadata, instalační balíčky a všech 15 animací v balíčku jsou ověřené automaticky. Fyzický test této verze na zařízení zatím neproběhl.

## Instalace a ověření

Pro běžnou aktualizaci použij `flipper-z-f7-update-1.0.7.tgz` z [vydání 1.0.7](https://github.com/luciferbelzebob3-afk/DONNYBOYCZ/releases/tag/v1.0.7) přes qFlipper nebo aplikaci Flipper. Nech dokončit instalaci SD prostředků; samotné DFU animace na SD kartu nedoplní. Před aktualizací zálohuj data.

Nová aplikace Main Menu si rozložení ukládá na interní paměť. Pokud se menu po aktualizaci chová nečekaně, v Nastavení → Main Menu ho vrátíš položkou Obnovit vychozi.

Před publikací jsou povinné úspěšná kompilace, ověření verze a zdroje, kontrola všech 15 animací v aktualizačním balíčku a SHA-256 distribučních souborů. Skutečný zdroj a běh jsou v `sestaveni.json`, výsledky kontroly animací v `animace-overeni.json` a součty v `SHA256SUMS.txt`. **Fyzický test verze 1.0.7 zatím neproběhl.**
