<#
.SYNOPSIS
  Cross-platform Unity CLI build runner for 《灵符对弈》 (SelfCheck / CaptureFidelity / Windows64 / WebGL / Android / iOS)
  with One-Client Three-Themes physical stripping (-GameTheme dao_q | coc_cartoon | native | all).
#>
param(
    [ValidateSet("SelfCheck", "CaptureFidelity", "Windows64", "WebGL", "Android", "iOS")]
    [string]$Target = "Windows64",
    [ValidateSet("all", "dao_q", "coc_cartoon", "native")]
    [string]$GameTheme = "all",
    [ValidateSet("both", "landscape", "portrait")]
    [string]$Orientation = "both",
    [string]$UnityPath = $env:UNITY_EDITOR_PATH,
    [switch]$SkipArtSync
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

if (-not $SkipArtSync) {
    $pyCmd = Get-Command python -ErrorAction SilentlyContinue
    if ($pyCmd) {
        & $pyCmd.Source (Join-Path $RepoRoot "tools\sync_art_to_unity.py") --theme $GameTheme --orientation $Orientation
        if ($LASTEXITCODE -ne 0) { throw "sync_art_to_unity.py failed" }
        & $pyCmd.Source (Join-Path $RepoRoot "tools\build_cdn_bundles.py") --theme $GameTheme --orientation $Orientation
        if ($LASTEXITCODE -ne 0) { throw "build_cdn_bundles.py failed" }
    } elseif (Get-Command uv -ErrorAction SilentlyContinue) {
        uv run --python 3.12 (Join-Path $RepoRoot "tools\sync_art_to_unity.py") --theme $GameTheme --orientation $Orientation
        if ($LASTEXITCODE -ne 0) { throw "sync_art_to_unity.py failed" }
        uv run --python 3.12 (Join-Path $RepoRoot "tools\build_cdn_bundles.py") --theme $GameTheme --orientation $Orientation
        if ($LASTEXITCODE -ne 0) { throw "build_cdn_bundles.py failed" }
    }
}

$methodMap = @{
    "SelfCheck"       = "Lingfu.Editor.LingfuSceneBuilder.BuildAllFromCli"
    "CaptureFidelity" = "Lingfu.Editor.LingfuUiFidelityCapture.CaptureAllFromCli"
    "Windows64"       = "Lingfu.Editor.LingfuBuildPipeline.BuildWindows64FromCli"
    "WebGL"           = "Lingfu.Editor.LingfuBuildPipeline.BuildWebGLFromCli"
    "Android"         = "Lingfu.Editor.LingfuBuildPipeline.BuildAndroidFromCli"
    "iOS"             = "Lingfu.Editor.LingfuBuildPipeline.BuildIOSFromCli"
}

$logFile = Join-Path $ReportDir ("unity_build_" + $Target.ToLowerInvariant() + "_" + $GameTheme + "_" + $Orientation + ".log")
$argList = @("-batchmode")
if ($Target -ne "CaptureFidelity") { $argList += "-nographics" }
$argList += @(
    "-quit",
    "-projectPath", "`"$ClientDir`"",
    "-executeMethod", $methodMap[$Target],
    "-gameTheme", $GameTheme,
    "-orientation", $Orientation,
    "-logFile", "`"$logFile`""
)

Write-Host "[build_client] Running Unity $Target (theme=$GameTheme, orientation=$Orientation, method=$($methodMap[$Target]))..."
$psi = New-Object System.Diagnostics.ProcessStartInfo
$psi.FileName = $UnityPath
$psi.Arguments = ($argList -join " ")
$psi.UseShellExecute = $false
$proc = [System.Diagnostics.Process]::Start($psi)
$proc.WaitForExit()
Write-Host "[build_client] ExitCode=$($proc.ExitCode)"
if ($proc.ExitCode -ne 0) {
    if (Test-Path $logFile) { Get-Content $logFile -Tail 60 }
    exit $proc.ExitCode
}
