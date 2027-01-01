# PAL4 Translator Test & Handoff Package — AI Technical Handoff

> 生成日期 / Date: 2027-01-02 (v1.1.0)
> GitHub 分支 / Branch: <https://github.com/DodgeHo/pal4-multilang-localization/tree/translator-test-kit>
> GitHub Release: <https://github.com/DodgeHo/pal4-multilang-localization/releases/tag/translator-test-kit-v1.1.0>
> 三语说明 / Trilingual Docs: [README.md](README.md) · [README.it.md](README.it.md) · [README.en.md](README.en.md) · [README.zh-CN.md](README.zh-CN.md)
> 本地镜像 / Local copy: `F:\pal4_multi_languages\PAL4_Italian_Test_Handoff_20270101\`
> 适用范围: 《仙剑奇侠传四》Steam 版多语言（首发意语）翻译快速测试（无管理器、零 Steam 原版文件、Crowdin CSV/JSON 一键转 `.csb`/`.db`、16:9 高清 UI + Source Serif 4 + 运行时字号调节 + 运行时自动按词换行 + 对白加速 + CPK 打包工具）

---

## 1. Architecture: Manager-Free Direct Loading

`d3d9.dll` (proxy) loads `mods\modhost.dll` directly when the running executable filename is `PAL4.exe` (or `PAL4-LAA.exe`). It does **not** require `PAL4Mods.exe`, `Uninstall-PAL4Mods.exe`, or `mods\cli.exe`.

- Source evidence: `F:\pal4_inject\src\proxy\d3d9_proxy.cpp` (`StartHostOnce()`), `F:\pal4_inject\src\runtime\mod_session.cpp` (`StartModSession()`).
- Steam's original `launch.exe` (SHA-256 `DE23219D...`) is **not** RW 1.1 and is ignored by `d3d9.dll`, so this package ships **RW 1.1 `PAL4.exe`** (SHA-256 `9B7F7824B47CB6A06893A544323BB4F9692A79321A052AEABB341CE4035F88C3`).
- `d3d9.dll`, `mods/modhost.dll`, `mods/proxy-owner`, and `mods/THIRD_PARTY_NOTICES.txt` come from the same build (`PAL4Plus_Host_v0.3.46_win32.zip`).

---

## 2. Exact Package Inventory (Zero Steam Original Files)

| Path | Size / Source | Notes |
| --- | --- | --- |
| `game_overlay\PAL4.exe` | 5,406,720 B (RW 1.1) | Steam does not ship RW 1.1; required by host & native MODs |
| `game_overlay\d3d9.dll` | 94,720 B (v0.3.46) | D3D9 proxy loader |
| `game_overlay\mods\modhost.dll` | 1,546,752 B (v0.3.46) | Runtime hook host & loose overlay engine |
| `game_overlay\mods\proxy-owner` | 65 B (v0.3.46) | Host marker |
| `game_overlay\mods\THIRD_PARTY_NOTICES.txt` | 3,142 B (v0.3.46) | Third-party notices |
| `game_overlay\config.cfg` | 115 B | Binary config preset: `1280x720`, windowed (`fullscreen=0`), `sync=1`, `widescreen=0` |
| `game_overlay\mods\display.ini` | — | `borderless=0`, `laa=0`, `steam=0`, `dpi_aware=1` |
| `game_overlay\mods\fonts\SourceSerif4_*.ttf` + `OFL.txt` | 4 weights (400/500/600/700) | Verified 915 BMP glyphs each; **0 missing** Italian chars (`àèéìòùÀÈÉÌÒÙîÎçÇ«»—–…’‘“”€`) |
| `game_overlay\mods\packages\aither.widescreen_hd_redrawn\versions\2.0.15\` | ~203 MB | Signed native MOD + `aither_widescreen.cpk` (requires **16:9** resolution!) |
| `game_overlay\mods\packages\daoanlan.font_size\versions\1.0.0\` | 116 KB DLL (static `/MT`) | Custom signed native MOD overriding `dialog_simsun` / `system` / `systemBold` point sizes at runtime |
| `game_overlay\mods\packages\aither.dialogue_font\versions\0.1.30\` | 321 KB DLL | Latest official signed release (SHA-256 `27a3e5a6...99d`) |
| `game_overlay\mods\packages\daoanlan.wordwrap\versions\1.0.0\` | 86 KB DLL (static `/MT`) | Signed native MOD: live font-metric word wrapping for English/Italian/European Latin inside `OIRAMLOOK.dll` (`RichText::TextGlyph::splitByWidth`) — eliminates manual line wrapping |
| `game_overlay\mods\packages\daoanlan.dialogue_speed\versions\1.0.1\` | 112 KB DLL | Signed native MOD (~4× dialogue typing speed) |
| `game_overlay\mods\packages\state.json` | — | Enables all 5 MODs in priority order |
| `game_overlay\Import_Crowdin_And_Sync.bat` / `mods\scripts\import_crowdin.ps1` | pure ASCII | 1-click Crowdin CSV/Chrome JSON/ZIP → `.csb`/`.db` converter + overlay sync |
| `game_overlay\mods\scripts\crowdin_to_pal4.py` + `pal4_key_map.json` | pure Python stdlib + 713 KB pure ASCII map | Built-in read-only CPK+LZO1X extractor, maps **9,532/9,532** `D#####` & **4,875/4,875** `B#####` keys (zero copyrighted game text in key map), lossless `S1`/`S2` DB round-trip verification, safe Italian GBK encoding (`àèéìòù` native; `ÀÈÉÌÒÙ`→`A'E'E'I'O'U'`), NO manual line wrapping |
| `game_overlay\Setup_And_Verify.bat` / `mods\scripts\setup_env.ps1` | pure ASCII | Writes absolute `SourceSerif4` paths, enforces 16:9 `config.cfg`, checks x86 `msvcp140.dll >= 14.40` |
| `game_overlay\Switch_Resolution_16x9.bat` / `mods\scripts\switch_res.ps1` | pure ASCII | Replaces old 11 MB 4:3 `Config.exe`; supports 720p/900p/1080p/1440p + windowed/fullscreen |
| `game_overlay\Sync_Test_Files.bat` / `mods\scripts\sync_test_files.ps1` | pure ASCII | Mirrors `my_italian_files\gamedata\` into unsigned `local.italian_test` at `state.json` `order[0]` |
| `tools\PAL4_PackUnPack\` | Exe + `src\` + helper | Excludes `build/`; clean staging wrapper prevents incremental overwrite trap |

Omitted intentionally:
- All Steam original files (`gamedata/*.cpk`, `launch.exe`, `OIRAMLOOK.dll`, `CEGUIBase.dll`, `Mss32.dll`, `binkw32.dll`, etc.).
- `PAL4Mods.exe` (15.5 MB), `Uninstall-PAL4Mods.exe` (10.7 MB), `mods\cli.exe` (1.3 MB).
- `F:\PAL4_EnglishMod\1.1b\Config.exe` (11.2 MB PyInstaller wrapper whose presets are only 4:3/16:10, no 16:9).
- `F:\PAL4_EnglishMod\1.1b\config.cfg` (`1280x960` is 4:3, which causes `aither.widescreen_hd_redrawn` to disable itself!).
- Signing private keys (NEVER include any `.key` / `.p4key` file!).

---

## 3. Why `daoanlan.font_size` Exists & How It Avoids Conflicts

1. **Problem**: In 16:9 mode, `aither_widescreen_hd.dll` hooks `CreateFileA/W` and redirects `gamedata\ui.cpk` to its own signed `aither_widescreen.cpk` (`dialog_simsun=20`, `system=13`, `systemBold=13`).
   - Editing `ui.cpk` does nothing in 16:9 mode.
   - Modifying `aither_widescreen.cpk` breaks SHA-256/`mod.sig` verification in `Store::Active()`, causing the host to reject the entire 16:9 MOD.
   - `.font` files do **not** pass through `modhost.dll`'s loose file overlay (`OpenPackageResourceFile`).
   - `aither.dialogue_font` swaps fonts & sets HD supersampling multipliers, but does **not** change logical `Size`.
2. **Solution (`F:\pal4_font_size\`)**:
   - Compiled with MSVC x86 `/MT` static CRT (`imports = ['KERNEL32.dll']` only; zero VC++ runtime dependency).
   - Signed with `daoanlan` P-256 key (public key prefix `3a2dd8f8...`).
   - **Zero-conflict seam**: Does **NOT** hook `CEGUI::Font::constructor_impl` (`0x0B6120`, already hooked by `aither.dialogue_font`). Instead, it patches only the 4-byte `rel32` displacement of the direct `CALL` in `Font_xmlHandler::elementStart` at **`CEGUIBase.dll + 0x0BA36D`** (`E8 AE BD FF FF` → `0x0B6120`).
   - After modifying `point_size` for `dialog_simsun` (default `16`), `system` (default `12`), or `systemBold` (default `12`), it forwards directly to `constructor_impl`, so `aither.dialogue_font` still receives the call and renders `SourceSerif4` + HD supersampling at the new logical size.
   - Subscribes `PAL4_MOD_EVENT_BOOTSTRAP` with `PAL4_MOD_BEFORE` (matching `mod_session.cpp` `SupportsEventPhase`), `SETTING` with `AFTER`, and `FRAME` with `AFTER`.

---

## 4. Critical Audit of Author's `ToBeCompressed-*` Folders (Point 5)

| Author Folder | Exact Steam CPK | Audit Result |
| --- | --- | --- |
| `ToBeCompressed-database` | `database.cpk` (NOT `basedata.cpk`) | **3/3 complete**: `combatDb.db`, `Pal4db.db`, `shopdb.db`. **Warning**: `F:\PAL4_script\pal4-pack-tool\OriginalCPK-database\database.cpk` (1,311,575 B) on the author's PC is English-modified, NOT Steam original (1,277,861 B). Translator MUST copy from her own Steam `gamedata\database.cpk`. |
| `ToBeCompressed-script` | `script.cpk` (NOT `scripts.cpk`) | **37/37 `.csb` complete**: `M01–M20`, `Q01–Q14`, `music.csb`, `script.csb`, `worldmap.csb`. The other 37 files in `script.cpk` are `.info` metadata and do not need editing. |
| `ToBeCompressed-ui` | `ui.cpk` (redirected to `aither_widescreen.cpk` in 16:9!) | **Incomplete + wrong dimensions**:<br>1. **17 PNGs are old 4:3 low-res sizes** (e.g. `biaoti0.png` 1024×1024 instead of 3584×2944 in 16:9 HD pack `2.0.7`).<br>2. **Missing 8 atlases** referenced in `多语言制作包_2.0.7\位置与译文.json`: `imagesets/biaoti30.png`, `imagesets/zhujiemian0.png`, `imagesets/ACastWindow.png`, `imagesets/AlntroductionWindow.png`, `imagesets/AloadWindow.png`, `imagesets/AmoviePreviewWindow.png`, `imagesets/APalTestWindow.png`, `imagesets/ApicturePreviewWindow.png`.<br>3. **Extra non-2.0.7 text-bearing files to remind the translator about**: `CombatOver.PNG` (16:9: `2732x1534`), `fonts/fontPuzzle0.png` (16:9: `1024x1024`), `minimapIcon/{Drugstore,Forger,Grocer,Inn,Restaurant}.PNG` (`16x16`), and **`layouts/jigsawWindow.xml`** (hardcoded Chinese `剩余步数:99`). |

---

## 5. Multi-Language Pack 2.0.7 Integration

1. Author's source asset pack: `多语言制作包_2.0.7` (16:9 HD blank atlases + tile metadata).
2. Translator places finished four-digit PNG tiles in `多语言制作包_2.0.7\译图\`, then runs `.\回填译图.ps1`.
3. Import generated atlases directly into this test environment:
   ```powershell
   .\mods\scripts\sync_test_files.ps1 -ImportBackfillDir "path\to\回填结果_YYYYMMDD_..."
   ```
4. Note: `aither.widescreen_hd_redrawn` v2.0.15 uses `aither_widescreen.cpk` SHA-256 `D268BDD8...`, which is newer than the archived `12 正式 CPK\aither_widescreen.cpk` (v1.0.1, `E44B2855...`) inside `2.0.7\素材归档_1.0.1`. Because `sync_test_files.ps1` places `local.italian_test` at `order[0]`, loose PNG overrides in `my_italian_files\gamedata\ui\imagesets\` always take precedence over `aither_widescreen.cpk`.

---

## 6. Verification Checklist (Real Machine — `NEEDS_REVIEW`)

Real Steam game directories were **not** modified during packaging. After copying `game_overlay\` into a test Steam copy and running `Setup_And_Verify.bat` + `PAL4.exe`, verify the following in `mods\mod_host.log`:

1. Host loaded all 4 MODs:
   - `mod_loaded id=aither.widescreen_hd_redrawn version=2.0.15`
   - `mod_loaded id=daoanlan.font_size version=1.0.0`
   - `mod_loaded id=aither.dialogue_font version=0.1.30`
   - `mod_loaded id=daoanlan.dialogue_speed version=1.0.1`
2. `aither.widescreen_hd_redrawn` opened its 16:9 archive:
   - `Aither UI archive opened from the enabled MOD` (NOT `skipped outside 16:9`).
3. **`daoanlan.font_size` (`NEEDS_REVIEW` until first live launch)**:
   - `font_size: hooked XML callsite RVA 0xBA36D (dialog=16 system=12 bold=12)`
   - `font_size: font=dialog_simsun orig=20 -> new=16`
   - `font_size: font=system orig=13 -> new=12`
   - `font_size: font=systemBold orig=13 -> new=12`
4. `aither.dialogue_font` applied `SourceSerif4` + HD supersampling:
   - `font=dialog_simsun action=using_selected_font ...`
   - `HD:` entries present.
5. `daoanlan.dialogue_speed`:
   - `dialogue_speed: patched OIRAMLOOK.dll (4 sites)`
6. `mods\loose_file_load.log` shows `"event":"override"` for any files placed in `my_italian_files\gamedata\`.

---

## 7. Known Risks & Notes

- **32-bit VC++ Runtime**: `daoanlan.font_size` uses static `/MT` CRT (`KERNEL32.dll` only), but third-party `aither.*` native MODs require Microsoft Visual C++ 2015–2022 Redistributable (x86) with `msvcp140.dll >= 14.40`. `Setup_And_Verify.bat` checks and warns automatically.
- **Line Wrapping**: Changing font from Chinese `kai.ttf` to Latin `SourceSerif4` and lowering `dialog_simsun` from `20` to `16` affects text wrapping width inside `.csb` scripts; calibrate final pixel-width wrapping against in-game screenshots.
- **CEGUI Encoding**: CEGUI 0.4.1 / PAL4 expects appropriate single-byte/UTF-8 handling for accented Latin characters (`àèéìòù`); verify accented characters render correctly in both `.db` and `.csb` on first live launch.
