# PAL4 Multi-Language Localization

Community-driven, non-commercial open-source localization hub and tooling for **Sword and Fairy 4 (Chinese Paladin 4 / 仙剑奇侠传四)**.

- **Translation Portal (Crowdin)**: <https://crowdin.com/project/pal4-multi-lang>
- **License**: [MIT License](LICENSE) (applies to repository tooling, schemas, and community localization contributions; *Sword and Fairy 4* trademarks and original game assets belong to their respective owners).

## Project History & Ecosystem Lineage

This repository expands our existing open-source *Sword and Fairy 4* localization effort into a multi-language collaborative platform (English, Traditional Chinese, Japanese, Italian, Spanish, Russian, Vietnamese, Portuguese, Korean, and more):

- **Predecessor English Localization Repository** (active since March 2026, MIT License, v0.7.0):  
  <https://github.com/DodgeHo/PAL4_EnglishMod>
- **Companion Open-Source Mod Host & Injection Framework** (`PAL4Plus`, active since April 2026):  
  <https://github.com/betesla/pal4_inject> (mirror: <https://gitee.com/betesla/pal4_inject>)

## Dataset Overview

All text files use Crowdin-compatible **Chrome JSON** (`{"ID": {"message": "...", "description": "..."}}`), preserving fixed IDs, neighboring dialogue context, UI box dimensions, and markup warnings.

| Category | Source Files | Canonical Keys | Notes |
|---|---|---:|---|
| Dialogue (`source/zh-CN/dialogue/`) | 34 chapter files (`M01.json`–`Qxx.json`) | 9,532 | Includes `Prev`/`Next` line context & `<colour>`/`<dc0>` tag hints |
| Database (`source/zh-CN/database/`) | 6 grouped files (`01`–`06`) | 4,875 | Items, recipes, equipment, skills, quests, monsters, combat, help/quiz |
| UI Labels (`source/zh-CN/ui/ui_labels.json`) | 1 file | 131 | Deduplicated logical controls covering all 266 HD 2.0.7 atlas tiles |
| OpenPAL4 (`source/zh-CN/openpal4/*.json`) | 3 files (`launcher`, `game_ui`, `tools`) | 556 | OpenPAL4 engine UI, cross-platform launcher & companion tools |
| Glossary (`glossary/pal4_glossary.csv`) | 1 multilingual CSV | 455 | Crowdin-ready columns (`zh-CN`, `en`, `zh-TW`, `ja` draft v0.2) |
| **Total Source Strings** | **44 JSON files** | **15,094** | ~401,000+ Chinese source characters |

### Current Baselines in `locales/`
- **`zh-CN` (Source, locked)**: 15,094 / 15,094 (100%)
- **`zh-TW` (Traditional Chinese)**: 15,094 / 15,094 (100% — original TC disc assets + OpenPAL4 initial draft)
- **`en` (English 0.7.0 baseline)**: 9,532 dialogue + 4,875 database + 121 transcribed UI labels (10 icon-only/missing HD 2.0.7 tiles left open) + 556 OpenPAL4 initial draft
- **`ja` / `it` (Japanese / Italian initial drafts)**: 556 / 556 OpenPAL4 (`openpal4/*.json`) initial translations; remaining PAL4 dialogue/database/UI open for community translation
- **AI Proofreading Bundle** (`data/en_ai_review_1784.json`): 1,784 review items (+ 95 alternate suggestions) ready to import into Crowdin as non-destructive **candidate suggestions + comments**.

## How Collaboration & Disagreement Handling Works

- **One immutable source (`zh-CN`)**: Improving English never invalidates other target languages.
- **English as reference**: Contributors translating into Italian, Spanish, or other languages can view `zh-CN` alongside the latest `en` draft.
- **All opinions preserved**: Multiple translators can submit competing suggestions on the same line, attach reasoning comments, and upvote (`+1`). Proofreaders select one approved translation for builds while every rejected candidate remains archived.
- **Full re-voice planned for English**: Reviewers can polish English freely without being locked to older voice-line durations.

See [docs/translator_guide.md](docs/translator_guide.md) and [docs/ui_en_ocr_review.md](docs/ui_en_ocr_review.md) for details.

## CLI Tools (`tools/`)

```bash
# 1. Validate Chrome JSON schemas, keys, CEGUI tags, newlines, and UI zone separators
python tools/validate_l10n.py

# 2. Preview importing 1,784 AI proofreading suggestions + 95 alt suggestions to Crowdin
python tools/import_ai_review.py --dry-run

# 3. Live import to Crowdin API v2 (tokens read strictly from environment variables)
export CROWDIN_PROJECT_ID="<your_project_id>"
export CROWDIN_PERSONAL_TOKEN="<your_token>"
python tools/import_ai_review.py --as-issue

# 4. Upload representative UI reference PNGs & tag UI_* strings (requires local UI pack)
python tools/upload_ui_screenshots.py --workspace-root .. --dry-run

# 5. Export any locale back to flat CSVs for PAL4 mod packing
python tools/export_for_mod.py --locale en --out-dir export_out/en

# 6. Bidirectional sync with OpenPAL4 (launcher/i18n, assets/i18n, tools/i18n)
python tools/sync_openpal4.py --to-crowdin --openpal4-root F:\OpenPAL4
python tools/sync_openpal4.py --to-openpal4 --codegen --openpal4-root F:\OpenPAL4
python tools/sync_openpal4.py --check --openpal4-root F:\OpenPAL4

# 7. Upload OpenPAL4 sources & initial 4-language drafts to Crowdin API v2
python tools/upload_openpal4_crowdin.py --dry-run
python tools/upload_openpal4_crowdin.py
```

---

## 中文简介

这里是《仙剑奇侠传四》**非商业开源多语言本地化协作仓库**，与 Crowdin 平台双向同步：<https://crowdin.com/project/pal4-multi-lang>。

- **唯一源语言**：`zh-CN`（简体中文，共 **15,094 条**固定 ID：对白 9,532 + 数据库 4,875 + UI 逻辑词条 131 / 覆盖 266 张贴图切片 + OpenPAL4 引擎与启动器 556）。
- **多人分歧留痕**：两三位译者意见不同时，均可通过 Crowdin 的 **Suggestions（候选建议）+ 投票 + 评论区**完整保留，由各语种 Proofreader 拍板定稿，备选方案永久可查。
- **英语与 AI 校对**：`locales/en/` 载入 0.7.0 英语全量文本及目视识别后的 UI 英文；`data/en_ai_review_1784.json` 含 1,784 条 AI 校对建议（及 95 条另一版建议），可通过 `tools/import_ai_review.py` 无覆盖导入 Crowdin。
- **繁中基线**：`locales/zh-TW/` 已从繁体版原盘资源对齐提取（100% 覆盖）。
- **术语表**：`glossary/pal4_glossary.csv` 含 455 条权威中英术语，并已挂载部分繁中与日语草案（v0.2）。
- **本地化规则与 UI 核对表**：详见 [docs/translator_guide.md](docs/translator_guide.md) 与 [docs/ui_en_ocr_review.md](docs/ui_en_ocr_review.md)。
