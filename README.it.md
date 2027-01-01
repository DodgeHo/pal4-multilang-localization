# Kit di Test per Traduttori PAL4 (16:9 HD · Crowdin → Gioco · Senza Manager)

[⬅ Pagina principale](README.md) | **[Italiano](README.it.md)** | [English](README.en.md) | [中文](README.zh-CN.md) | [AI Handoff](HANDOFF_AI.md)

**Download pacchetto completo**: [Release `translator-test-kit-v1.1.0`](https://github.com/DodgeHo/pal4-multilang-localization/releases/tag/translator-test-kit-v1.1.0) (`PAL4_Translator_TestKit_v1.1.0.zip`)

Questo pacchetto ti permette di convertire i file **CSV / Chrome JSON scaricati da Crowdin** e testarli subito in gioco in **16:9 HD** (con font italiani, dimensioni personalizzate, a capo automatico intelligente e dialoghi 4×) **senza** installare `PAL4Mods.exe`. Non contiene alcun file originale di Steam.

---

## 1. Installazione iniziale (una sola volta)

1. **Esegui un backup** della cartella Steam di *Chinese Paladin 4* (o ripristina in seguito con *Verifica integrità dei file di gioco* di Steam).
2. Apri la cartella del gioco da Steam: Libreria → clic destro su *Sword and Fairy 4* (*Chinese Paladin 4*) → *Gestisci* → *Sfoglia i file locali*.
3. Estrai `PAL4_Translator_TestKit_v1.1.0.zip` e copia **tutto il contenuto di `game_overlay\`** nella cartella del gioco.
4. Fai doppio clic su **`Setup_And_Verify.bat`**:
   - Verifica `gamedata\ui.cpk`, `database.cpk`, `script.cpk`.
   - Imposta automaticamente i percorsi dei font **Source Serif 4** in `aither.dialogue_font\settings.json`.
   - Assicura che `config.cfg` sia in **16:9** (`1280x720` in finestra).
   - Controlla il runtime **Visual C++ x86** (`msvcp140.dll >= 14.40`, richiesto dai MOD nativi `aither.*`).
5. **Per la conversione Crowdin CSV → `.csb`/`.db` serve Python 3.9+** (gratuito, nessuna libreria extra da installare): `winget install Python.Python.3.12` oppure `https://www.python.org/downloads/`.

> **Avvia sempre il gioco tramite `PAL4.exe`** (NON `launch.exe` di Steam).

---

## 2. Da Crowdin CSV / JSON al gioco in 1 clic (NOVITÀ v1.1.0!)

1. Metti i file esportati da Crowdin dentro **`crowdin_input\`**:
   - CSV esportati da Crowdin (es. `03_dialogue_it.csv`, `04_database_it.csv`)
   - **oppure** file/cartelle Chrome JSON (`M01.json`, `01_items_recipes.json`)
   - **oppure** direttamente il `.zip` scaricato da Crowdin!
2. Fai doppio clic su **`Import_Crowdin_And_Sync.bat`** (puoi anche trascinare un CSV/JSON/ZIP direttamente sul `.bat`).
   - Legge **in sola lettura** i `script.cpk` e `database.cpk` originali di Steam.
   - Genera automaticamente i `.csb` e `.db` aggiornati dentro `my_italian_files\gamedata\`.
   - **Nessun ritorno a capo manuale richiesto**: il MOD integrato **`daoanlan.wordwrap`** gestisce l'a capo per parola in tempo reale in base alla dimensione del font!
   - **Gestione accenti italiani in GBK**: le minuscole `à è é ì ò ù` vengono salvate nativamente; le maiuscole non presenti in GBK (`À È É Ì Ò Ù`) e simboli come `«» €` vengono convertiti in modo sicuro (`A' E' E' I' O' U'`, `""`, `EUR`).
   - Sincronizza automaticamente tutto in `local.italian_test` (priorità #1).
3. Avvia **`PAL4.exe`**!

---

## 3. Test manuale di immagini UI 16:9 e altri file

Se devi testare atlanti PNG 16:9 (dal pacchetto multilingua **2.0.7**), `CombatOver.PNG`, `fontPuzzle0.png`, `minimapIcon\*.PNG` o `layouts\jigsawWindow.xml`:
1. Inseriscili in `my_italian_files\gamedata\...` con il percorso relativo esatto.
2. Fai doppio clic su **`Sync_Test_Files.bat`** (oppure importa direttamente l'output di `回填译图.ps1`):
   ```powershell
   .\mods\scripts\sync_test_files.ps1 -ImportBackfillDir "C:\percorso\回填结果_20270101_..."
   ```
3. Avvia **`PAL4.exe`**.

---

## 4. Font, dimensioni, a capo automatico e velocità (tasto `F12`)

In modalità **16:9**, `aither.widescreen_hd_redrawn` usa il proprio archivio firmato `aither_widescreen.cpk`: **modificare i `.font` dentro `ui.cpk` NON ha effetto**. Usa invece il menu **`F12`** in gioco:

- **Dimensioni carattere (`daoanlan.font_size`)**: predefinito `dialog=16`, `system=12`, `systemBold=12` (originali `20/13/13`; `0` = originale). **Riavvia `PAL4.exe`** dopo ogni cambio.
- **Font e nitidezza HD (`aither.dialogue_font`)**: preconfigurato con **Source Serif 4** (`400Regular` / `500Medium` / `600SemiBold` / `700Bold`, in `mods\fonts\`). Scale HD predefinite `1.8 / 1.0 / 1.0` per 720p–1080p (`3.6 / 2.0 / 2.0` consigliate da 1440p+).
- **A capo automatico (`daoanlan.wordwrap`)**: attivo per default, riconosce le lettere accentate europee (`àèéìòùÀÈÉÌÒÙ`, ecc.). Disattivabile live da `F12`.
- **Velocità dialoghi (`daoanlan.dialogue_speed`)**: attiva per default (~4×). Disattivabile live da `F12`.

---

## 5. Cambio risoluzione 16:9

Fai doppio clic su **`Switch_Resolution_16x9.bat`** (`1280x720`, `1600x900`, `1920x1080`, `2560x1440`).  
> **NON usare risoluzioni 4:3 come `1280x960`**, altrimenti il MOD 16:9 HD torna alla UI originale 4:3.

---

## 6. Compattazione dei CPK distribuibili (`tools\PAL4_PackUnPack\`)

Quando vuoi impacchettare `database.cpk` / `script.cpk` / `ui.cpk` finali (i file `.csb` e `.db` generati si trovano già pronti in `my_italian_files\gamedata\EditData\script\` e `my_italian_files\gamedata\database\`), usa **`tools\PAL4_PackUnPack\Pack_CPK_Helper.bat`** usando sempre i **`.cpk` originali di Steam** come base.

---

## 7. Promemoria file UI aggiuntivi & Disinstallazione

- Oltre agli atlanti del pacchetto multilingua **2.0.7** (inclusi gli 8 nuovi atlanti 16:9: `biaoti30.png`, `zhujiemian0.png`, `ACastWindow.png`, `AlntroductionWindow.png`, `AloadWindow.png`, `AmoviePreviewWindow.png`, `APalTestWindow.png`, `ApicturePreviewWindow.png`), controlla `CombatOver.PNG`, `fonts\fontPuzzle0.png`, `minimapIcon\{Drugstore,Forger,Grocer,Inn,Restaurant}.PNG` e `layouts\jigsawWindow.xml` (`剩余步数:99`).
- **Disinstallazione**: chiudi il gioco ed elimina i file copiati da `game_overlay\`. Se hai modificato `gamedata\*.cpk`, usa Steam → *Verifica integrità dei file di gioco*.
