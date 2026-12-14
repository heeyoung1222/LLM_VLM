param([switch]$CheckOnly, [switch]$ReloadGuidance, [switch]$PresentationCapture, [ValidateRange(1024,65535)][int]$Port = 8783)
$ErrorActionPreference = 'Stop'

function Get-LocalModels {
    try { return Invoke-RestMethod -Uri 'http://127.0.0.1:11434/api/tags' -TimeoutSec 2 }
    catch { return $null }
}

function New-RoleToken {
    $bytes = New-Object byte[] 32
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    try { $rng.GetBytes($bytes) } finally { $rng.Dispose() }
    return [Convert]::ToBase64String($bytes)
}

function Read-RoleToken([string]$Ciphertext) {
    $secure = ConvertTo-SecureString -String $Ciphertext -ErrorAction Stop
    $pointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
    try { return [Runtime.InteropServices.Marshal]::PtrToStringBSTR($pointer) }
    finally {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($pointer)
        $secure.Dispose()
    }
}

if ($env:OS -ne 'Windows_NT') { throw 'Windows DPAPI is required for this launcher.' }
$pythonCommand = Get-Command python -ErrorAction Stop
Push-Location $PSScriptRoot
try {
    & $pythonCommand.Source -c 'import PIL, cv2, numpy, rapidocr, onnxruntime; import iphone_relay, ios_guidance'
    if ($LASTEXITCODE -ne 0) { throw 'Python dependencies are missing; install the project runtime dependencies first.' }
    Write-Host 'Python dependencies: ready.'

    $models = Get-LocalModels
    if (!$models -and !$CheckOnly) {
        $ollamaCommand = Get-Command ollama -ErrorAction SilentlyContinue
        $ollamaPath = if ($ollamaCommand) { $ollamaCommand.Source } else {
            Join-Path $env:LOCALAPPDATA 'Packages/OpenAI.Codex_2p2nqsd0c76g0/LocalCache/Local/KakaoCourtRuntime/ollama.exe'
        }
        if (!(Test-Path -LiteralPath $ollamaPath -PathType Leaf)) { throw 'Ollama executable is unavailable.' }
        Start-Process -FilePath $ollamaPath -ArgumentList 'serve' -WindowStyle Hidden
        for ($attempt = 0; $attempt -lt 10; $attempt++) {
            $models = Get-LocalModels
            if ($models) { break }
            Start-Sleep -Seconds 1
        }
    }
    if (!$models) { throw 'Local model service is unavailable. CheckOnly does not start it.' }
    $modelName = if ($env:PHONE_GUIDE_MODEL) { $env:PHONE_GUIDE_MODEL } else { 'qwen3.5:2b' }
    if ($modelName -notin @($models.models | ForEach-Object name)) { throw "Required local model unavailable: $modelName" }
    Write-Host "Local model: $modelName ready."

    $secretDirectory = Join-Path $env:LOCALAPPDATA 'PhoneGuide'
    $secretPath = Join-Path $secretDirectory 'iphone-relay-secrets.json'
    if ($CheckOnly) {
        if (Test-Path -LiteralPath $secretPath -PathType Leaf) {
            Write-Host 'Encrypted role secrets: present (not decrypted by CheckOnly).'
        } else { Write-Host 'Encrypted role secrets: will be created on first launch.' }
        Write-Host 'Checks complete; no service or token was created.'
        return
    }
    if (!(Test-Path -LiteralPath $secretPath)) {
        $null = New-Item -ItemType Directory -Path $secretDirectory -Force
        $sourceSecure = ConvertTo-SecureString (New-RoleToken) -AsPlainText -Force
        $bridgeSecure = ConvertTo-SecureString (New-RoleToken) -AsPlainText -Force
        try {
            $encrypted = @{ version = 1; source = (ConvertFrom-SecureString $sourceSecure); bridge = (ConvertFrom-SecureString $bridgeSecure) } | ConvertTo-Json
        } finally { $sourceSecure.Dispose(); $bridgeSecure.Dispose() }
        # CreateNew prevents replacing the persistent identity during two launches.
        $stream = [IO.File]::Open($secretPath, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write, [IO.FileShare]::None)
        try {
            $encoded = [Text.Encoding]::UTF8.GetBytes($encrypted)
            $stream.Write($encoded, 0, $encoded.Length)
        } finally { $stream.Dispose(); $encrypted = $null }
    }
    $saved = Get-Content -LiteralPath $secretPath -Raw | ConvertFrom-Json
    if ($saved.version -ne 1) { throw 'Unsupported encrypted secrets version.' }
    $priorSource = $env:IPHONE_SOURCE_TOKEN
    $priorBridge = $env:IPHONE_BRIDGE_TOKEN
    try {
        $env:IPHONE_SOURCE_TOKEN = Read-RoleToken $saved.source
        $env:IPHONE_BRIDGE_TOKEN = Read-RoleToken $saved.bridge
        if ($env:IPHONE_SOURCE_TOKEN.Length -lt 24 -or $env:IPHONE_BRIDGE_TOKEN.Length -lt 24 -or $env:IPHONE_SOURCE_TOKEN -eq $env:IPHONE_BRIDGE_TOKEN) {
            throw 'Invalid role secrets; launch cancelled.'
        }
        Write-Host "Starting iPhone relay on 127.0.0.1:$Port. Role tokens are not printed."
        [string[]]$reloadOptions = @()
        if ($ReloadGuidance) { $reloadOptions += '--reload-guidance' }
        if ($PresentationCapture) { $reloadOptions += '--presentation-capture' }
        & $pythonCommand.Source (Join-Path $PSScriptRoot 'iphone_relay.py') --host 127.0.0.1 --port $Port @reloadOptions
        if ($LASTEXITCODE -ne 0) { throw "Relay exited with status $LASTEXITCODE." }
    } finally {
        $env:IPHONE_SOURCE_TOKEN = $priorSource
        $env:IPHONE_BRIDGE_TOKEN = $priorBridge
        $saved = $null
    }
} finally { Pop-Location }
