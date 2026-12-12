param([string]$ProjectRoot=(Split-Path $PSScriptRoot -Parent))
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
if (-not ('Phase4UiRaster' -as [type])) { Add-Type -Path (Join-Path $PSScriptRoot 'Phase4-Ui-Raster.cs') -ReferencedAssemblies 'System.Drawing.dll' }
$spec=Get-Content -LiteralPath (Join-Path $ProjectRoot 'SourceAssets/UI/Phase4/package2-spec.json') -Raw | ConvertFrom-Json
$entries=@()
foreach($asset in $spec.assets) {
    $source=Join-Path $ProjectRoot $asset.rawFile
    $dest=Join-Path $ProjectRoot $asset.assetPath
    $prep=[Phase4UiRaster]::Prepare($source,$dest,$asset.width,$asset.height,$asset.id.StartsWith('icon_')) | ConvertFrom-Json
    $check=[Phase4UiRaster]::Validate($dest,$asset.id -in @('ui_minimap_frame','ui_bigmap_frame')) | ConvertFrom-Json
    if (-not $check.passed) { throw "PNG validation failed: $($asset.id)" }
    if ($asset.id -in @('ui_panel','ui_card','ui_button_normal','ui_button_selected','ui_button_disabled','ui_keycap','ui_gauge_frame','ui_gauge_fill') -and $check.centerAlpha -lt 250) { throw "Component interior must be opaque: $($asset.id)" }
    $entries += [ordered]@{id=$asset.id;path=$asset.assetPath;source=$asset.rawFile;width=$asset.width;height=$asset.height;
        border=[ordered]@{left=$asset.border[0];right=$asset.border[1];top=$asset.border[2];bottom=$asset.border[3]};
        imageType=$(if(($asset.border | Measure-Object -Sum).Sum -gt 0){'Sliced'}else{'Simple'});
        pixelsPerUnit=100;filterMode='Bilinear';mipmaps=$false;compression='Uncompressed';preparation=$prep;validation=$check;
        sha256=(Get-FileHash -LiteralPath $dest -Algorithm SHA256).Hash}
}
$manifest=[ordered]@{package=2;approvedStyle='B';generator='Built-in GPT Images';artwork='Entirely generated raster artwork; no code-drawn UI components';
    preparation='Crop transparent padding, remove attached white/neon segmentation fringe and tiny detached speckles, resample to required sizes. Original GPT Images PNGs retained.';
    borderOrder='Named pixel values; Unity spriteBorder is left,bottom,right,top';assets=$entries}
$manifest | ConvertTo-Json -Depth 20 | Set-Content -LiteralPath (Join-Path $ProjectRoot 'SourceAssets/UI/Phase4/ui-manifest.json')
$icons=@($entries | Where-Object {$_.id.StartsWith('icon_')} | ForEach-Object {Join-Path $ProjectRoot $_.path})
$panels=@($entries | Where-Object {-not $_.id.StartsWith('icon_')} | ForEach-Object {Join-Path $ProjectRoot $_.path})
[Phase4UiRaster]::Proof($icons,(Join-Path $ProjectRoot 'Documentation/Phase4-Assets/icons-24px-comparison.png'),$true)
[Phase4UiRaster]::Proof($panels,(Join-Path $ProjectRoot 'Documentation/Phase4-Assets/ui-components-review.png'),$false)
$sliced=@($entries | Where-Object {$_.imageType -eq 'Sliced'})
$slicePaths=[string[]]@($sliced | ForEach-Object {Join-Path $ProjectRoot $_.path})
$borders=New-Object 'System.Collections.Generic.List[int[]]'
foreach($entry in $sliced) {$borders.Add([int[]]@($entry.border.left,$entry.border.right,$entry.border.top,$entry.border.bottom))}
[Phase4UiRaster]::NineSliceProof($slicePaths,$borders.ToArray(),(Join-Path $ProjectRoot 'Documentation/Phase4-Assets/ui-9slice-review.png'))
Write-Output "PHASE4_UI_PREPARED $($entries.Count) PNGs"
