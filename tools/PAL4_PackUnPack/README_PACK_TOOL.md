# PAL4_PackUnPack Usage Guide

This folder ships `PAL4_PackUnPack.exe` and its source code (`src/`) for unpacking and repacking *Sword and Fairy 4 (PAL4)* CPK archives.

## Exact Steam CPK Names

Note the exact filenames inside Steam's `gamedata\` folder:
- `database.cpk` (3 `.db` files: `Pal4db.db`, `shopdb.db`, `combatDb.db`)
- `script.cpk` (37 `.csb` script files + 37 `.info` metadata files)
- `ui.cpk` (UI atlases, layouts, fonts, minimap icons)

> **Important:** Always copy the **original** `.cpk` from your own Steam `gamedata\` directory as the base package. Never reuse an already-modded `.cpk` as your base.

## Quick Repack (Recommended)

Run `Pack_CPK_Helper.bat` (or call `pack_cpk_helper.ps1` directly):

```powershell
.\pack_cpk_helper.ps1 -Target database -OriginalCpk "C:\...\gamedata\database.cpk" -InputDir "C:\...\my_db_files"
```

What the helper does:
1. Creates a clean temporary folder containing `OriginalCPK\<target>.cpk`, `ToBeCompressed\<your files>`, and a copy of `PAL4_PackUnPack.exe`.
2. Launches `PAL4_PackUnPack.exe` — choose the **Pack** option when prompted.
3. Saves the resulting `<target>.cpk` into a new `out_<target>_<timestamp>\` directory and cleans up the staging folder.

## Why Clean Staging Matters

If `PAL4_PackUnPack.exe` finds an existing `<target>.cpk` in its own root folder, it loads and patches **that** file incrementally instead of starting from `OriginalCPK\`. Always start from a clean directory (which `Pack_CPK_Helper.bat` handles automatically).

## Important Warning About 16:9 HD UI

When testing with **16:9 HD Widescreen UI** (`aither.widescreen_hd_redrawn`), the game redirects `gamedata\ui.cpk` to the signed archive `aither_widescreen.cpk`. Therefore:
- For **daily testing**, put translated `.db`, `.csb`, 16:9 `.png`, and `.xml` files into `my_italian_files\gamedata\...` and run `Sync_Test_Files.bat` instead of repacking `ui.cpk`.
- Repack `database.cpk` / `script.cpk` / `ui.cpk` only when preparing distributable CPK packages (and remember `.font` size tweaks in 16:9 mode are handled by the `daoanlan.font_size` MOD rather than repacking `ui.cpk`).
