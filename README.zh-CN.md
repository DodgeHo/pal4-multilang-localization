# PAL4 多语言译者测试包（16:9 高清 · Crowdin 一键转入 · 免管理器）

[⬅ 返回首页](README.md) | [Italiano](README.it.md) | [English](README.en.md) | **[中文](README.zh-CN.md)** | [AI 技术交接](HANDOFF_AI.md)

**下载完整运行包**：[Release `translator-test-kit-v1.1.0`](https://github.com/DodgeHo/pal4-multilang-localization/releases/tag/translator-test-kit-v1.1.0)（`PAL4_Translator_TestKit_v1.1.0.zip`）

本测试包支持直接把 **Crowdin 导出的 CSV / Chrome JSON** 一键转为 `.csb` 和 `.db`，并在**不安装** `PAL4Mods.exe` 管理器的情况下快速进行 **16:9 高清**实机测试（含 Source Serif 4、字号调节、运行时自动按词换行与 4× 对白加速）。包内**不含任何 Steam 原版游戏文件**。

---

## 1. 首次安装

1. **先备份**你的 Steam 版《仙剑奇侠传四》（`Chinese Paladin 4`）目录，或事后通过 Steam「验证游戏文件的完整性」还原。
2. 打开游戏目录：Steam 库 → 右键《仙剑奇侠传四》→ 管理 → 浏览本地文件。
3. 解压 `PAL4_Translator_TestKit_v1.1.0.zip`，将 **`game_overlay\` 里的全部内容**复制到游戏根目录。
4. 双击运行 **`Setup_And_Verify.bat`**：核查 Steam 必要文件、自动配置 `SourceSerif4` 字体路径、确保 `config.cfg` 为 **16:9**（默认 `1280x720` 窗口化），并检测 x86 VC++ 运行库（`msvcp140.dll >= 14.40`）。
5. **使用 Crowdin CSV → `.csb`/`.db` 转换脚本需安装 Python 3.9+**（零第三方依赖）：`winget install Python.Python.3.12` 或 `https://www.python.org/downloads/`。

> **务必直接运行 `PAL4.exe` 启动游戏**（不要运行 Steam 的 `launch.exe`）。

---

## 2. Crowdin CSV / JSON 一键导入游戏（v1.1.0 新增！）

1. 将 Crowdin 导出的文件放进 **`crowdin_input\`**：
   - Crowdin CSV（如 `03_dialogue_it.csv`、`04_database_it.csv`）
   - **或** Chrome JSON 文件/文件夹（如 `M01.json`、`01_items_recipes.json`）
   - **或** Crowdin 下载的整个 `.zip` 包！
2. 双击 **`Import_Crowdin_And_Sync.bat`**（也支持直接把 CSV/JSON/ZIP 拖放到 `.bat` 上）：
   - **只读**解压 Steam 原版 `script.cpk` 与 `database.cpk` 作为底包，绝不修改原包。
   - 自动将译文回写生成 `.csb` 与结构化自校验的 `.db`，输出到 `my_italian_files\gamedata\`。
   - **无需手动换行**：内置 **`daoanlan.wordwrap`** MOD 在运行时按真实字体宽度自动按词换行！
   - **意语 GBK 安全编码**：小写重音字母 `à è é ì ò ù` 原生保留；GBK 不支持的大写重音 `À È É Ì Ò Ù` 与 `«» €` 自动安全回退为 `A' E' E' I' O' U'`、`""`、`EUR` 并打印统计。
   - 自动同步为最高优先级 `local.italian_test`。
3. 启动 **`PAL4.exe`** 即可看到译文效果！

---

## 3. 手动测试 16:9 UI 贴图与其他文件

测试多语言制作包 **2.0.7** 的 16:9 高清图集、`CombatOver.PNG`、`fontPuzzle0.png`、`minimapIcon\*.PNG`、`layouts\jigsawWindow.xml` 时：
1. 放到 `my_italian_files\gamedata\...` 对应路径。
2. 双击 **`Sync_Test_Files.bat`**（或直接导入 `回填译图.ps1` 的输出）：
   ```powershell
   .\mods\scripts\sync_test_files.ps1 -ImportBackfillDir "C:\路径\回填结果_20270101_..."
   ```
3. 启动 **`PAL4.exe`**。

---

## 4. 字体、字号、自动换行与对白加速（`F12` 菜单）

在 **16:9 模式**下，`aither.widescreen_hd_redrawn` 使用自身签名的 `aither_widescreen.cpk`，**在 `ui.cpk` 里改 `.font` 不会生效**。请使用游戏内 **`F12`** 菜单：

- **运行时字号调节（`daoanlan.font_size`）**：默认 `dialog=16`、`system=12`、`systemBold=12`（原版 `20/13/13`，填 `0` 保留原版）。改完需**重启 `PAL4.exe`**。
- **替换字体与高清化（`aither.dialogue_font`）**：默认挂载 `mods\fonts\` 里的 **Source Serif 4**（400/500/600/700）。720p–1080p 默认倍率 `1.8 / 1.0 / 1.0`（1440p+ 建议 `3.6 / 2.0 / 2.0`）。
- **拉丁语自动换行（`daoanlan.wordwrap`）**：默认开启，支持欧洲/意语重音字母词边界；可在 `F12` 实时开关。
- **对白加速（`daoanlan.dialogue_speed`）**：默认开启（约 4×），可在 `F12` 实时开关。

---

## 5. 切换 16:9 分辨率

双击 **`Switch_Resolution_16x9.bat`**（`1280x720`、`1600x900`、`1920x1080`、`2560x1440`）。  
> **请勿使用 `1280x960` 等 4:3 分辨率**，否则 16:9 高清宽屏 UI 会退回原版 4:3 UI。

---

## 6. 打包可分发 CPK（`tools\PAL4_PackUnPack\`）

转换后的 `.csb` 和 `.db` 已就绪在 `my_italian_files\gamedata\EditData\script\` 与 `my_italian_files\gamedata\database\`。如需最终打包 `database.cpk` / `script.cpk` / `ui.cpk`，使用 **`tools\PAL4_PackUnPack\Pack_CPK_Helper.bat`**（务必使用自己 Steam `gamedata\` 的原版 `.cpk` 当底包）。

---

## 7. 额外 UI 检查项与卸载

- 除 **多语言制作包 2.0.7**（含旧 4:3 清单漏掉的 8 张 16:9 图集：`biaoti30.png`、`zhujiemian0.png`、`ACastWindow.png`、`AlntroductionWindow.png`、`AloadWindow.png`、`AmoviePreviewWindow.png`、`APalTestWindow.png`、`ApicturePreviewWindow.png`）外，还请留意 `CombatOver.PNG`、`fonts\fontPuzzle0.png`、`minimapIcon\{Drugstore,Forger,Grocer,Inn,Restaurant}.PNG` 及 `layouts\jigsawWindow.xml`（含硬编码中文 `剩余步数:99`）。
- **卸载**：关闭游戏，删除从 `game_overlay\` 复制的文件。若改过 `gamedata\*.cpk`，用 Steam「验证游戏文件的完整性」还原。
