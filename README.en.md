# PAL4 Translator Test Kit (16:9 HD · Crowdin → Game · No Manager)

[⬅ Back to Index](README.md) | [Italiano](README.it.md) | **[English](README.en.md)** | [中文](README.zh-CN.md) | [AI Handoff](HANDOFF_AI.md)

**Download full package**: [Release `translator-test-kit-v1.1.0`](https://github.com/DodgeHo/pal4-multilang-localization/releases/tag/translator-test-kit-v1.1.0) (`PAL4_Translator_TestKit_v1.1.0.zip`)

Convert **Crowdin exported CSV / Chrome JSON** directly into game-ready `.csb` and `.db` files and test them in **16:9 HD** (with Source Serif 4, custom font sizes, smart runtime word wrapping, and 4× dialogue speed) **without** installing `PAL4Mods.exe`. Contains **no** original Steam game files.

---

## 1. One-Time Setup

1. **Back up** your Steam `Chinese Paladin 4` folder (or restore later via Steam *Verify integrity of game files*).
2. Open your game folder: Steam Library → right-click *Sword and Fairy 4* (*Chinese Paladin 4*) → *Manage* → *Browse local files*.
3. Extract `PAL4_Translator_TestKit_v1.1.0.zip` and copy **everything inside `game_overlay\`** into that game folder.
4. Double-click **`Setup_And_Verify.bat`**:
   - Verifies Steam `gamedata\ui.cpk`, `database.cpk`, `script.cpk`.
   - Configures absolute paths for **Source Serif 4** fonts in `aither.dialogue_font\settings.json`.
   - Ensures `config.cfg` uses a **16:9** resolution (`1280x720` windowed by default).
   - Checks x86 **Visual C++ runtime** (`msvcp140.dll >= 14.40`, needed by third-party native MODs `aither.*`).
5. **For Crowdin CSV → `.csb`/`.db` conversion, install Python 3.9+** (free, zero extra pip packages needed): `winget install Python.Python.3.12` or `https://www.python.org/downloads/`.

> **Always launch the game via `PAL4.exe`** (NOT Steam's `launch.exe`).

---

## 2. Crowdin CSV / JSON → Game in 1 Click (NEW in v1.1.0!)

1. Drop your Crowdin export files into **`crowdin_input\`**:
   - Crowdin CSV export(s) (e.g. `03_dialogue_it.csv`, `04_database_it.csv`)
   - **or** Chrome JSON file(s)/folder(s) (`M01.json`, `01_items_recipes.json`)
   - **or** a whole Crowdin download `.zip`!
2. Double-click **`Import_Crowdin_And_Sync.bat`** (or drag-and-drop a CSV/JSON/ZIP directly onto it).
   - Extracts Steam's original `script.cpk` and `database.cpk` **read-only** in memory (never modifies them).
   - Writes updated `.csb` and `.db` files directly into `my_italian_files\gamedata\`.
   - **No manual line wrapping needed**: the built-in **`daoanlan.wordwrap`** MOD wraps Latin/Italian words dynamically using live CEGUI font measurements!
   - **Safe Italian GBK encoding**: preserves lowercase `à è é ì ò ù` natively in GBK, and safely converts unsupported uppercase accents / symbols (`ÀÈÉÌÒÙ` → `A'E'E'I'O'U'`, `«»` → `""`, `€` → `EUR`).
   - Automatically syncs everything into `local.italian_test` (priority #1).
3. Launch **`PAL4.exe`**!

---

## 3. Manual Testing of 16:9 UI Images & Other Assets

To test 16:9 HD PNG atlases (from multi-language pack **2.0.7**), `CombatOver.PNG`, `fontPuzzle0.png`, `minimapIcon\*.PNG`, or `layouts\jigsawWindow.xml`:
1. Drop them into `my_italian_files\gamedata\...` using exact relative paths.
2. Double-click **`Sync_Test_Files.bat`** (or import a `回填译图.ps1` output directory):
   ```powershell
   .\mods\scripts\sync_test_files.ps1 -ImportBackfillDir "C:\path\to\回填结果_20270101_..."
   ```
3. Launch **`PAL4.exe`**.

---

## 4. Fonts, Font Sizes, Word Wrap & Dialogue Speed (`F12`)

In **16:9 mode**, `aither.widescreen_hd_redrawn` uses its own signed `aither_widescreen.cpk`, so **editing `.font` XML files in `ui.cpk` has NO effect**. Use the **`F12`** in-game menu instead:

- **Font Size (`daoanlan.font_size`)**: default `dialog=16`, `system=12`, `systemBold=12` (original `20/13/13`; `0` = original). **Restart `PAL4.exe`** after changing sizes.
- **Font Family & HD Scale (`aither.dialogue_font`)**: pre-wired to **Source Serif 4** (`400Regular` / `500Medium` / `600SemiBold` / `700Bold` in `mods\fonts\`). Default HD scales `1.8 / 1.0 / 1.0` for 720p–1080p (`3.6 / 2.0 / 2.0` for 1440p+).
- **Smart Word Wrap (`daoanlan.wordwrap`)**: enabled by default; supports European/Italian accented Latin letters (`àèéìòùÀÈÉÌÒÙ`, etc.). Toggle live in `F12`.
- **Dialogue Speed (`daoanlan.dialogue_speed`)**: enabled by default (~4×). Toggle live in `F12`.

---

## 5. Switching 16:9 Resolution

Double-click **`Switch_Resolution_16x9.bat`** (`1280x720`, `1600x900`, `1920x1080`, `2560x1440`).  
> **Do NOT use 4:3 resolutions like `1280x960`**, or the 16:9 HD UI mod will fall back to the original 4:3 UI.

---

## 6. Packing Distributable CPK Files (`tools\PAL4_PackUnPack\`)

Once converted, your `.csb` and `.db` files are already waiting in `my_italian_files\gamedata\EditData\script\` and `my_italian_files\gamedata\database\`. Run **`tools\PAL4_PackUnPack\Pack_CPK_Helper.bat`** to pack final `database.cpk` / `script.cpk` / `ui.cpk` (always use your original Steam `.cpk` as the base).

---

## 7. Extra UI Checklist & Uninstall

- Beyond multi-language pack **2.0.7** (including the 8 extra 16:9 atlases: `biaoti30.png`, `zhujiemian0.png`, `ACastWindow.png`, `AlntroductionWindow.png`, `AloadWindow.png`, `AmoviePreviewWindow.png`, `APalTestWindow.png`, `ApicturePreviewWindow.png`), check `CombatOver.PNG`, `fonts\fontPuzzle0.png`, `minimapIcon\{Drugstore,Forger,Grocer,Inn,Restaurant}.PNG`, and `layouts\jigsawWindow.xml` (`剩余步数:99`).
- **Uninstall**: close the game and delete the files copied from `game_overlay\`. If you also modified `gamedata\*.cpk`, run Steam → *Verify integrity of game files*.
