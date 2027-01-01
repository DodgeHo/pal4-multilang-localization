# PAL4 Translator & Reviewer Guide

## 1. Source vs. Reference Languages

- **Source Language (locked)**: `zh-CN` (Simplified Chinese original game text, 15,094 canonical keys: 14,538 PAL4 game script/DB/UI + 556 OpenPAL4 engine/launcher/tools).
- **Recommended Reference**: Turn on **English (`en`)** as an intermediate/reference language in Crowdin if you prefer working from English alongside Chinese. Traditional Chinese (`zh-TW`) is also extracted directly from the original Traditional Chinese release for reference.

> **Why is `zh-CN` the source instead of `en`?**  
> Because the English script is actively being refined and re-voiced. Keeping `zh-CN` locked guarantees that improving an English sentence never marks Japanese, Italian, Spanish, or other languages as "outdated".

## 2. How Differing Opinions Are Preserved (Never Overwrite!)

Whenever 2 or 3 translators disagree on a phrase:
1. **Submit a Suggestion** — Do not delete or overwrite existing candidates. Add your wording as a new suggestion.
2. **Explain Your Reasoning** — Leave a brief comment noting tone, character voice, pun, or glossary alignment.
3. **Vote (`+1`)** — Other contributors upvote their preferred candidate.
4. **Proofreader Approval** — Language leads approve the chosen line for mod builds; **all runner-up suggestions and comments stay archived** on that string for future review.

## 3. Hard Technical Rules

### A. CEGUI Markup Tags (Dialogue & Help Text)
Preserve every `<...>` tag **verbatim**, including attribute spacing and closing tags:
- `<colour red=255 green=187 blue=0 alpha=255>...</colour>`
- `<dc0>...</dc0>`
- `<br/>`

Missing or mismatched tags can corrupt text coloring or rendering in-game.

### B. Line Breaks in Database Entries (`database/*.json`)
Keep the exact number of line breaks (`\n`) shown in the source string unless a Proofreader confirms wrapping changes.

### C. Multi-Zone UI Sprites (`ui/ui_labels.json`)
A few UI sprites contain multiple labels separated by ` / `. Keep the exact same number of `/` separators and order:
- `UI_0763` (4 zones): `top-left / top-right / bottom-left / bottom-right`
- `UI_0769` (2 zones): `Music / SFX`
- `UI_0840` (6 zones): `Phy / Def / Spd / Lck / Wil / Lv` (top to bottom)

### D. Character & Cultivation Glossary
Check Crowdin's highlighted glossary terms (`glossary/pal4_glossary.csv`, 455 entries) before inventing new translations for character names, sects, realms, or skills.

### E. OpenPAL4 Placeholders (`openpal4/*.json`)
In `openpal4/launcher.json`, `openpal4/game_ui.json`, and `openpal4/tools.json`, preserve every positional placeholder (`{0}`, `{1}`, `{2}`, ...) and printf token (`%d`, `%s`) verbatim. You may reorder placeholders to match target-language grammar, but never remove or convert them to full-width braces.

## 4. Reviewing English 0.7.0 & AI Proofreading Notes

- All 1,784 AI proofreading findings (+ 95 alternate candidates) are imported via `tools/import_ai_review.py` as **candidate suggestions + comments**, leaving the original 0.7.0 line intact so reviewers can compare side by side.
- English voice acting is planned for a **full re-recording**, so translators are free to prioritize natural, faithful English over matching old voice-line lengths.
- See [`ui_en_ocr_review.md`](ui_en_ocr_review.md) for the complete audit of the 131 logical UI controls (266 atlas tiles), including known quirks like `UI_0832` (`Learn (5)` vs Chinese `学习(6)`).
