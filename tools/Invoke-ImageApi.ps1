param(
    [string]$Prompt = '',
    [string]$PromptFile = '',
    [Parameter(Mandatory=$true)]
    [string]$Output,
    [string[]]$Reference = @(),
    [string]$Size = '1024x1024',
    [ValidateSet('auto','transparent','opaque')]
    [string]$Background = 'transparent',
    [string]$Model = 'gpt-image-2.6-sunburst',
    [ValidateSet('max','high','medium','low','auto')]
    [string]$Quality = 'max',
    [int[]]$SlotOrder = @(),
    [switch]$DisableCodexFallback,
    [switch]$ForceCodexFallback,
    [int]$CodexTimeoutSec = 300
)

$ErrorActionPreference = 'Stop'
$isWin = ($env:OS -eq 'Windows_NT') -or ($PSVersionTable.Platform -eq 'Win32NT')
if ($isWin) {
    Add-Type -AssemblyName System.Security
}
Add-Type -AssemblyName System.Net.Http

if ([string]::IsNullOrWhiteSpace($Prompt) -and -not [string]::IsNullOrWhiteSpace($PromptFile)) {
    $Prompt = Get-Content -Raw -Encoding UTF8 -Path $PromptFile
}
if ([string]::IsNullOrWhiteSpace($Prompt)) {
    throw 'Either -Prompt or -PromptFile is required.'
}

$fullOutput = [System.IO.Path]::GetFullPath($Output)
$outDir = Split-Path -Parent $fullOutput
$resolvedRefs = @()
foreach ($refPath in $Reference) {
    if (-not (Test-Path $refPath)) { throw "Reference image not found: $refPath" }
    $resolvedRefs += (Resolve-Path $refPath).Path
}

function Test-ValidPngFile([string]$Path) {
    if (-not (Test-Path $Path)) { return $false }
    $fi = Get-Item $Path
    if ($fi.Length -lt 64) { return $false }
    $hdr = New-Object byte[] 8
    $fs = [System.IO.File]::OpenRead($Path)
    try {
        $n = $fs.Read($hdr, 0, 8)
        if ($n -lt 8) { return $false }
        return ($hdr[0] -eq 0x89 -and $hdr[1] -eq 0x50 -and $hdr[2] -eq 0x4E -and $hdr[3] -eq 0x47 -and $hdr[4] -eq 0x0D -and $hdr[5] -eq 0x0A -and $hdr[6] -eq 0x1A -and $hdr[7] -eq 0x0A)
    } finally {
        $fs.Dispose()
    }
}

$candidates = @()

if (-not $ForceCodexFallback) {
    if ($isWin -and -not [string]::IsNullOrWhiteSpace($env:LOCALAPPDATA)) {
        $vaultPath = Join-Path $env:LOCALAPPDATA 'DaoGameImageApi\keys.dpapi.json'
        if (Test-Path $vaultPath) {
            $raw = Get-Content -Raw -Encoding UTF8 $vaultPath | ConvertFrom-Json
            $allSlots = @()
            if ($raw.slots) {
                $allSlots = @($raw.slots.PSObject.Properties | Sort-Object { [int]$_.Name })
            }
            if ($SlotOrder.Count -gt 0) {
                foreach ($sn in $SlotOrder) {
                    $match = $allSlots | Where-Object { [int]$_.Name -eq $sn } | Select-Object -First 1
                    if ($match) {
                        $enc = [Convert]::FromBase64String($match.Value.dpapi_b64)
                        $dec = [System.Security.Cryptography.ProtectedData]::Unprotect($enc, $null, [System.Security.Cryptography.DataProtectionScope]::CurrentUser)
                        $candidates += [ordered]@{
                            source = "dpapi_slot_$sn"
                            slot = $sn
                            label = $match.Value.label
                            masked = $match.Value.masked
                            key = [System.Text.Encoding]::UTF8.GetString($dec)
                        }
                    }
                }
            } else {
                foreach ($prop in $allSlots) {
                    $enc = [Convert]::FromBase64String($prop.Value.dpapi_b64)
                    $dec = [System.Security.Cryptography.ProtectedData]::Unprotect($enc, $null, [System.Security.Cryptography.DataProtectionScope]::CurrentUser)
                    $candidates += [ordered]@{
                        source = "dpapi_slot_$($prop.Name)"
                        slot = [int]$prop.Name
                        label = $prop.Value.label
                        masked = $prop.Value.masked
                        key = [System.Text.Encoding]::UTF8.GetString($dec)
                    }
                }
            }
        }
    }

    if (-not [string]::IsNullOrWhiteSpace($env:OPENAI_API_KEY)) {
        $ek = $env:OPENAI_API_KEY.Trim()
        $m = if ($ek.Length -gt 12) { $ek.Substring(0,8) + '...' + $ek.Substring($ek.Length-4) } else { '***' }
        $candidates += [ordered]@{ source = 'env_OPENAI_API_KEY'; slot = 0; label = 'env'; masked = $m; key = $ek }
    }
}

