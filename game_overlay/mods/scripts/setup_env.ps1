$ErrorActionPreference = 'Stop'

$GameRoot = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
Write-Host "=== PAL4 Italian Test Environment Setup ==="
Write-Host "Game root: $GameRoot"
Write-Host ""

$Required = @(
    'PAL4.exe',
    'd3d9.dll',
    'mods\modhost.dll',
    'gamedata\ui.cpk',
    'gamedata\database.cpk',
    'gamedata\script.cpk'
)
$Missing = @()
foreach ($rel in $Required) {
    $full = Join-Path $GameRoot $rel
    if (Test-Path -LiteralPath $full) {
        Write-Host "[OK]      $rel"
    } else {
        Write-Host "[MISSING] $rel" -ForegroundColor Yellow
        $Missing += $rel
    }
}

Write-Host ""

# Configure aither.dialogue_font settings.json with absolute SourceSerif4 paths
$FontDir = Join-Path $GameRoot 'mods\fonts'
$RegularFont = Join-Path $FontDir 'SourceSerif4_400Regular.ttf'
$BoldFont = Join-Path $FontDir 'SourceSerif4_600SemiBold.ttf'
$FontModDir = Join-Path $GameRoot 'mods\packages\aither.dialogue_font'
$FontSettingsPath = Join-Path $FontModDir 'settings.json'

if ((Test-Path -LiteralPath $RegularFont) -and (Test-Path -LiteralPath $BoldFont)) {
    New-Item -ItemType Directory -Path $FontModDir -Force | Out-Null
    $dScale = 1.8
    $uScale = 1.0
    $bScale = 1.0
    if (Test-Path -LiteralPath $FontSettingsPath) {
        try {
            $old = Get-Content -LiteralPath $FontSettingsPath -Raw -Encoding UTF8 | ConvertFrom-Json
            if ($null -ne $old.dialogue_hd_scale) { $dScale = [double]$old.dialogue_hd_scale }
            if ($null -ne $old.ui_hd_scale) { $uScale = [double]$old.ui_hd_scale }
            if ($null -ne $old.bold_hd_scale) { $bScale = [double]$old.bold_hd_scale }
        } catch {
            Write-Host "[WARN]    Could not parse existing aither.dialogue_font/settings.json; resetting scales." -ForegroundColor Yellow
        }
    }
    $settingsObj = [ordered]@{
        font_file         = $RegularFont
        dialogue_hd_scale = $dScale
        ui_font_file      = $RegularFont
        ui_hd_scale       = $uScale
        bold_font_file    = $BoldFont
        bold_hd_scale     = $bScale
    }
    $jsonText = ($settingsObj | ConvertTo-Json -Depth 4) + "`n"
    [System.IO.File]::WriteAllText($FontSettingsPath, $jsonText, [System.Text.UTF8Encoding]::new($false))
    Write-Host "[OK]      Updated aither.dialogue_font\settings.json"
    Write-Host "          dialog/ui font : $RegularFont"
    Write-Host "          bold UI font   : $BoldFont"
    Write-Host "          HD scales      : dialog=${dScale}x, ui=${uScale}x, bold=${bScale}x"
} else {
    Write-Host "[WARN]    SourceSerif4 fonts missing in $FontDir" -ForegroundColor Yellow
}

Write-Host ""

# Check config.cfg and ensure 16:9 aspect ratio
function Find-CfgOffset([byte[]]$blob, [string]$key) {
    $kb = [System.Text.Encoding]::ASCII.GetBytes($key)
    for ($i = 0; $i -le $blob.Length - $kb.Length - 4; $i++) {
        $match = $true
        for ($j = 0; $j -lt $kb.Length; $j++) {
            if ($blob[$i + $j] -ne $kb[$j]) { $match = $false; break }
        }
        if ($match) { return ($i + $kb.Length) }
    }
    return -1
}

