param(
    [int]$Width = 0,
    [int]$Height = 0,
    [int]$Fullscreen = -1
)
$ErrorActionPreference = 'Stop'

$GameRoot = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$CfgPath = Join-Path $GameRoot 'config.cfg'
if (!(Test-Path -LiteralPath $CfgPath)) {
    throw "config.cfg not found: $CfgPath"
}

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

$blob = [System.IO.File]::ReadAllBytes($CfgPath)
$wOff = Find-CfgOffset $blob 'width'
$hOff = Find-CfgOffset $blob 'height'
$fOff = Find-CfgOffset $blob 'fullscreen'
$sOff = Find-CfgOffset $blob 'sync'
$wsOff = Find-CfgOffset $blob 'widescreen'
if ($wOff -lt 0 -or $hOff -lt 0 -or $fOff -lt 0) {
    throw "Unrecognized config.cfg format: $CfgPath"
}

$curW = [System.BitConverter]::ToUInt32($blob, $wOff)
$curH = [System.BitConverter]::ToUInt32($blob, $hOff)
$curF = [System.BitConverter]::ToUInt32($blob, $fOff)

if ($Width -le 0 -or $Height -le 0) {
    Write-Host "=== PAL4 16:9 Resolution Switcher ==="
    Write-Host "Current: ${curW}x${curH}, Fullscreen=$curF"
    Write-Host ""
    Write-Host "  1) 1280 x 720  (16:9, best for quick testing)"
    Write-Host "  2) 1600 x 900  (16:9)"
    Write-Host "  3) 1920 x 1080 (16:9, recommended Full HD)"
    Write-Host "  4) 2560 x 1440 (16:9, 2K)"
    $choice = Read-Host "Choose preset [1-4]"
    switch ($choice) {
        '1' { $Width = 1280; $Height = 720 }
        '2' { $Width = 1600; $Height = 900 }
        '3' { $Width = 1920; $Height = 1080 }
        '4' { $Width = 2560; $Height = 1440 }
        default { throw "Invalid choice: $choice" }
    }
}

$ratio = $Width / [double]$Height
if ([Math]::Abs($ratio - (16.0 / 9.0)) -gt 0.02) {
    throw "Resolution ${Width}x${Height} is not 16:9! The 16:9 HD UI mod requires a 16:9 resolution."
}

if ($Fullscreen -lt 0) {
    $fsAns = Read-Host "Fullscreen? [y/N] (default N = windowed)"
    $Fullscreen = if ($fsAns -match '^[Yy]') { 1 } else { 0 }
}

$stamp = Get-Date -Format 'yyyyMMdd_HHmmss'
$bakPath = "$CfgPath.bak.$stamp"
Copy-Item -LiteralPath $CfgPath -Destination $bakPath -Force

[System.BitConverter]::GetBytes([uint32]$Width).CopyTo($blob, $wOff)
[System.BitConverter]::GetBytes([uint32]$Height).CopyTo($blob, $hOff)
[System.BitConverter]::GetBytes([uint32]$Fullscreen).CopyTo($blob, $fOff)
if ($sOff -ge 0) { [System.BitConverter]::GetBytes([uint32]1).CopyTo($blob, $sOff) }
if ($wsOff -ge 0) { [System.BitConverter]::GetBytes([uint32]0).CopyTo($blob, $wsOff) }
[System.IO.File]::WriteAllBytes($CfgPath, $blob)

# Verify readback
$verify = [System.IO.File]::ReadAllBytes($CfgPath)
$vw = [System.BitConverter]::ToUInt32($verify, $wOff)
$vh = [System.BitConverter]::ToUInt32($verify, $hOff)
$vf = [System.BitConverter]::ToUInt32($verify, $fOff)
Write-Host "[OK] Saved config.cfg: ${vw}x${vh}, Fullscreen=$vf (backup: config.cfg.bak.$stamp)"
