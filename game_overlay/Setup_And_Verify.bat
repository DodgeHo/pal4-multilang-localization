@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0mods\scripts\setup_env.ps1"
echo.
pause
