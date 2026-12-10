param(
    [string]$UnityEditor = 'C:\Program Files\Unity\Hub\Editor\6000.6.3f1\Editor\Unity.exe',
    [ValidateSet(0, 1)][int]$Phase = 1
)
$ErrorActionPreference = 'Stop'
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$logPath = Join-Path $projectRoot "Logs\phase$Phase-build.log"
New-Item -ItemType Directory -Force -Path (Split-Path $logPath) | Out-Null
$method = if ($Phase -eq 0) { 'Mikrolet.Editor.PhaseZeroBuild.BuildWeb' } else { 'Mikrolet.Editor.PhaseOneBuild.BuildWeb' }
$buildArgs = @('-batchmode', '-nographics', '-quit', '-projectPath', ('"' + $projectRoot + '"'), '-buildTarget', 'WebGL', '-executeMethod', $method, '-logFile', ('"' + $logPath + '"'))
$buildProcess = Start-Process -FilePath $UnityEditor -ArgumentList $buildArgs -WindowStyle Hidden -Wait -PassThru
if ($buildProcess.ExitCode -ne 0) { throw "Unity build failed ($($buildProcess.ExitCode)). See $logPath" }
Write-Output "Build finished. Log: $logPath"
