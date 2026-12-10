<#
.SYNOPSIS
  Cross-platform Unity CLI build runner for 《灵符对弈》 (Windows64 / WebGL / Android / iOS).
  Uses repository-relative paths and $env:UNITY_EDITOR_PATH so it works on any machine.
#>
param(
    [ValidateSet("SelfCheck", "Windows64", "WebGL", "Android", "iOS")]
    [string]$Target = "Windows64",
    [string]$UnityPath = $env:UNITY_EDITOR_PATH
)

$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$ClientDir = Join-Path $RepoRoot "client"
$ReportDir = Join-Path $ClientDir "IntegrationReports"
New-Item -ItemType Directory -Force -Path $ReportDir | Out-Null

if ([string]::IsNullOrWhiteSpace($UnityPath)) {
    throw "Set -UnityPath or `$env:UNITY_EDITOR_PATH pointing to Unity 7000 Editor executable."
}
if (-not (Test-Path $UnityPath)) {
    throw "Unity executable not found at: $UnityPath"
}

$methodMap = @{
    "SelfCheck" = "Lingfu.Editor.LingfuSceneBuilder.BuildAllFromCli"
    "Windows64" = "Lingfu.Editor.LingfuBuildPipeline.BuildWindows64FromCli"
    "WebGL"     = "Lingfu.Editor.LingfuBuildPipeline.BuildWebGLFromCli"
    "Android"   = "Lingfu.Editor.LingfuBuildPipeline.BuildAndroidFromCli"
    "iOS"       = "Lingfu.Editor.LingfuBuildPipeline.BuildIOSFromCli"
}

$logFile = Join-Path $ReportDir ("unity_build_" + $Target.ToLowerInvariant() + ".log")
$args = @(
    "-batchmode", "-nographics", "-quit",
    "-projectPath", $ClientDir,
    "-executeMethod", $methodMap[$Target],
    "-logFile", $logFile
)

Write-Host "[build_client] Running Unity $Target ($($methodMap[$Target]))..."
$proc = Start-Process -FilePath $UnityPath -ArgumentList $args -Wait -PassThru
Write-Host "[build_client] ExitCode=$($proc.ExitCode)"
if ($proc.ExitCode -ne 0) {
    if (Test-Path $logFile) { Get-Content $logFile -Tail 60 }
    exit $proc.ExitCode
}
