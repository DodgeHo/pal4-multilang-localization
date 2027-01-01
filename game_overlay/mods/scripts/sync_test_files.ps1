param(
    [string]$ImportBackfillDir = ''
)
$ErrorActionPreference = 'Stop'

$GameRoot = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$SrcRoot = Join-Path $GameRoot 'my_italian_files\gamedata'
$PkgsDir = Join-Path $GameRoot 'mods\packages'
$StatePath = Join-Path $PkgsDir 'state.json'
$ModId = 'local.italian_test'
$ModVer = '1.0.0'
$ModDir = Join-Path $PkgsDir $ModId
$VerDir = Join-Path $ModDir "versions\$ModVer"
$DstGamedata = Join-Path $VerDir 'gamedata'

if ($ImportBackfillDir) {
    $resolved = (Resolve-Path -LiteralPath $ImportBackfillDir).Path
    $srcImgs = Join-Path $resolved 'ui\imagesets'
    if (!(Test-Path -LiteralPath $srcImgs)) {
        throw "Could not find ui\imagesets inside ImportBackfillDir: $resolved"
    }
    $dstImgs = Join-Path $SrcRoot 'ui\imagesets'
    New-Item -ItemType Directory -Path $dstImgs -Force | Out-Null
    $pngs = @(Get-ChildItem -LiteralPath $srcImgs -File -Filter '*.png')
    foreach ($png in $pngs) {
        Copy-Item -LiteralPath $png.FullName -Destination (Join-Path $dstImgs $png.Name) -Force
    }
    Write-Host "[OK] Imported $($pngs.Count) atlas PNG(s) from $srcImgs"
}

if (!(Test-Path -LiteralPath $SrcRoot)) {
    New-Item -ItemType Directory -Path $SrcRoot -Force | Out-Null
}

# Gather files, ignoring README.txt, .gitkeep, and dotfiles
$allFiles = @(Get-ChildItem -LiteralPath $SrcRoot -Recurse -File | Where-Object {
    $_.Name -ne 'README.txt' -and $_.Name -ne '.gitkeep' -and -not $_.Name.StartsWith('.')
})

$state = Get-Content -LiteralPath $StatePath -Raw -Encoding UTF8 | ConvertFrom-Json
$orderList = New-Object System.Collections.Generic.List[string]
foreach ($item in $state.order) {
    if ($item -ne $ModId) { $orderList.Add([string]$item) }
}
$entriesMap = [ordered]@{}
foreach ($prop in $state.entries.PSObject.Properties) {
    if ($prop.Name -ne $ModId) {
        $entriesMap[$prop.Name] = $prop.Value
    }
}

if ($allFiles.Count -eq 0) {
    if (Test-Path -LiteralPath $VerDir) {
        Remove-Item -LiteralPath $VerDir -Recurse -Force
    }
    $newState = [ordered]@{
        schema  = 1
        order   = $orderList.ToArray()
        entries = $entriesMap
    }
    $jsonOut = ($newState | ConvertTo-Json -Depth 10) + "`n"
    [System.IO.File]::WriteAllText($StatePath, $jsonOut, [System.Text.UTF8Encoding]::new($false))
    Write-Host "[INFO] No test files found in my_italian_files\gamedata\. Removed $ModId from state.json."
    exit 0
}

# Rebuild version directory cleanly so zero undeclared files exist
if (Test-Path -LiteralPath $VerDir) {
    Remove-Item -LiteralPath $VerDir -Recurse -Force
}
New-Item -ItemType Directory -Path $DstGamedata -Force | Out-Null

$manifestFiles = New-Object System.Collections.Generic.List[object]
$hasFontWarning = $false

foreach ($f in ($allFiles | Sort-Object FullName)) {
    $relFromGamedata = $f.FullName.Substring($SrcRoot.Length + 1).Replace('\', '/')
    if ($f.Extension.ToLower() -eq '.font') {
        $hasFontWarning = $true
    }
    $dstPath = Join-Path $DstGamedata ($relFromGamedata.Replace('/', '\'))
    $dstParent = Split-Path $dstPath -Parent
    New-Item -ItemType Directory -Path $dstParent -Force | Out-Null
    Copy-Item -LiteralPath $f.FullName -Destination $dstPath -Force
    $hash = (Get-FileHash -LiteralPath $dstPath -Algorithm SHA256).Hash.ToLower()
    $manifestFiles.Add([ordered]@{
        path   = "gamedata/$relFromGamedata"
        size   = [int64]$f.Length
        sha256 = $hash
    })
}

# Write unsigned content mod.json (NO public_key, NO mod.sig)
$manifest = [ordered]@{
    schema          = 1
    id              = $ModId
    name            = 'Italian Translation Local Test'
    version         = $ModVer
    author          = 'local'
    description     = 'Auto-generated loose overlay package from my_italian_files\gamedata\.'
    kind            = 'content'
    default_enabled = $true
    supports        = @('*')
    conflicts       = @()
    files           = $manifestFiles.ToArray()
}
$manifestJson = ($manifest | ConvertTo-Json -Depth 10) + "`n"
[System.IO.File]::WriteAllText((Join-Path $VerDir 'mod.json'), $manifestJson, [System.Text.UTF8Encoding]::new($false))

# Put local.italian_test at index 0 (highest priority) in state.json
$newOrder = New-Object System.Collections.Generic.List[string]
$newOrder.Add($ModId)
foreach ($id in $orderList) { $newOrder.Add($id) }

$newEntries = [ordered]@{}
$newEntries[$ModId] = [ordered]@{
    enabled  = $true
    key      = ''
    previous = ''
    source   = ''
    version  = $ModVer
}
foreach ($k in $entriesMap.Keys) {
    $newEntries[$k] = $entriesMap[$k]
}

$finalState = [ordered]@{
    schema  = 1
    order   = $newOrder.ToArray()
    entries = $newEntries
}
$finalStateJson = ($finalState | ConvertTo-Json -Depth 10) + "`n"
[System.IO.File]::WriteAllText($StatePath, $finalStateJson, [System.Text.UTF8Encoding]::new($false))

Write-Host "[OK] Synced $($manifestFiles.Count) file(s) into $ModId v$ModVer (priority #1)."
if ($hasFontWarning) {
    Write-Host "[WARN] .font files cannot be loose-overridden by modhost.dll!" -ForegroundColor Yellow
    Write-Host "       Use daoanlan.font_size (F12 menu or mods\packages\daoanlan.font_size\settings.json) instead." -ForegroundColor Yellow
}
Write-Host "Now launch PAL4.exe to test your changes."
