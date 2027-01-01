@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0pack_cpk_helper.ps1" %*
echo.
pause
