# PAL4 Translator Test Kit (16:9 HD · Crowdin → Game · No Manager)

**[Italiano](README.it.md)** | **[English](README.en.md)** | **[中文](README.zh-CN.md)** | **[AI Technical Handoff](HANDOFF_AI.md)**

---

## Download Ready-to-Run Package / Scarica il pacchetto pronto / 下载完整运行包

- **GitHub Release (`translator-test-kit-v1.1.0`)**:  
  <https://github.com/DodgeHo/pal4-multilang-localization/releases/tag/translator-test-kit-v1.1.0>
- **Asset**: `PAL4_Translator_TestKit_v1.1.0.zip` (+ `.sha256` checksum)

> **What's new in v1.1.0**:
> - **1-click Crowdin CSV / Chrome JSON → `.csb` / `.db` converter** (`Import_Crowdin_And_Sync.bat` + `mods\scripts\crowdin_to_pal4.py`).
> - **Built-in `daoanlan.wordwrap` v1.0.0**: live font-metric word wrapping for English/Italian/European text — **no manual line wrapping needed!**
> - Safe Italian GBK encoding (`àèéìòù` preserved natively; uppercase `ÀÈÉÌÒÙ` auto-mapped to `A'E'E'I'O'U'`).

> This Git branch (`translator-test-kit`) stores **only lightweight docs, scripts, open-source Source Serif 4 fonts, and source code**. Ready-to-run binaries (`PAL4.exe`, `d3d9.dll`, `modhost.dll`, 5 signed MODs, `PAL4_PackUnPack.exe`) are attached to the GitHub Release ZIP above. **No original Steam game files are included.**

---

## Quick Start

### Italiano
1. Scarica ed estrai **`PAL4_Translator_TestKit_v1.1.0.zip`** dalla [pagina Release](https://github.com/DodgeHo/pal4-multilang-localization/releases/tag/translator-test-kit-v1.1.0).
2. Copia `game_overlay\` nella cartella Steam di *Chinese Paladin 4* (fai prima un backup) ed esegui **`Setup_And_Verify.bat`**.
3. Metti i file CSV/JSON/ZIP scaricati da Crowdin in **`crowdin_input\`**, esegui **`Import_Crowdin_And_Sync.bat`** (nessun ritorno a capo manuale necessario!) e avvia **`PAL4.exe`** (`F12` in gioco per font, dimensioni, word wrap e velocità dialoghi).  
→ Guida completa: **[README.it.md](README.it.md)**

### English
1. Download and extract **`PAL4_Translator_TestKit_v1.1.0.zip`** from the [Release page](https://github.com/DodgeHo/pal4-multilang-localization/releases/tag/translator-test-kit-v1.1.0).
2. Copy `game_overlay\` into your Steam *Chinese Paladin 4* folder (back up first) and run **`Setup_And_Verify.bat`**.
3. Drop Crowdin CSV/JSON/ZIP exports into **`crowdin_input\`**, run **`Import_Crowdin_And_Sync.bat`** (no manual line wrapping needed!), and launch **`PAL4.exe`** (`F12` in-game for font sizes, HD scales, word wrap, and dialogue speed).  
→ Full guide: **[README.en.md](README.en.md)**

### 中文
1. 从 [Release 页面](https://github.com/DodgeHo/pal4-multilang-localization/releases/tag/translator-test-kit-v1.1.0)下载并解压 **`PAL4_Translator_TestKit_v1.1.0.zip`**。
2. 将 `game_overlay\` 全部内容复制到 Steam 游戏目录（先备份），运行一次 **`Setup_And_Verify.bat`**。
3. 把从 Crowdin 导出的 CSV/JSON/ZIP 放进 **`crowdin_input\`**，双击 **`Import_Crowdin_And_Sync.bat`**（自动转为 `.csb`/`.db` 并同步，**无需手动换行**），然后启动 **`PAL4.exe`**（游戏内按 `F12` 调字号、高清倍率、自动换行与对白速度）。  
→ 完整指南：**[README.zh-CN.md](README.zh-CN.md)**
