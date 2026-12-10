param(
    [string]$UnityEditor = 'C:\Program Files\Unity\Hub\Editor\6000.6.3f1\Editor\Unity.exe'
)
$ErrorActionPreference = 'Stop'
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$logPath = Join-Path $projectRoot 'Logs\phase0-build.log'
New-Item -ItemType Directory -Force -Path (Split-Path $logPath) | Out-Null
$buildArgs = @('-batchmode', '-nographics', '-quit', '-projectPath', ('"' + $projectRoot + '"'), '-buildTarget', 'WebGL', '-executeMethod', 'Mikrolet.Editor.PhaseZeroBuild.BuildWeb', '-logFile', ('"' + $logPath + '"'))
$buildProcess = Start-Process -FilePath $UnityEditor -ArgumentList $buildArgs -WindowStyle Hidden -Wait -PassThru
if ($buildProcess.ExitCode -ne 0) { throw "Unity build failed ($($buildProcess.ExitCode)). See $logPath" }
Write-Output "Build finished. Log: $logPath"
