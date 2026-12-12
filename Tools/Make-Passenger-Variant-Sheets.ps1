# Compose actual Blender renders; no generated concept art or new texture drawing.
$ErrorActionPreference = 'Stop'
$baseRoot = Split-Path $PSScriptRoot -Parent
$library = Get-Content (Join-Path $PSScriptRoot 'Make-Passenger-ContactSheets.ps1') -Raw
$library = $library.Replace('$project = Split-Path $PSScriptRoot -Parent','$project = $baseRoot')
Invoke-Expression $library.Substring(0,$library.IndexOf('$files=@();'))
$variantDoc = Join-Path $project 'Documentation/Phase4-Assets/Characters/Variants'
$inventory = Get-Content (Join-Path $variantDoc 'inventory.json') -Raw | ConvertFrom-Json
foreach ($asset in $inventory) {
    $doc = Join-Path $variantDoc $asset.name
    $files=@(); $labels=@()
    foreach ($clip in @('idle','walk','sit')) {
        foreach ($view in @('front','side','back')) {
            $files += "feet-$clip-$view.png"
            $labels += "$($clip.ToUpper()) - $view"
        }
    }
    Make-Sheet 'feet-review.png' "$($asset.name) | 10 cm ground grid | Walk frame 16 / 61" $files $labels 3 500 375
    Make-Sheet 'character-turnaround.png' "$($asset.name) | $($asset.triangles) triangles | Shared 18-bone rig" @('character-front.png','character-side.png','character-back.png') @('FRONT','SIDE','BACK') 3 500 500
}
$doc = $variantDoc
$fronts = @($inventory | ForEach-Object { "$($_.name)/character-front.png" })
Make-Sheet 'variants-front.png' 'PASSENGERS | Shared skeleton, Avatar and Idle / Walk / Sit' $fronts @('STUDENT - backpack','OFFICE WORKER - briefcase','MARKET MOTHER - produce basket') 3 500 500
$font.Dispose();$small.Dispose();$ink.Dispose()
