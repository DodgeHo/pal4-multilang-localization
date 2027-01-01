Drop your modified Italian files inside gamedata\ using the exact game relative paths:

  gamedata\database\Pal4db.db
  gamedata\database\shopdb.db
  gamedata\database\combatDb.db
  gamedata\EditData\script\M01.csb  (... M20.csb, Q01.csb ... Q14.csb, music.csb, script.csb, worldmap.csb)
  gamedata\ui\imagesets\*.png       (16:9 HD atlases from multi-language pack 2.0.7!)
  gamedata\ui\CombatOver.PNG
  gamedata\ui\fonts\fontPuzzle0.png
  gamedata\ui\minimapIcon\*.PNG
  gamedata\ui\layouts\jigsawWindow.xml

Then run Sync_Test_Files.bat in the game root directory, and launch PAL4.exe.

NOTE:
- Do NOT put .font XML files here to change font sizes (they are bypassed by the loose overlay).
  Instead, adjust font sizes with the built-in daoanlan.font_size MOD (press F12 in-game,
  or edit mods\packages\daoanlan.font_size\settings.json).
- README.txt and .gitkeep files are ignored by Sync_Test_Files.bat.
