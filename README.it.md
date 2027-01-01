# Kit di Test per Traduttori PAL4 (16:9 HD · Leggero · Senza Manager)

[⬅ Pagina principale](README.md) | **[Italiano](README.it.md)** | [English](README.en.md) | [中文](README.zh-CN.md) | [AI Handoff](HANDOFF_AI.md)

**Download pacchetto completo**: [Release `translator-test-kit-v1.0.0`](https://github.com/DodgeHo/pal4-multilang-localization/releases/tag/translator-test-kit-v1.0.0) (`PAL4_Translator_TestKit_v1.0.0.zip`)

Questo pacchetto ti permette di testare testi tradotti (es. italiano), atlanti UI 16:9, font, dimensioni del carattere e velocità dei dialoghi **senza** installare il manager completo `PAL4Mods.exe`. Non contiene alcun file originale di Steam (include solo `PAL4.exe` RW 1.1, necessario all'host per caricare i MOD).

---

## 1. Installazione iniziale (una sola volta)

1. **Esegui un backup** della tua cartella Steam di *Chinese Paladin 4* (oppure usa *Verifica integrità dei file di gioco* di Steam per ripristinare in seguito).
2. Apri la cartella del gioco da Steam:
   - Libreria Steam → clic destro su *Sword and Fairy 4* (*Chinese Paladin 4*) → *Gestisci* → *Sfoglia i file locali*.
3. Estrai `PAL4_Translator_TestKit_v1.0.0.zip` e copia **tutto il contenuto della cartella `game_overlay\`** nella cartella del gioco (unisci le cartelle; sostituisci `config.cfg` per partire subito in 1280×720 in finestra).
4. Fai doppio clic su **`Setup_And_Verify.bat`**:
   - Verifica che i file Steam (`gamedata\ui.cpk`, `database.cpk`, `script.cpk`) siano presenti.
   - Imposta automaticamente i percorsi assoluti dei font **Source Serif 4** dentro `mods\packages\aither.dialogue_font\settings.json`.
   - Assicura che `config.cfg` usi un rapporto **16:9** (`1280x720` in finestra come predefinito).
   - Controlla che il runtime **Visual C++ x86** (`msvcp140.dll >= 14.40`) sia installato (richiesto dai MOD nativi `aither.*`). Se compare un avviso, installa `https://aka.ms/vs/17/release/vc_redist.x86.exe`.

> **Avvia sempre il gioco tramite `PAL4.exe`** (NON `launch.exe` di Steam e NON il pulsante "Gioca" di Steam). L'host `d3d9.dll` si attiva solo con `PAL4.exe`.

---

## 2. Flusso di test rapido quotidiano (senza ricompattare i CPK)

Non serve ricompattare `.cpk` ogni volta che modifichi una riga! Il sistema di override legge direttamente i file sciolti con priorità massima (sopra anche ad `aither_widescreen.cpk`):

1. Inserisci i file modificati in `my_italian_files\gamedata\` mantenendo i percorsi relativi esatti:
   - `my_italian_files\gamedata\database\Pal4db.db`
   - `my_italian_files\gamedata\database\shopdb.db`
   - `my_italian_files\gamedata\database\combatDb.db`
   - `my_italian_files\gamedata\EditData\script\M01.csb` (`M01–M20`, `Q01–Q14`, `music.csb`, `script.csb`, `worldmap.csb`)
   - `my_italian_files\gamedata\ui\imagesets\*.png` (atlanti HD 16:9 del pacchetto multilingua **2.0.7**)
   - `my_italian_files\gamedata\ui\CombatOver.PNG`
   - `my_italian_files\gamedata\ui\fonts\fontPuzzle0.png`
   - `my_italian_files\gamedata\ui\minimapIcon\*.PNG`
   - `my_italian_files\gamedata\ui\layouts\jigsawWindow.xml`
2. Fai doppio clic su **`Sync_Test_Files.bat`**:
   - Genera/aggiorna automaticamente il pacchetto locale `local.italian_test` con SHA-256 aggiornati e priorità #1.
   - Suggerimento: se usi `回填译图.ps1` del pacchetto multilingua **2.0.7**, puoi importare direttamente la cartella di output:
     ```powershell
     .\mods\scripts\sync_test_files.ps1 -ImportBackfillDir "C:\percorso\回填结果_20270101_..."
     ```
3. Avvia **`PAL4.exe`**.

---

## 3. Font, dimensioni carattere e velocità dialoghi (modalità 16:9)

In modalità **16:9**, il MOD `aither.widescreen_hd_redrawn` reindirizza `gamedata\ui.cpk` al proprio archivio firmato `aither_widescreen.cpk`. Per questo motivo:
- **Modificare i file `.font` dentro `ui.cpk` NON ha effetto in 16:9** (e modificare direttamente `aither_widescreen.cpk` invaliderebbe la firma `mod.sig`).
- Usa invece i MOD integrati qui sotto:

### Dimensioni del carattere (`daoanlan.font_size`)
- Premi **`F12`** in gioco → sezione `Font Size Override / 字体字号调节`, **oppure** modifica `mods\packages\daoanlan.font_size\settings.json`:
  ```json
  {
    "enabled": true,
    "dialog_size": 16,
    "system_size": 12,
    "system_bold_size": 12
  }
  ```
- Le dimensioni originali sono `dialog=20`, `system=13`, `systemBold=13`. Imposta `0` per mantenere il valore originale.
- **Riavvia `PAL4.exe`** dopo aver cambiato le dimensioni.

### Font e nitidezza HD (`aither.dialogue_font`)
- Font inclusi in `mods\fonts\` (**Source Serif 4**, SIL OFL 1.1; copertura completa degli accenti italiani `àèéìòùÀÈÉÌÒÙîÎçÇ` e punteggiatura `«»—–…’‘“”€`):
  - `SourceSerif4_400Regular.ttf` (predefinito per dialoghi e UI normale)
  - `SourceSerif4_500Medium.ttf`
  - `SourceSerif4_600SemiBold.ttf` (predefinito per UI in grassetto)
  - `SourceSerif4_700Bold.ttf`
- Premi **`F12`** o modifica `mods\packages\aither.dialogue_font\settings.json` per cambiare peso o scale HD (`dialogue_hd_scale` / `ui_hd_scale` / `bold_hd_scale`: predefinito `1.8 / 1.0 / 1.0` per 720p–1080p; `3.6 / 2.0 / 2.0` consigliato da 1440p in su).

### Velocità dialoghi (`daoanlan.dialogue_speed`)
- Attiva per default (~4× velocità di battitura). Attivabile/disattivabile in tempo reale da **`F12`**.

---

## 4. Cambio risoluzione 16:9

Fai doppio clic su **`Switch_Resolution_16x9.bat`** per passare tra:
- `1280 x 720` (predefinito, in finestra)
- `1600 x 900`
- `1920 x 1080` (Full HD consigliato)
- `2560 x 1440`

> **NON usare risoluzioni 4:3 come `1280x960`!** Se `config.cfg` non è in 16:9, il MOD UI HD 16:9 disattiva automaticamente gli atlanti HD e torna alla UI originale 4:3.

---

## 5. Compattazione dei CPK distribuibili (`tools\PAL4_PackUnPack\`)

Quando devi generare i file `.cpk` finali da distribuire, usa `tools\PAL4_PackUnPack\Pack_CPK_Helper.bat` (guida completa in `tools\PAL4_PackUnPack\README_PACK_TOOL.md`).
- **Nomi esatti dei CPK Steam**: `database.cpk`, `script.cpk`, `ui.cpk`.
- **Usa sempre i `.cpk` ORIGINALI** presi dalla tua cartella Steam `gamedata\` come base (mai partire da un `.cpk` già modificato).

---

## 6. Promemoria file UI aggiuntivi da non dimenticare

Oltre alle cartelle `database` e `script` (3/3 `.db` e 37/37 `.csb`), per la UI **16:9** verifica di includere:
- Tutti gli atlanti dal pacchetto multilingua **2.0.7** (inclusi gli 8 atlanti 16:9 spesso assenti nelle vecchie liste 4:3: `biaoti30.png`, `zhujiemian0.png`, `ACastWindow.png`, `AlntroductionWindow.png`, `AloadWindow.png`, `AmoviePreviewWindow.png`, `APalTestWindow.png`, `ApicturePreviewWindow.png`).
- I file con testo fuori dal pacchetto 2.0.7: `CombatOver.PNG` (2732×1534), `fonts\fontPuzzle0.png` (1024×1024), `minimapIcon\{Drugstore,Forger,Grocer,Inn,Restaurant}.PNG` (16×16) e `layouts\jigsawWindow.xml` (contiene la stringa cinese fissa `剩余步数:99`).

---

## 7. Disinstallazione / Ripristino di Steam

1. Chiudi il gioco.
2. Elimina i file copiati da `game_overlay\` (`PAL4.exe`, `d3d9.dll`, `mods\`, `my_italian_files\`, `Setup_And_Verify.bat`, `Switch_Resolution_16x9.bat`, `Sync_Test_Files.bat`).
3. Se hai sostituito anche dei file in `gamedata\*.cpk`, esegui su Steam → *Proprietà* → *File installati* → *Verifica integrità dei file di gioco*.
