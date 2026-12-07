$ErrorActionPreference = "Stop"
$root = Resolve-Path (Join-Path $PSScriptRoot "..")
$platformDir = Join-Path $root "server-platform"
if (-not (Test-Path $platformDir)) {
    throw "Missing server-platform submodule. Run: git submodule update --init --recursive"
}
Push-Location $platformDir
try {
    $remotes = git remote
    if ($remotes -notcontains "upstream") {
        git remote add upstream https://github.com/luyuan-cpp/xuanming-server-mmo.git
        Write-Output "Added upstream remote -> https://github.com/luyuan-cpp/xuanming-server-mmo.git"
    } else {
        Write-Output "upstream remote already configured:"
        git remote -v | Select-String "upstream"
    }
} finally {
    Pop-Location
}
