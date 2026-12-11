$ErrorActionPreference = 'Stop'
$serverScript = Join-Path $PSScriptRoot 'Serve-Web.cjs'
$phaseOneIndex = Join-Path $PSScriptRoot '..\..\MIKROLET-Web-Phase1\index.html'
$phaseTwoIndex = Join-Path $PSScriptRoot '..\..\MIKROLET-Web-Phase2\index.html'
$phaseZeroIndex = Join-Path $PSScriptRoot '..\..\MIKROLET-Web-Phase0\index.html'
$mainIndex = Join-Path $PSScriptRoot '..\..\MIKROLET-Web-Main\index.html'
if (-not (Test-Path -LiteralPath $mainIndex) -and -not (Test-Path -LiteralPath $phaseTwoIndex) -and -not (Test-Path -LiteralPath $phaseOneIndex) -and -not (Test-Path -LiteralPath $phaseZeroIndex)) { throw 'Web build not found. Run Build-Web.ps1 first.' }
Write-Output 'Open http://127.0.0.1:3300 in Chrome or Edge (port is fixed in Tools/preview-config.cjs). Press Ctrl+C here to stop the preview server.'
& node $serverScript