$CfgPath = Join-Path $GameRoot 'config.cfg'
if (Test-Path -LiteralPath $CfgPath) {
    $blob = [System.IO.File]::ReadAllBytes($CfgPath)
    $wOff = Find-CfgOffset $blob 'width'
    $hOff = Find-CfgOffset $blob 'height'
    $fOff = Find-CfgOffset $blob 'fullscreen'
    $sOff = Find-CfgOffset $blob 'sync'
    $wsOff = Find-CfgOffset $blob 'widescreen'
    if ($wOff -ge 0 -and $hOff -ge 0) {
        $w = [System.BitConverter]::ToUInt32($blob, $wOff)
        $h = [System.BitConverter]::ToUInt32($blob, $hOff)
        $ratio = if ($h -gt 0) { $w / [double]$h } else { 0.0 }
        $is16x9 = [Math]::Abs($ratio - (16.0 / 9.0)) -le 0.02
        if ($is16x9) {
            Write-Host "[OK]      config.cfg is already 16:9 (${w}x${h})"
        } else {
            $stamp = Get-Date -Format 'yyyyMMdd_HHmmss'
            $bakPath = "$CfgPath.bak.$stamp"
            Copy-Item -LiteralPath $CfgPath -Destination $bakPath -Force
            [System.BitConverter]::GetBytes([uint32]1280).CopyTo($blob, $wOff)
            [System.BitConverter]::GetBytes([uint32]720).CopyTo($blob, $hOff)
            if ($fOff -ge 0) { [System.BitConverter]::GetBytes([uint32]0).CopyTo($blob, $fOff) }
            if ($sOff -ge 0) { [System.BitConverter]::GetBytes([uint32]1).CopyTo($blob, $sOff) }
            if ($wsOff -ge 0) { [System.BitConverter]::GetBytes([uint32]0).CopyTo($blob, $wsOff) }
            [System.IO.File]::WriteAllBytes($CfgPath, $blob)
            Write-Host "[FIXED]   config.cfg was ${w}x${h} (not 16:9). Backed up to config.cfg.bak.$stamp and set to 1280x720 windowed."
        }
    } else {
        Write-Host "[WARN]    Unrecognized config.cfg format; please check manually." -ForegroundColor Yellow
    }
} else {
    Write-Host "[MISSING] config.cfg not found in $GameRoot" -ForegroundColor Yellow
}

Write-Host ""

# Check x86 msvcp140.dll >= 14.40 (required by third-party native MODs aither.*)
$VcPath = if ([Environment]::Is64BitOperatingSystem) {
    Join-Path $env:WINDIR 'SysWOW64\msvcp140.dll'
} else {
    Join-Path $env:WINDIR 'System32\msvcp140.dll'
}
if (Test-Path -LiteralPath $VcPath) {
    $vi = (Get-Item -LiteralPath $VcPath).VersionInfo
    $verStr = $vi.FileVersion
    $okVer = ($vi.FileMajorPart -gt 14) -or ($vi.FileMajorPart -eq 14 -and $vi.FileMinorPart -ge 40)
    if ($okVer) {
        Write-Host "[OK]      x86 VC++ runtime msvcp140.dll = $verStr"
    } else {
        Write-Host "[WARN]    x86 msvcp140.dll = $verStr (need >= 14.40 for aither.* native MODs!)" -ForegroundColor Yellow
        Write-Host "          Install Microsoft Visual C++ 2015-2022 Redistributable (x86):"
        Write-Host "          https://aka.ms/vs/17/release/vc_redist.x86.exe"
    }
} else {
    Write-Host "[WARN]    x86 msvcp140.dll NOT FOUND ($VcPath)" -ForegroundColor Yellow
    Write-Host "          Install Microsoft Visual C++ 2015-2022 Redistributable (x86):"
    Write-Host "          https://aka.ms/vs/17/release/vc_redist.x86.exe"
}

Write-Host ""
Write-Host "=== Next Steps ==="
if ($Missing.Count -gt 0) {
    Write-Host "Copy this game_overlay folder into your Steam 'Chinese Paladin 4' game directory first!" -ForegroundColor Yellow
}
Write-Host "1. Put translated .db / .csb / .png / .xml files in: my_italian_files\gamedata\..."
Write-Host "2. Run Sync_Test_Files.bat"
Write-Host "3. Launch PAL4.exe (NOT Steam's launch.exe!)"
Write-Host "4. Press F12 in-game to tweak font sizes (daoanlan.font_size), HD scales, and dialogue speed."
