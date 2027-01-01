@echo off
REM Build wordwrap.dll (x86, static CRT /MT).
setlocal

set "VSWHERE=%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe"
if not defined VCINSTALLDIR if exist "%VSWHERE%" (
    for /f "usebackq tokens=*" %%i in (`"%VSWHERE%" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath`) do set "VSDIR=%%i"
)
if not defined VCINSTALLDIR if defined VSDIR call "%VSDIR%\VC\Auxiliary\Build\vcvars32.bat" >nul 2>&1

if not defined VCINSTALLDIR (
    echo Run this from a Visual Studio x86 Developer Command Prompt, or install the C++ build tools.
    exit /b 1
)

cd /d "%~dp0"
if not exist "build\bin" mkdir "build\bin"
cl /nologo /LD /MT /EHsc /O2 /utf-8 /std:c++17 /I"include" /I"src" src\wordwrap.cpp /Fo:"build\\" /Fe:"build\bin\wordwrap.dll" /link /DEF:"src\wordwrap.def"
