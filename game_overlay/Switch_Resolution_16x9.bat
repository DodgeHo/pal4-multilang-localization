@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0mods\scripts\switch_res.ps1" %*
echo.
pause
