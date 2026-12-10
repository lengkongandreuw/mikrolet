$ErrorActionPreference = 'Stop'
$serverScript = Join-Path $PSScriptRoot 'Serve-Web.cjs'
$indexPath = Join-Path $PSScriptRoot '..\..\MIKROLET-Web-Phase0\index.html'
if (-not (Test-Path -LiteralPath $indexPath)) { throw 'Web build not found. Run Build-Web.ps1 first.' }
Write-Output 'Open http://127.0.0.1:8080 in Chrome or Edge. Press Ctrl+C here to stop the preview server.'
& node $serverScript
