# PAL4 Translator Test Kit (16:9 HD · Lightweight · No Manager)

[⬅ Back to Index](README.md) | [Italiano](README.it.md) | **[English](README.en.md)** | [中文](README.zh-CN.md) | [AI Handoff](HANDOFF_AI.md)

**Download full package**: [Release `translator-test-kit-v1.0.0`](https://github.com/DodgeHo/pal4-multilang-localization/releases/tag/translator-test-kit-v1.0.0) (`PAL4_Translator_TestKit_v1.0.0.zip`)

This package lets translators test localized text, 16:9 HD UI atlases, custom fonts, logical font sizes, and dialogue speed **without** installing the full `PAL4Mods.exe` manager. It contains **no** original Steam game files (only RW 1.1 `PAL4.exe`, which Steam does not ship and the host requires).

---

## 1. One-Time Setup

1. **Back up** your Steam `Chinese Paladin 4` folder (or restore later via Steam *Verify integrity of game files*).
2. Open your Steam game folder:
   - Steam Library → right-click *Sword and Fairy 4* (*Chinese Paladin 4*) → *Manage* → *Browse local files*.
3. Extract `PAL4_Translator_TestKit_v1.0.0.zip` and copy **everything inside `game_overlay\`** into that game folder (merge folders; replace `config.cfg` to start in 1280×720 windowed mode immediately).
4. Double-click **`Setup_And_Verify.bat`**:
   - Verifies Steam game files (`gamedata\ui.cpk`, `database.cpk`, `script.cpk`).
   - Writes absolute paths for **Source Serif 4** fonts into `mods\packages\aither.dialogue_font\settings.json`.
   - Ensures `config.cfg` uses a **16:9** aspect ratio (`1280x720` windowed by default).
   - Checks your x86 **Visual C++ runtime** (`msvcp140.dll >= 14.40`, required by third-party native MODs `aither.*`). If warned, install `https://aka.ms/vs/17/release/vc_redist.x86.exe`.

> **Always launch the game via `PAL4.exe`** (NOT Steam's `launch.exe` and NOT Steam's Play button). The `d3d9.dll` mod host only activates for `PAL4.exe`.

---

## 2. Daily Fast Testing Workflow (No CPK Repacking Needed!)

Loose overlays take priority over both Steam CPKs and `aither_widescreen.cpk`, so you do not need to repack CPKs while iterating:

1. Drop your edited files inside `my_italian_files\gamedata\` using exact game relative paths:
   - `my_italian_files\gamedata\database\Pal4db.db`
   - `my_italian_files\gamedata\database\shopdb.db`
   - `my_italian_files\gamedata\database\combatDb.db`
   - `my_italian_files\gamedata\EditData\script\M01.csb` (`M01–M20`, `Q01–Q14`, `music.csb`, `script.csb`, `worldmap.csb`)
   - `my_italian_files\gamedata\ui\imagesets\*.png` (16:9 HD atlases from multi-language pack **2.0.7**)
   - `my_italian_files\gamedata\ui\CombatOver.PNG`
   - `my_italian_files\gamedata\ui\fonts\fontPuzzle0.png`
   - `my_italian_files\gamedata\ui\minimapIcon\*.PNG`
   - `my_italian_files\gamedata\ui\layouts\jigsawWindow.xml`
2. Double-click **`Sync_Test_Files.bat`**:
   - Builds/updates the highest-priority local overlay package (`local.italian_test`) with fresh SHA-256 hashes.
   - Tip: You can directly import a backfill output folder produced by `多语言制作包_2.0.7\回填译图.ps1`:
     ```powershell
     .\mods\scripts\sync_test_files.ps1 -ImportBackfillDir "C:\path\to\回填结果_20270101_..."
     ```
3. Launch **`PAL4.exe`**.

---

## 3. Fonts, Font Sizes & Dialogue Speed (16:9 Mode)

In **16:9 mode**, `aither.widescreen_hd_redrawn` redirects `gamedata\ui.cpk` to its own signed `aither_widescreen.cpk`. Therefore:
- **Editing `.font` XML files inside `ui.cpk` has NO effect in 16:9 mode** (and modifying `aither_widescreen.cpk` directly breaks its `mod.sig` verification).
- Use the bundled MODs instead:

### Font Size (`daoanlan.font_size`)
- Press **`F12`** in-game → `Font Size Override / 字体字号调节`, **or** edit `mods\packages\daoanlan.font_size\settings.json`:
  ```json
  {
    "enabled": true,
    "dialog_size": 16,
    "system_size": 12,
    "system_bold_size": 12
  }
  ```
- Original `.font` sizes are `dialog=20`, `system=13`, `systemBold=13`. Set any value to `0` to keep the original size.
- **Restart `PAL4.exe`** after changing sizes.

### Font Family & HD Rendering (`aither.dialogue_font`)
- Bundled in `mods\fonts\` (**Source Serif 4**, SIL OFL 1.1; verified full coverage of Italian accented chars `àèéìòùÀÈÉÌÒÙîÎçÇ` + `«»—–…’‘“”€`):
  - `SourceSerif4_400Regular.ttf` (default for dialogue & regular UI)
  - `SourceSerif4_500Medium.ttf`
  - `SourceSerif4_600SemiBold.ttf` (default for bold UI)
  - `SourceSerif4_700Bold.ttf`
- Press **`F12`** or edit `mods\packages\aither.dialogue_font\settings.json` to switch weights or adjust `dialogue_hd_scale` / `ui_hd_scale` / `bold_hd_scale` (default `1.8 / 1.0 / 1.0` for 720p–1080p; use `3.6 / 2.0 / 2.0` for 1440p+).

### Dialogue Speed (`daoanlan.dialogue_speed`)
- Enabled by default (~4× text speed). Toggle live anytime in the **`F12`** menu.

---

## 4. Switching 16:9 Resolution

Double-click **`Switch_Resolution_16x9.bat`** to switch between:
- `1280 x 720` (default, windowed)
- `1600 x 900`
- `1920 x 1080` (recommended Full HD)
- `2560 x 1440`

> **Do NOT use 4:3 resolutions like `1280x960`!** Whenever `config.cfg` is not 16:9, the 16:9 HD UI mod automatically skips its HD archive and falls back to the original 4:3 UI.

---

## 5. Packing Distributable CPK Files (`tools\PAL4_PackUnPack\`)

When building final distributable `.cpk` files, use `tools\PAL4_PackUnPack\Pack_CPK_Helper.bat` (see `tools\PAL4_PackUnPack\README_PACK_TOOL.md`).
- **Exact Steam CPK filenames**: `database.cpk`, `script.cpk`, `ui.cpk`.
- **Always use the ORIGINAL `.cpk`** copied from your own Steam `gamedata\` folder as the base package.

---

## 6. Extra UI Assets Checklist

Besides `database` (3/3 `.db`) and `script` (37/37 `.csb`), remember these **16:9 UI** items:
- All atlases from multi-language pack **2.0.7** (including the 8 HD atlases often missing from old 4:3 lists: `biaoti30.png`, `zhujiemian0.png`, `ACastWindow.png`, `AlntroductionWindow.png`, `AloadWindow.png`, `AmoviePreviewWindow.png`, `APalTestWindow.png`, `ApicturePreviewWindow.png`).
- Text-bearing files outside pack 2.0.7: `CombatOver.PNG` (2732×1534), `fonts\fontPuzzle0.png` (1024×1024), `minimapIcon\{Drugstore,Forger,Grocer,Inn,Restaurant}.PNG` (16×16), and `layouts\jigsawWindow.xml` (contains hardcoded Chinese `剩余步数:99`).

---

## 7. Uninstalling / Restoring Clean Steam Game

1. Close the game.
2. Delete the files copied from `game_overlay\` (`PAL4.exe`, `d3d9.dll`, `mods\`, `my_italian_files\`, `Setup_And_Verify.bat`, `Switch_Resolution_16x9.bat`, `Sync_Test_Files.bat`).
3. If you also replaced `gamedata\*.cpk`, run Steam → *Properties* → *Installed Files* → *Verify integrity of game files*.
