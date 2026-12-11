$ErrorActionPreference = 'Stop'
$sourceRoot = (Resolve-Path 'C:\Users\lenovo\Documents\mikrolet\mikrolet').Path
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$destinationRoot = Join-Path $projectRoot 'SourceAssets\Vehicles\UserDrop-2026-12-10'
New-Item -ItemType Directory -Force -Path $destinationRoot | Out-Null
$records = @()
foreach ($sourceFile in (Get-ChildItem -LiteralPath $sourceRoot -Recurse -File | Sort-Object FullName)) {
    $relative = $sourceFile.FullName.Substring($sourceRoot.Length + 1)
    $destination = Join-Path $destinationRoot $relative
    New-Item -ItemType Directory -Force -Path (Split-Path $destination) | Out-Null
    $sourceHash = (Get-FileHash -LiteralPath $sourceFile.FullName -Algorithm SHA256).Hash
    if (Test-Path -LiteralPath $destination) {
        if ((Get-FileHash -LiteralPath $destination -Algorithm SHA256).Hash -ne $sourceHash) {
            throw "Existing destination differs; refusing to overwrite: $relative"
        }
    } else { Copy-Item -LiteralPath $sourceFile.FullName -Destination $destination }
    $copyHash = (Get-FileHash -LiteralPath $destination -Algorithm SHA256).Hash
    if ($copyHash -ne $sourceHash) { throw "Verification failed: $relative" }
    $records += [ordered]@{ path=$relative.Replace('\','/'); bytes=$sourceFile.Length; sha256=$copyHash; verified=$true }
}
Add-Type -AssemblyName System.IO.Compression.FileSystem
$archives = @()
foreach ($zipFile in (Get-ChildItem -LiteralPath $destinationRoot -Filter '*.zip')) {
    $archive = [System.IO.Compression.ZipFile]::OpenRead($zipFile.FullName)
    try {
        $entries = @()
        foreach ($entry in $archive.Entries) {
            if ($entry.FullName.EndsWith('/')) { continue }
            $stream = $entry.Open()
            $hasher = [System.Security.Cryptography.SHA256]::Create()
            try { $entryHash = ([System.BitConverter]::ToString($hasher.ComputeHash($stream))).Replace('-', '') }
            finally { $hasher.Dispose(); $stream.Dispose() }
            $matching = @($records | Where-Object { $_.path -eq $entry.FullName })
            $entries += [ordered]@{ path=$entry.FullName; bytes=$entry.Length; sha256=$entryHash; matchesLooseFile=($matching.Count -eq 1 -and $matching[0].sha256 -eq $entryHash) }
        }
        $archives += [ordered]@{ archive=$zipFile.Name; entries=$entries }
    } finally { $archive.Dispose() }
}
$manifest = [ordered]@{
    source=$sourceRoot; destination='SourceAssets/Vehicles/UserDrop-2026-12-10'; receivedDate='2026-12-10';
    status='archived-and-byte-verified; awaiting model validation'; fileCount=$records.Count;
    totalBytes=($records | ForEach-Object { [long]$_['bytes'] } | Measure-Object -Sum).Sum; files=$records; archives=$archives
}
$manifest | ConvertTo-Json -Depth 7 | Set-Content -LiteralPath (Join-Path $projectRoot 'Documentation\vehicle-source-manifest.json')
[ordered]@{ fileCount=$manifest.fileCount; totalBytes=$manifest.totalBytes; destination=$destinationRoot; allVerified=(@($records | Where-Object { -not $_.verified }).Count -eq 0); archiveEntriesMatchLooseFiles=(@($archives.entries | Where-Object { -not $_.matchesLooseFile }).Count -eq 0) } | ConvertTo-Json
