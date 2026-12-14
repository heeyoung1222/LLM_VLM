param(
    [string]$Sdk = "$env:LOCALAPPDATA/PhoneGuideSdk",
    [string]$Jdk = ""
)
$ErrorActionPreference = 'Stop'
if (!$Jdk) { $Jdk = (Get-ChildItem $Sdk -Directory -Filter 'jdk-17*' | Select-Object -First 1).FullName }
$env:JAVA_HOME = $Jdk
$env:Path = "$Jdk/bin;$env:Path"
$platform = Join-Path $Sdk 'platforms/android-34/android.jar'
$tools = Join-Path $Sdk 'build-tools/34.0.0'
$work = Join-Path $PSScriptRoot 'build'
$classes = Join-Path $work 'classes'
$dex = Join-Path $work 'dex'
New-Item -ItemType Directory -Force $classes,$dex | Out-Null
function Run([string]$Executable, [string[]]$Parameters) {
    & $Executable @Parameters
    if ($LASTEXITCODE -ne 0) { throw "$Executable failed ($LASTEXITCODE)" }
}
$sources = @(Get-ChildItem (Join-Path $PSScriptRoot 'src') -Recurse -Filter '*.java' | ForEach-Object FullName)
Run "$Jdk/bin/javac.exe" (@('-encoding','UTF-8','--release','8','-classpath',$platform,'-d',$classes) + $sources)
$compiled = @(Get-ChildItem $classes -Recurse -Filter '*.class' | ForEach-Object FullName)
Run "$tools/d8.bat" (@('--lib',$platform,'--min-api','29','--output',$dex) + $compiled)
$unsigned = Join-Path $work 'unsigned.apk'
Run "$tools/aapt.exe" @('package','-f','-M',"$PSScriptRoot/AndroidManifest.xml",'-I',$platform,'-S',"$PSScriptRoot/res",'-F',$unsigned)
Push-Location $dex
try { Run "$tools/aapt.exe" @('add',$unsigned,'classes.dex') } finally { Pop-Location }
$aligned = Join-Path $work 'aligned.apk'
Run "$tools/zipalign.exe" @('-f','4',$unsigned,$aligned)
$key = Join-Path $work 'debug.keystore'
if (!(Test-Path $key)) {
    Run "$Jdk/bin/keytool.exe" @('-genkeypair','-keystore',$key,'-storepass','android','-keypass','android','-alias','androiddebugkey','-keyalg','RSA','-keysize','2048','-validity','10000','-dname','CN=Android Debug')
}
$apk = Join-Path $PSScriptRoot 'phone-guide.apk'
Run "$tools/apksigner.bat" @('sign','--ks',$key,'--ks-pass','pass:android','--out',$apk,$aligned)
Run "$tools/apksigner.bat" @('verify','--verbose',$apk)
