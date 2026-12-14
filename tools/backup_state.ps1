<#
.SYNOPSIS
  Atomic backup & one-click restore for 《灵符对弈》 lobby state file (LF_STATE_FILE).
  Uses repository-relative defaults; safe for Windows Task Scheduler or manual pre-deploy snapshots.
#>
param(
    [ValidateSet("Backup", "Restore")]
    [string]$Action = "Backup",
    [string]$StateFile = ".local/lf_lobby_state.json",
    [string]$BackupDir = ".local/backups",
    [string]$RestoreFrom = "",
    [int]$KeepLatest = 24
)

$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$statePath = if ([System.IO.Path]::IsPathRooted($StateFile)) { $StateFile } else { Join-Path $RepoRoot $StateFile }
$bkRoot = if ([System.IO.Path]::IsPathRooted($BackupDir)) { $BackupDir } else { Join-Path $RepoRoot $BackupDir }
New-Item -ItemType Directory -Force -Path $bkRoot | Out-Null

if ($Action -eq "Backup") {
    if (-not (Test-Path $statePath)) { throw "State file not found: $statePath" }
    $ts = Get-Date -Format "yyyyMMdd_HHmmss"
    $dest = Join-Path $bkRoot "lf_lobby_state_$ts.json"
    Copy-Item -LiteralPath $statePath -Destination $dest -Force
    $hash = (Get-FileHash -Algorithm SHA256 -LiteralPath $dest).Hash.ToLowerInvariant()
    "$hash  $(Split-Path -Leaf $dest)" | Set-Content -Encoding UTF8 "$dest.sha256"
    $old = Get-ChildItem $bkRoot -Filter "lf_lobby_state_*.json" | Sort-Object LastWriteTime -Descending | Select-Object -Skip $KeepLatest
    foreach ($f in $old) {
        Remove-Item -Force -ErrorAction SilentlyContinue $f.FullName, "$($f.FullName).sha256"
    }
    Write-Host "BACKUP_OK file=$dest sha256=$hash"
} else {
    if ([string]::IsNullOrWhiteSpace($RestoreFrom)) {
        $latest = Get-ChildItem $bkRoot -Filter "lf_lobby_state_*.json" | Sort-Object LastWriteTime -Descending | Select-Object -First 1
        if (-not $latest) { throw "No backup files found in $bkRoot" }
        $RestoreFrom = $latest.FullName
    }
    if (-not (Test-Path $RestoreFrom)) { throw "Restore file not found: $RestoreFrom" }
    $shaFile = "$RestoreFrom.sha256"
    if (Test-Path $shaFile) {
        $expected = ((Get-Content $shaFile -Raw).Trim() -split '\s+')[0].ToLowerInvariant()
        $actual = (Get-FileHash -Algorithm SHA256 -LiteralPath $RestoreFrom).Hash.ToLowerInvariant()
        if ($expected -ne $actual) { throw "SHA-256 mismatch on ${RestoreFrom}: expected $expected got $actual" }
    }
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $statePath) | Out-Null
    $tmp = "$statePath.restore.tmp"
    Copy-Item -LiteralPath $RestoreFrom -Destination $tmp -Force
    Move-Item -LiteralPath $tmp -Destination $statePath -Force
    Write-Host "RESTORE_OK from=$RestoreFrom -> $statePath"
}
