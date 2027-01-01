# PAL4 多语言译者测试包（16:9 高清 · 轻量免管理器）

[⬅ 返回首页](README.md) | [Italiano](README.it.md) | [English](README.en.md) | **[中文](README.zh-CN.md)** | [AI 技术交接](HANDOFF_AI.md)

**下载完整运行包**：[Release `translator-test-kit-v1.0.0`](https://github.com/DodgeHo/pal4-multilang-localization/releases/tag/translator-test-kit-v1.0.0)（`PAL4_Translator_TestKit_v1.0.0.zip`）

本测试包用于在**不安装**臃肿的 `PAL4Mods.exe` 管理器的前提下，快速实机测试译文、16:9 高清 UI 图集、替换字体、字号与对白加速。包内**不含任何 Steam 原版游戏文件**（仅包含宿主必需的 RW 1.1 `PAL4.exe`）。

---

## 1. 首次安装

1. **先备份**你的 Steam 版《仙剑奇侠传四》（`Chinese Paladin 4`）目录，或事后通过 Steam「验证游戏文件的完整性」还原。
2. 打开游戏目录：Steam 库 → 右键《仙剑奇侠传四》→ 管理 → 浏览本地文件。
3. 解压 `PAL4_Translator_TestKit_v1.0.0.zip`，将 **`game_overlay\` 里的全部内容**复制到游戏根目录（合并文件夹；如需直接切到 1280×720 窗口化，可覆盖 `config.cfg`）。
4. 双击运行 **`Setup_And_Verify.bat`**：
   - 核查 Steam 必要文件（`gamedata\ui.cpk`、`database.cpk`、`script.cpk`）。
   - 自动将 `SourceSerif4` 字体绝对路径写入 `mods\packages\aither.dialogue_font\settings.json`。
   - 确保 `config.cfg` 为 **16:9** 分辨率（默认 `1280x720` 窗口化）。
   - 检测 32 位 VC++ 运行库（`msvcp140.dll >= 14.40`，第三方原生 MOD `aither.*` 需要）。如提示缺失或过旧，请安装 `https://aka.ms/vs/17/release/vc_redist.x86.exe`。

> **务必直接运行 `PAL4.exe` 启动游戏**（不要点 Steam 的「开始游戏」，也不要运行 `launch.exe`）。`d3d9.dll` 宿主代理仅对 `PAL4.exe` 生效。

---

## 2. 日常快速测试（无需重打 CPK！）

松散覆盖层优先级高于 Steam 原版 CPK 和 `aither_widescreen.cpk`，改完文本或贴图可直接进游戏看效果：

1. 按原游戏相对路径，把修改后的文件放进 `my_italian_files\gamedata\`：
   - `my_italian_files\gamedata\database\Pal4db.db`
   - `my_italian_files\gamedata\database\shopdb.db`
   - `my_italian_files\gamedata\database\combatDb.db`
   - `my_italian_files\gamedata\EditData\script\M01.csb`（`M01–M20`、`Q01–Q14`、`music.csb`、`script.csb`、`worldmap.csb`）
   - `my_italian_files\gamedata\ui\imagesets\*.png`（来自**多语言制作包 2.0.7** 的 16:9 高清图集）
   - `my_italian_files\gamedata\ui\CombatOver.PNG`
   - `my_italian_files\gamedata\ui\fonts\fontPuzzle0.png`
   - `my_italian_files\gamedata\ui\minimapIcon\*.PNG`
   - `my_italian_files\gamedata\ui\layouts\jigsawWindow.xml`
2. 双击运行 **`Sync_Test_Files.bat`**：
   - 自动将文件同步为最高优先级的本地内容包 `local.italian_test` 并重算 SHA-256。
   - 如使用了 `多语言制作包_2.0.7\回填译图.ps1`，可直接导入其输出目录：
     ```powershell
     .\mods\scripts\sync_test_files.ps1 -ImportBackfillDir "C:\路径\回填结果_20270101_..."
     ```
3. 启动 **`PAL4.exe`**。

---

## 3. 字体、字号与对白加速（16:9 模式）

在 **16:9 模式**下，`aither.widescreen_hd_redrawn` 会将 `gamedata\ui.cpk` 重定向到它自己签名的 `aither_widescreen.cpk`。因此：
- **在 `ui.cpk` 里改 `.font` 不会在 16:9 模式下生效**（直接改 `aither_widescreen.cpk` 则会破坏 `mod.sig` 签名校验导致整个 16:9 MOD 被拒载）。
- 请改用本包内置的 MOD：

### 运行时字号调节（`daoanlan.font_size`）
- 游戏内按 **`F12`** → `Font Size Override / 字体字号调节`，**或**直接编辑 `mods\packages\daoanlan.font_size\settings.json`：
  ```json
  {
    "enabled": true,
    "dialog_size": 16,
    "system_size": 12,
    "system_bold_size": 12
  }
  ```
- 原版 `.font` 字号为对白 `20`、普通 UI `13`、粗体 UI `13`。填 `0` 表示保留原版字号。
- 修改字号后需**重启 `PAL4.exe`** 生效。

### 替换字体与高清化（`aither.dialogue_font`）
- `mods\fonts\` 内置 **Source Serif 4**（SIL OFL 1.1，已验证完整覆盖意语重音字母 `àèéìòùÀÈÉÌÒÙîÎçÇ` 与 `«»—–…’‘“”€`）：
  - `SourceSerif4_400Regular.ttf`（默认用于对白与普通 UI）
  - `SourceSerif4_500Medium.ttf`
  - `SourceSerif4_600SemiBold.ttf`（默认用于粗体 UI）
  - `SourceSerif4_700Bold.ttf`
- 按 **`F12`** 或修改 `mods\packages\aither.dialogue_font\settings.json` 可切换字重及高清倍率（720p–1080p 默认 `1.8 / 1.0 / 1.0`；1440p+ 建议 `3.6 / 2.0 / 2.0`）。

### 对白加速（`daoanlan.dialogue_speed`）
- 默认开启（约 4 倍速出字），可在 **`F12`** 面板中随时实时开关。

---

## 4. 切换 16:9 分辨率

双击 **`Switch_Resolution_16x9.bat`** 可切换以下 16:9 预设：
- `1280 x 720`（默认，窗口化）
- `1600 x 900`
- `1920 x 1080`（推荐全高清）
- `2560 x 1440`

> **请勿使用 `1280x960` 等 4:3 分辨率！** `config.cfg` 不是 16:9 时，16:9 高清宽屏 UI 会自动跳过自身图集并退回原版 4:3 UI。

---

## 5. 打包可分发 CPK（`tools\PAL4_PackUnPack\`）

最终需要打包分发 `.cpk` 时，请使用 `tools\PAL4_PackUnPack\Pack_CPK_Helper.bat`（详见 `tools\PAL4_PackUnPack\README_PACK_TOOL.md`）。
- **Steam 准确文件名**：`database.cpk`、`script.cpk`、`ui.cpk`。
- **务必使用自己 Steam `gamedata\` 目录下的原版 `.cpk` 作为底包**，不要拿已修改的 `.cpk` 当底包。

---

## 6. 16:9 UI 额外文件核对提醒

除 `database`（3/3 `.db`）与 `script`（37/37 `.csb`）外，16:9 UI 还需留意：
- **多语言制作包 2.0.7** 中的全部图集（含旧版 4:3 清单漏掉的 8 张 16:9 图集：`biaoti30.png`、`zhujiemian0.png`、`ACastWindow.png`、`AlntroductionWindow.png`、`AloadWindow.png`、`AmoviePreviewWindow.png`、`APalTestWindow.png`、`ApicturePreviewWindow.png`）。
- 不在 2.0.7 图集清单内的含字文件：`CombatOver.PNG`（2732×1534）、`fonts\fontPuzzle0.png`（1024×1024）、`minimapIcon\{Drugstore,Forger,Grocer,Inn,Restaurant}.PNG`（16×16），以及 `layouts\jigsawWindow.xml`（含硬编码中文 `剩余步数:99`）。

---

## 7. 卸载 / 还原 Steam 原版

1. 关闭游戏。
2. 删除从 `game_overlay\` 复制的文件（`PAL4.exe`、`d3d9.dll`、`mods\`、`my_italian_files\`、`Setup_And_Verify.bat`、`Switch_Resolution_16x9.bat`、`Sync_Test_Files.bat`）。
3. 如果也替换过 `gamedata\*.cpk`，在 Steam → 属性 → 已安装文件 → 点击「验证游戏文件的完整性」即可还原。
