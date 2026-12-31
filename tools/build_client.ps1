<#
.SYNOPSIS
  Cross-platform Unity CLI build runner for 《灵符对弈》 (SelfCheck / CaptureFidelity / Windows64 / WebGL / Android / iOS)
  with config-driven primary-theme packaging & on-demand remote theme packs (config/theme_delivery.json).
#>
param(
    [ValidateSet("SelfCheck", "CaptureFidelity", "Windows64", "WebGL", "Android", "iOS")]
    [string]$Target = "Windows64",
    [ValidateSet("", "all", "dao_q", "coc_cartoon", "native")]
    [string]$GameTheme = "",
    [ValidateSet("", "both", "landscape", "portrait")]
    [string]$Orientation = "",
    [string]$ThemeConfig = "",
    [string]$CdnBaseUrl = "",
    [string]$UnityPath = $env:UNITY_EDITOR_PATH,
    [switch]$SkipArtSync
)

$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$ClientDir = Join-Path $RepoRoot "client"
$ReportDir = Join-Path $ClientDir "IntegrationReports"
New-Item -ItemType Directory -Force -Path $ReportDir | Out-Null

if ([string]::IsNullOrWhiteSpace($ThemeConfig)) {
    $ThemeConfig = Join-Path $RepoRoot "config\theme_delivery.json"
}

# Resolve effective primary theme & orientation from config/theme_delivery.json when CLI flag omitted
$resolvedTheme = $GameTheme
$resolvedOrientation = $Orientation
if (Test-Path $ThemeConfig) {
    $cfgObj = Get-Content $ThemeConfig -Raw | ConvertFrom-Json
    if ([string]::IsNullOrWhiteSpace($resolvedTheme)) {
        if ($cfgObj.builtin_themes -and $cfgObj.builtin_themes.Count -ge 3) {
            $resolvedTheme = "all"
        } elseif (-not [string]::IsNullOrWhiteSpace($cfgObj.primary_theme)) {
            $resolvedTheme = $cfgObj.primary_theme
        }
    }
    if ([string]::IsNullOrWhiteSpace($resolvedOrientation) -and -not [string]::IsNullOrWhiteSpace($cfgObj.build_orientation)) {
        $resolvedOrientation = $cfgObj.build_orientation
    }
}
if ([string]::IsNullOrWhiteSpace($resolvedTheme)) { $resolvedTheme = "dao_q" }
if ([string]::IsNullOrWhiteSpace($resolvedOrientation)) { $resolvedOrientation = "both" }

if ([string]::IsNullOrWhiteSpace($UnityPath)) {
    throw "Set -UnityPath or `$env:UNITY_EDITOR_PATH pointing to Unity 7000 Editor executable."
}
if (-not (Test-Path $UnityPath)) {
    throw "Unity executable not found at: $UnityPath"
}

if (-not $SkipArtSync) {
    $syncArgs = @("--config", $ThemeConfig, "--orientation", $resolvedOrientation)
    if (-not [string]::IsNullOrWhiteSpace($GameTheme)) { $syncArgs += @("--theme", $GameTheme) }
    $cdnArgs = @("--config", $ThemeConfig, "--orientation", $resolvedOrientation)
    if (-not [string]::IsNullOrWhiteSpace($GameTheme)) { $cdnArgs += @("--theme", $GameTheme) }
    if (-not [string]::IsNullOrWhiteSpace($CdnBaseUrl)) { $cdnArgs += @("--cdn-base-url", $CdnBaseUrl) }

    $pyCmd = Get-Command python -ErrorAction SilentlyContinue
    if ($pyCmd) {
        & $pyCmd.Source (Join-Path $RepoRoot "tools\sync_art_to_unity.py") @syncArgs
        if ($LASTEXITCODE -ne 0) { throw "sync_art_to_unity.py failed" }
        & $pyCmd.Source (Join-Path $RepoRoot "tools\build_cdn_bundles.py") @cdnArgs
        if ($LASTEXITCODE -ne 0) { throw "build_cdn_bundles.py failed" }
    } elseif (Get-Command uv -ErrorAction SilentlyContinue) {
        uv run --python 3.12 (Join-Path $RepoRoot "tools\sync_art_to_unity.py") @syncArgs
        if ($LASTEXITCODE -ne 0) { throw "sync_art_to_unity.py failed" }
        uv run --python 3.12 (Join-Path $RepoRoot "tools\build_cdn_bundles.py") @cdnArgs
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

$logFile = Join-Path $ReportDir ("unity_build_" + $Target.ToLowerInvariant() + "_" + $resolvedTheme + "_" + $resolvedOrientation + ".log")
$argList = @("-batchmode")
if ($Target -ne "CaptureFidelity") { $argList += "-nographics" }
$argList += @(
    "-quit",
    "-projectPath", "`"$ClientDir`"",
    "-executeMethod", $methodMap[$Target],
    "-gameTheme", $resolvedTheme,
    "-orientation", $resolvedOrientation,
    "-logFile", "`"$logFile`""
)

Write-Host "[build_client] Running Unity $Target (theme=$resolvedTheme, orientation=$resolvedOrientation, config=$ThemeConfig, method=$($methodMap[$Target]))..."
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
