param(
    [string[]]$InputPath = @(),
    [string]$TranslationCol = '',
    [ValidateSet('fallback', 'strict', 'ascii')]
    [string]$NonGbk = 'fallback',
    [switch]$NoSync
)
$ErrorActionPreference = 'Stop'

$GameRoot = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$Converter = Join-Path $PSScriptRoot 'crowdin_to_pal4.py'
$DefaultInput = Join-Path $GameRoot 'crowdin_input'
$OutGamedata = Join-Path $GameRoot 'my_italian_files\gamedata'

# Locate Python 3
$PyExe = $null
$PyArgs = @()
if (Get-Command 'py' -ErrorAction SilentlyContinue) {
    $PyExe = 'py'
    $PyArgs = @('-3')
} elseif (Get-Command 'python' -ErrorAction SilentlyContinue) {
    $PyExe = 'python'
} else {
    Write-Host "[ERROR] Python 3 is not installed or not on PATH." -ForegroundColor Red
    Write-Host "Install Python 3 with: winget install Python.Python.3.12"
    Write-Host "Or download from: https://www.python.org/downloads/"
    exit 1
}

if ($InputPath.Count -eq 0) {
    if (!(Test-Path -LiteralPath $DefaultInput)) {
        New-Item -ItemType Directory -Path $DefaultInput -Force | Out-Null
    }
    $found = @(Get-ChildItem -LiteralPath $DefaultInput -Recurse -File | Where-Object {
        $_.Extension.ToLower() -in @('.csv', '.json', '.zip')
    })
    if ($found.Count -eq 0) {
        Write-Host "[INFO] No .csv / .json / .zip files found in: $DefaultInput"
        Write-Host "Drop your Crowdin exported CSV(s), Chrome JSON folder, or ZIP into crowdin_input\ and re-run."
        exit 1
    }
    $InputPath = @($DefaultInput)
}

Write-Host "=== PAL4 Crowdin -> CSB/DB Converter ==="
Write-Host "Game root : $GameRoot"
Write-Host "Inputs    : $($InputPath -join ', ')"
Write-Host "Output    : $OutGamedata"
Write-Host ""

$cmdArgs = @()
$cmdArgs += $PyArgs
$cmdArgs += @(
    $Converter,
    '--game-root', $GameRoot,
    '--out-gamedata', $OutGamedata,
    '--non-gbk', $NonGbk,
    '--input'
)
$cmdArgs += $InputPath
if ($TranslationCol) {
    $cmdArgs += @('--translation-col', $TranslationCol)
}

& $PyExe @cmdArgs
if ($LASTEXITCODE -ne 0) {
    throw "crowdin_to_pal4.py failed with exit code $LASTEXITCODE"
}

if (-not $NoSync) {
    Write-Host ""
    Write-Host "=== Syncing loose overlay for PAL4.exe ==="
    & (Join-Path $PSScriptRoot 'sync_test_files.ps1')
}
