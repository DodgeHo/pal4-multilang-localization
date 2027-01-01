Drop your Crowdin exported translation files here:

  - CSV export(s) from Crowdin (or from tools/export_for_mod.py), e.g. 03_dialogue_it.csv, 04_database_it.csv
  - Chrome JSON file(s) or folder(s), e.g. M01.json, 01_items_recipes.json
  - Or a whole Crowdin download .zip archive!

Then double-click Import_Crowdin_And_Sync.bat in the game root directory.
(You can also drag-and-drop a CSV/JSON/ZIP directly onto Import_Crowdin_And_Sync.bat.)

What it does automatically:
1. Reads original Steam gamedata\script.cpk and gamedata\database.cpk (read-only, never modifies them).
2. Builds modified .csb and .db files into my_italian_files\gamedata\ with NO manual line wrapping
   (runtime word wrapping is handled by the daoanlan.wordwrap MOD).
3. Preserves lowercase Italian accents natively in GBK (a, e, i, o, u with grave/acute) and safely
   converts unsupported uppercase accents (e.g. A' E' E' I' O' U').
4. Syncs everything into local.italian_test so you can launch PAL4.exe immediately.

Requirement: Python 3.9+ (free, zero extra pip packages needed).
