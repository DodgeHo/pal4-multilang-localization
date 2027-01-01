@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0mods\scripts\import_crowdin.ps1" %*
echo.
pause
