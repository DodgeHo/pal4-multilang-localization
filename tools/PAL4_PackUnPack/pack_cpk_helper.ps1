param(
    [ValidateSet('database', 'script', 'ui')]
    [string]$Target = '',
    [string]$OriginalCpk = '',
    [string]$InputDir = '',
    [string]$OutputDir = ''
)
$ErrorActionPreference = 'Stop'

$ToolDir = $PSScriptRoot
$ExePath = Join-Path $ToolDir 'PAL4_PackUnPack.exe'
if (!(Test-Path -LiteralPath $ExePath)) {
    throw "PAL4_PackUnPack.exe not found at $ExePath"
}

if (-not $Target) {
    Write-Host "=== PAL4 CPK Repack Helper ==="
    Write-Host "Always copy the ORIGINAL .cpk from your own Steam game's gamedata\ folder!"
    Write-Host "Targets: database | script | ui"
    $Target = Read-Host "Enter target (database / script / ui)"
    if ($Target -notin @('database', 'script', 'ui')) {
        throw "Invalid target: $Target"
    }
}
if (-not $OriginalCpk) {
    $OriginalCpk = (Read-Host "Full path to original Steam $Target.cpk").Trim('"')
}
if (-not $InputDir) {
    $InputDir = (Read-Host "Folder containing modified files for $Target.cpk").Trim('"')
}
if (-not $OutputDir) {
    $OutputDir = Join-Path $ToolDir ("out_" + $Target + "_" + (Get-Date -Format 'yyyyMMdd_HHmmss'))
}

$OriginalCpk = (Resolve-Path -LiteralPath $OriginalCpk).Path
$InputDir = (Resolve-Path -LiteralPath $InputDir).Path

# Clean staging folder next to a copy of PAL4_PackUnPack.exe to avoid stale incremental output CPK
$WorkDir = Join-Path $ToolDir ('_stage_' + $Target + '_' + [guid]::NewGuid().ToString('N').Substring(0, 8))
$OrigDir = Join-Path $WorkDir 'OriginalCPK'
$TbcDir = Join-Path $WorkDir 'ToBeCompressed'
New-Item -ItemType Directory -Path $OrigDir, $TbcDir, $OutputDir -Force | Out-Null

try {
    Copy-Item -LiteralPath $ExePath -Destination (Join-Path $WorkDir 'PAL4_PackUnPack.exe') -Force
    Copy-Item -LiteralPath $OriginalCpk -Destination (Join-Path $OrigDir "$Target.cpk") -Force
    Copy-Item -Path (Join-Path $InputDir '*') -Destination $TbcDir -Recurse -Force

    Write-Host "[INFO] Staging dir: $WorkDir"
    Write-Host "[INFO] Running PAL4_PackUnPack.exe (when prompted, select Pack option)..."
    Push-Location $WorkDir
    try {
        & (Join-Path $WorkDir 'PAL4_PackUnPack.exe')
    } finally {
        Pop-Location
    }

    $Produced = Join-Path $WorkDir "$Target.cpk"
    if (Test-Path -LiteralPath $Produced) {
        $FinalCpk = Join-Path $OutputDir "$Target.cpk"
        Copy-Item -LiteralPath $Produced -Destination $FinalCpk -Force
        $size = (Get-Item -LiteralPath $FinalCpk).Length
        Write-Host "[OK] Produced $FinalCpk ($size bytes)"
    } else {
        Write-Host "[WARN] Expected output not found: $Produced (check packing.log in $WorkDir)" -ForegroundColor Yellow
    }
} finally {
    if (Test-Path -LiteralPath (Join-Path $WorkDir "$Target.cpk")) {
        Remove-Item -LiteralPath $WorkDir -Recurse -Force
    }
}
