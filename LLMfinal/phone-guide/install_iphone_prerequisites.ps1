param([switch]$Install)
$ErrorActionPreference = 'Stop'
$downloadDirectory = Join-Path $PSScriptRoot 'build/installers'
$admin = [Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
$checks = @(
    @{ Name='iTunes'; File='iTunes64Setup.exe'; Hash='221a24203f6182b7dc0e18055b1e9338a0c3c992c7fefe6b3be0460caf29db4d'; Installed=(Test-Path -LiteralPath 'C:/Program Files/iTunes/iTunes.exe') },
    @{ Name='iCloud'; File='iCloudSetup.exe'; Hash='4cfd20d13cdce2b5c435f2ddaf4ee4c81d976461846bf3b954e8af6cbcdeb9f7'; Installed=((Test-Path -LiteralPath 'C:/Program Files/Common Files/Apple/Internet Services/iCloud.exe') -or (Test-Path -LiteralPath 'C:/Program Files (x86)/Common Files/Apple/Internet Services/iCloud.exe')) }
)
foreach ($check in $checks) {
    $file = Join-Path $downloadDirectory $check.File
    if (!(Test-Path -LiteralPath $file)) { throw ('Missing official installer: ' + $check.File) }
    if ((Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash.ToLowerInvariant() -ne $check.Hash) {
        throw ('Installer checksum mismatch: ' + $check.File)
    }
    $signature = Get-AuthenticodeSignature -LiteralPath $file
    if ($signature.Status -ne 'Valid' -or $signature.SignerCertificate.Subject -notmatch 'O=Apple Inc\.') {
        throw ('Expected a valid Apple installer signature: ' + $check.File)
    }
    Write-Host ($check.Name + ': verified official installer; installed=' + $check.Installed)
}
$altReady = Test-Path -LiteralPath (Join-Path $env:LOCALAPPDATA 'Programs/PhoneGuideAltServer/AltServer.exe')
Write-Host ('AltServer user installation: ' + $altReady)
Write-Host ('Administrator session: ' + $admin)
if (!$Install) { Write-Host 'Read-only check complete. No installer was started.'; return }
if (!$admin) { throw 'Apple device drivers need an administrator-approved installation session. No installer was started.' }
foreach ($check in $checks) {
    if (!$check.Installed) {
        # Interactive vendor installers: the owner reviews license/UAC prompts.
        $process = Start-Process -FilePath (Join-Path $downloadDirectory $check.File) -WindowStyle Normal -Wait -PassThru
        Write-Host ($check.Name + ' installer exited with code ' + $process.ExitCode)
        if ($process.ExitCode -notin 0,3010) { throw ('Installer did not complete: ' + $check.Name) }
    }
}
Write-Host 'Re-run the read-only check before Apple account authentication.'
