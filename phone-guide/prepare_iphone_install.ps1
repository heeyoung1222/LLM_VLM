param(
    [Parameter(Mandatory=$true)][string]$Endpoint,
    [string]$IpaDirectory = (Join-Path $PSScriptRoot 'build/ios-run-44915793539')
)
$ErrorActionPreference = 'Stop'
$serverUri = [Uri]$Endpoint
if (!$serverUri.IsAbsoluteUri -or $serverUri.Scheme -ne 'https' -or !$serverUri.Host -or
    $serverUri.UserInfo -or $serverUri.Query -or $serverUri.Fragment -or $serverUri.AbsolutePath -ne '/') {
    throw 'Use an HTTPS server base URL, without credentials or a path.'
}
$baseUrl = $serverUri.AbsoluteUri.TrimEnd('/')
$secretFile = Join-Path $env:LOCALAPPDATA 'PhoneGuide/iphone-relay-secrets.json'
if (!(Test-Path -LiteralPath $secretFile)) { throw 'Start the relay once to create encrypted role secrets.' }
$savedRoles = Get-Content -LiteralPath $secretFile -Raw | ConvertFrom-Json
if ($savedRoles.version -ne 1) { throw 'Unsupported role secrets version.' }
function Read-PrivateRole([string]$Ciphertext) {
    $secureRole = ConvertTo-SecureString -String $Ciphertext
    $pointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secureRole)
    try { return [Runtime.InteropServices.Marshal]::PtrToStringBSTR($pointer) }
    finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($pointer); $secureRole.Dispose() }
}
$sourceToken = Read-PrivateRole $savedRoles.source
$bridgeToken = Read-PrivateRole $savedRoles.bridge
if ($sourceToken.Length -lt 32 -or $bridgeToken.Length -lt 32 -or $sourceToken -eq $bridgeToken) {
    throw 'Invalid role secrets.'
}
$health = Invoke-RestMethod -Uri ($baseUrl + '/health') -TimeoutSec 15
if (!$health.ok -or $health.v -ne 1) { throw 'Relay endpoint is not ready.' }
$privateOutput = Join-Path $env:LOCALAPPDATA ('PhoneGuide/install-ready/' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
$null = New-Item -ItemType Directory -Path $privateOutput -Force
$priorToken = $env:IPHONE_SOURCE_TOKEN
try {
    $env:IPHONE_SOURCE_TOKEN = $sourceToken
    & python (Join-Path $PSScriptRoot 'configure_capture_ipa.py') (Join-Path $IpaDirectory 'PhoneGuideCapture-unsigned.ipa') (Join-Path $privateOutput 'PhoneGuideCapture-configured-unsigned.ipa') --endpoint ($baseUrl + '/frame')
    if ($LASTEXITCODE -ne 0) { throw 'Could not configure the unsigned capture app.' }
    Copy-Item -LiteralPath (Join-Path $IpaDirectory 'PhoneGuideBridge-unsigned.ipa') -Destination $privateOutput
    # Private, local-only child setup record. Never copy it into the repository.
    @{ command_url = ($baseUrl + '/command'); bridge_token = $bridgeToken } |
        ConvertTo-Json | Set-Content -LiteralPath (Join-Path $privateOutput 'PRIVATE-bridge-setup.json') -Encoding utf8
    Write-Host ('Prepared private installation files: ' + $privateOutput)
    Write-Host 'Unsigned files still require account signing and device approval. Do not upload this folder.'
} finally {
    $env:IPHONE_SOURCE_TOKEN = $priorToken
    $sourceToken = $null; $bridgeToken = $null; $savedRoles = $null
}
