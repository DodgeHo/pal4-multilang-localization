@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0mods\scripts\sync_test_files.ps1" %*
echo.
pause
