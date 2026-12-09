$ErrorActionPreference = "Stop"
$root = Resolve-Path (Join-Path $PSScriptRoot "..")
$binDir = Join-Path $root ".local\bin"
$dataDir = Join-Path $root ".local\data"
New-Item -ItemType Directory -Force -Path $binDir, $dataDir | Out-Null

$battleBin = Join-Path $binDir "lf-battle.exe"
$lobbyBin = Join-Path $binDir "lf-lobby.exe"
$stateFile = Join-Path $dataDir "lf_lobby_state.json"

Write-Output "[1/3] Building lf-battle..."
Push-Location (Join-Path $root "server-battle")
go build -o $battleBin .\cmd\lf-battle
Pop-Location

Write-Output "[2/3] Building lf-lobby..."
Push-Location (Join-Path $root "server-platform\go\lf_lobby")
go build -o $lobbyBin .\cmd\lf-lobby
Pop-Location

if (-not $env:LF_SHARED_SECRET) {
    $env:LF_SHARED_SECRET = "dev-lingfuduiyi-shared-secret-local-only"
}
$env:LF_BATTLE_ADDR = ":19400"
$env:LF_LOBBY_ADDR = ":19380"
$env:LF_BATTLE_INTERNAL_URL = "http://127.0.0.1:19400"
$env:LF_BATTLE_PUBLIC_WS_URL = "ws://127.0.0.1:19400"
$env:LF_STATE_FILE = $stateFile
if ($env:LF_LLM_ENDPOINT) {
    Write-Output "Async Slow-Brain LLM advisor enabled: endpoint=$($env:LF_LLM_ENDPOINT) model=$($env:LF_LLM_MODEL)"
} else {
    Write-Output "PvE AI running in zero-dependency local Fast-Brain mode (set LF_LLM_ENDPOINT to attach optional free LLM)."
}

Write-Output "[3/3] Starting lf-battle (:19400) and lf-lobby (:19380) with atomic persistence at $stateFile ..."
$pBattle = Start-Process -FilePath $battleBin -PassThru -NoNewWindow
$pLobby = Start-Process -FilePath $lobbyBin -PassThru -NoNewWindow
Write-Output "RUNNING: lf-battle PID=$($pBattle.Id), lf-lobby PID=$($pLobby.Id). Press Ctrl+C to stop."
try {
    Wait-Process -Id $pBattle.Id, $pLobby.Id
} finally {
    Stop-Process -Id $pBattle.Id, $pLobby.Id -Force -ErrorAction SilentlyContinue
}