$attempts = @()

# Tier 1: Direct OpenAI Images API (gpt-image-2.6-sunburst / max) using configured API key slots
if ($candidates.Count -gt 0) {
    $httpClient = New-Object System.Net.Http.HttpClient
    $httpClient.Timeout = [TimeSpan]::FromSeconds(240)
    try {
        foreach ($cand in $candidates) {
            $reqMsg = $null
            $content = $null
            $streams = @()
            try {
                if ($resolvedRefs.Count -gt 0) {
                    $uri = 'https://api.openai.com/v1/images/edits'
                    $mp = New-Object System.Net.Http.MultipartFormDataContent
                    $mp.Add((New-Object System.Net.Http.StringContent($Model)), 'model')
                    $mp.Add((New-Object System.Net.Http.StringContent($Prompt)), 'prompt')
                    $mp.Add((New-Object System.Net.Http.StringContent($Size)), 'size')
                    $mp.Add((New-Object System.Net.Http.StringContent($Quality)), 'quality')
                    $mp.Add((New-Object System.Net.Http.StringContent($Background)), 'background')
                    $mp.Add((New-Object System.Net.Http.StringContent('png')), 'output_format')
                    foreach ($refPath in $resolvedRefs) {
                        $fs = [System.IO.File]::OpenRead($refPath)
                        $streams += $fs
                        $sc = New-Object System.Net.Http.StreamContent($fs)
                        $ext = [System.IO.Path]::GetExtension($refPath).ToLowerInvariant()
                        $mime = switch ($ext) { '.jpg' { 'image/jpeg' } '.jpeg' { 'image/jpeg' } '.webp' { 'image/webp' } default { 'image/png' } }
                        $sc.Headers.ContentType = [System.Net.Http.Headers.MediaTypeHeaderValue]::Parse($mime)
                        $mp.Add($sc, 'image[]', [System.IO.Path]::GetFileName($refPath))
                    }
                    $content = $mp
                } else {
                    $uri = 'https://api.openai.com/v1/images/generations'
                    $bodyObj = [ordered]@{
                        model = $Model
                        prompt = $Prompt
                        size = $Size
                        quality = $Quality
                        background = $Background
                        output_format = 'png'
                    }
                    $json = $bodyObj | ConvertTo-Json -Depth 4
                    $content = New-Object System.Net.Http.StringContent($json, [System.Text.Encoding]::UTF8, 'application/json')
                }

                $reqMsg = New-Object System.Net.Http.HttpRequestMessage([System.Net.Http.HttpMethod]::Post, $uri)
                $reqMsg.Headers.Authorization = New-Object System.Net.Http.Headers.AuthenticationHeaderValue('Bearer', $cand.key)
                $reqMsg.Content = $content

                $resp = $httpClient.SendAsync($reqMsg).GetAwaiter().GetResult()
                $respBody = $resp.Content.ReadAsStringAsync().GetAwaiter().GetResult()
                $statusCode = [int]$resp.StatusCode

                if ($resp.IsSuccessStatusCode) {
                    $parsed = $respBody | ConvertFrom-Json
                    $b64 = $parsed.data[0].b64_json
                    if ([string]::IsNullOrWhiteSpace($b64)) { throw 'No b64_json in API response.' }
                    $imgBytes = [Convert]::FromBase64String($b64)

                    if ($outDir) { New-Item -ItemType Directory -Force -Path $outDir | Out-Null }
                    [System.IO.File]::WriteAllBytes($fullOutput, $imgBytes)
                    $sha = (Get-FileHash -Algorithm SHA256 -Path $fullOutput).Hash.ToLowerInvariant()

                    $meta = [ordered]@{
                        ok = $true
                        used_openai_api_key = $true
                        used_local_codex = $false
                        route = 'openai_images_api'
                        endpoint = $uri
                        model_requested = $Model
                        quality_requested = $Quality
                        size_requested = $Size
                        background_requested = $Background
                        key_source = $cand.source
                        key_slot = $cand.slot
                        key_label = $cand.label
                        key_masked = $cand.masked
                        references = $resolvedRefs
                        output_path = $fullOutput
                        sha256 = $sha
                        bytes = $imgBytes.Length
                        created_utc = (Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ')
                        usage = $parsed.usage
                    }
                    $meta | ConvertTo-Json -Depth 6 | Set-Content -Encoding UTF8 -Path ($fullOutput + '.generation.json')
                    $meta | ConvertTo-Json -Depth 6
                    exit 0
                } else {
                    $attempts += [ordered]@{
                        source = $cand.source
                        slot = $cand.slot
                        label = $cand.label
                        masked = $cand.masked
                        http_status = $statusCode
                        error_snippet = $respBody.Substring(0, [Math]::Min(300, $respBody.Length))
                    }
                    if ($statusCode -eq 400) { break }
                }
            } catch {
                $attempts += [ordered]@{
                    source = $cand.source
                    slot = $cand.slot
                    label = $cand.label
                    masked = $cand.masked
                    http_status = 0
                    error_snippet = $_.Exception.Message
                }
            } finally {
                foreach ($st in $streams) { try { $st.Dispose() } catch {} }
                if ($reqMsg) { try { $reqMsg.Dispose() } catch {} }
            }
        }
    } finally {
        $httpClient.Dispose()
    }
}

# Tier 2: Automatic fallback to locally logged-in Codex CLI account (image_generation, gpt-image-2.6-sunburst / max)
$codexAttempt = $null
if (-not $DisableCodexFallback) {
    $codexExe = $null
    if ($isWin) {
        $codexPkg = Get-AppxPackage -Name 'OpenAI.Codex' -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($codexPkg) {
            $candidateExe = Join-Path $codexPkg.InstallLocation 'app\resources\codex.exe'
            if (Test-Path $candidateExe) { $codexExe = $candidateExe }
        }
    }
    if (-not $codexExe) {
        $codexCmd = Get-Command codex -ErrorAction SilentlyContinue
        if ($codexCmd) { $codexExe = $codexCmd.Source }
    }
    if ($codexExe) {
        $prevEap = $ErrorActionPreference
        $ErrorActionPreference = 'Continue'
        try {
            $loginOut = (& $codexExe login status 2>&1 | ForEach-Object { "$_" } | Out-String).Trim()
            $loginExit = $LASTEXITCODE
        } finally {
            $ErrorActionPreference = $prevEap
        }
        $loginOk = ($loginExit -eq 0) -and ($loginOut -match 'Logged in')
        if ($loginOk) {
            if ($outDir) { New-Item -ItemType Directory -Force -Path $outDir | Out-Null }
            $outName = [System.IO.Path]::GetFileName($fullOutput)
            $preExists = Test-Path $fullOutput
            $preWriteUtc = if ($preExists) { (Get-Item $fullOutput).LastWriteTimeUtc } else { [DateTime]::MinValue }
            $lastMsgFile = Join-Path ([System.IO.Path]::GetTempPath()) ("codex-img-" + [Guid]::NewGuid().ToString('N') + ".txt")

            try {
                $refSection = ''
                if ($resolvedRefs.Count -gt 0) {
                    $refSection = "Reference images have been attached to this prompt (and are also located at: " + ($resolvedRefs -join ', ') + "). Preserve their visual style, palette, and linework faithfully."
                }
                $codexPrompt = @"
You are running as an automated image-generation backend ONLY. Do NOT edit code, do NOT run git commands, and do NOT modify any file other than the target PNG output.
Task:
1. Call your built-in image generation tool (`image_generation`) using model `$Model` at highest quality (`quality: "$Quality"`), size `$Size`, background `$Background`, output format PNG.
2. Prompt to generate:
$Prompt
3. $refSection
4. Save or copy the final generated PNG image directly to this exact file path:
$fullOutput
(Current working directory is $outDir, target filename is $outName.)
5. Verify the file exists at $fullOutput as a valid non-empty PNG, then reply in one short line confirming the saved path and model/quality used.
"@

                $codexModel = 'gpt-6.3-astra'
                $codexEffort = 'ultra'
                $codexArgs = @(
                    'exec',
                    '-m', $codexModel,
                    '--ephemeral',
                    '--skip-git-repo-check',
                    '--enable', 'image_generation',
                    '-s', 'workspace-write',
                    '-C', $outDir,
                    '-c', 'approval_policy="never"',
                    '-c', "model_reasoning_effort=`"$codexEffort`"",
                    '-o', $lastMsgFile
                )
                $addedDirs = @{}
                foreach ($rf in $resolvedRefs) {
                    $codexArgs += @('-i', $rf)
                    $rdir = Split-Path -Parent $rf
                    if ($rdir -and -not $addedDirs.ContainsKey($rdir.ToLowerInvariant())) {
                        $addedDirs[$rdir.ToLowerInvariant()] = $true
                        $codexArgs += @('--add-dir', $rdir)
                    }
                }
                $codexArgs += '-'

                $prevEap2 = $ErrorActionPreference
                $ErrorActionPreference = 'Continue'
                try {
                    $codexRawOut = ($codexPrompt | & $codexExe @codexArgs 2>&1 | ForEach-Object { "$_" } | Out-String)
                    $codexExit = $LASTEXITCODE
                } finally {
                    $ErrorActionPreference = $prevEap2
                }
                $rawLastMsg = if (Test-Path $lastMsgFile) { Get-Content -Raw -Encoding UTF8 $lastMsgFile } else { '' }
                $lastMsg = if ($null -ne $rawLastMsg) { $rawLastMsg.Trim() } else { '' }

                $writtenFresh = (Test-ValidPngFile $fullOutput) -and ((-not $preExists) -or ((Get-Item $fullOutput).LastWriteTimeUtc -gt $preWriteUtc))
                if ($codexExit -eq 0 -and $writtenFresh) {
                    $fi = Get-Item $fullOutput
                    $sha = (Get-FileHash -Algorithm SHA256 -Path $fullOutput).Hash.ToLowerInvariant()
                    $meta = [ordered]@{
                        ok = $true
                        used_openai_api_key = $false
                        used_local_codex = $true
                        route = 'local_codex_cli'
                        codex_exe = $codexExe
                        codex_login = $loginOut
                        codex_model = $codexModel
                        codex_reasoning_effort = $codexEffort
                        model_requested = $Model
                        quality_requested = $Quality
                        size_requested = $Size
                        background_requested = $Background
                        references = $resolvedRefs
                        output_path = $fullOutput
                        sha256 = $sha
                        bytes = $fi.Length
                        created_utc = (Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ')
                        api_attempts = $attempts
                        codex_summary = $lastMsg.Substring(0, [Math]::Min(400, $lastMsg.Length))
                    }
                    $meta | ConvertTo-Json -Depth 6 | Set-Content -Encoding UTF8 -Path ($fullOutput + '.generation.json')
                    $meta | ConvertTo-Json -Depth 6
                    exit 0
                } else {
                    $snippet = if ($lastMsg) { $lastMsg } else { $codexRawOut }
                    $codexAttempt = [ordered]@{
                        ok = $false
                        codex_exe = $codexExe
                        codex_login = $loginOut
                        exit_code = $codexExit
                        output_valid_png = $writtenFresh
                        detail = $snippet.Substring(0, [Math]::Min(400, $snippet.Length))
                    }
                }
            } catch {
                $codexAttempt = [ordered]@{
                    ok = $false
                    codex_login = $loginOut
                    error = $_.Exception.Message
                }
            } finally {
                if (Test-Path $lastMsgFile) { Remove-Item -Force -ErrorAction SilentlyContinue $lastMsgFile }
            }
        } else {
            $codexAttempt = [ordered]@{ ok = $false; reason = 'codex_not_logged_in'; detail = $loginOut }
        }
    } else {
        $codexAttempt = [ordered]@{ ok = $false; reason = 'codex_cli_not_installed' }
    }
}

[ordered]@{
    ok = $false
    used_openai_api_key = $false
    used_local_codex = $false
    fallback = 'CODEX'
    reason = if ($candidates.Count -eq 0 -and -not $ForceCodexFallback) { 'no_api_keys_configured_and_local_codex_failed' } else { 'all_api_keys_and_local_codex_failed' }
    model = $Model
    quality = $Quality
    attempts = $attempts
    codex_attempt = $codexAttempt
} | ConvertTo-Json -Depth 6
exit 2
