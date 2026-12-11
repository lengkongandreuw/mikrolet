$ErrorActionPreference = 'Stop'
$sourceRoot = (Resolve-Path 'C:\Users\lenovo\Documents\mikrolet\World').Path
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$destinationRoot = Join-Path $projectRoot 'SourceAssets\World\UserDrop-2026-12-10'
New-Item -ItemType Directory -Force -Path $destinationRoot | Out-Null
foreach ($dir in (Get-ChildItem -LiteralPath $sourceRoot -Recurse -Directory)) {
    New-Item -ItemType Directory -Force -Path (Join-Path $destinationRoot $dir.FullName.Substring($sourceRoot.Length + 1)) | Out-Null
}
$records = @()
foreach ($file in (Get-ChildItem -LiteralPath $sourceRoot -Recurse -File | Sort-Object FullName)) {
    $relative = $file.FullName.Substring($sourceRoot.Length + 1)
    $destination = Join-Path $destinationRoot $relative
    $hash = (Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash
    if (Test-Path -LiteralPath $destination) {
        if ((Get-FileHash -LiteralPath $destination -Algorithm SHA256).Hash -ne $hash) { throw "Existing destination differs: $relative" }
    } else { Copy-Item -LiteralPath $file.FullName -Destination $destination }
    if ((Get-FileHash -LiteralPath $destination -Algorithm SHA256).Hash -ne $hash) { throw "Checksum mismatch: $relative" }
    $records += [ordered]@{ path=$relative.Replace('\','/'); bytes=$file.Length; sha256=$hash; verified=$true; type=$file.Extension.ToLowerInvariant() }
}
$manifest = [ordered]@{ source=$sourceRoot; destination='SourceAssets/World/UserDrop-2026-12-10'; receivedDate='2026-12-10';
    status='archived-and-byte-verified; reference sheets and character model awaiting phase validation';
    fileCount=$records.Count; totalBytes=($records | ForEach-Object { [long]$_['bytes'] } | Measure-Object -Sum).Sum; files=$records }
$manifest | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $projectRoot 'Documentation\world-source-manifest.json')
[ordered]@{ fileCount=$manifest.fileCount; totalBytes=$manifest.totalBytes; status=$manifest.status } | ConvertTo-Json

