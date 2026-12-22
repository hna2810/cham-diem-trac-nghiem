$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$t="$HOME/android-omr-tools"
$env:JAVA_HOME=(Get-ChildItem "$t/zulu*-jdk*" -Directory | Select-Object -First 1).FullName
$env:Path="$env:JAVA_HOME/bin;$t/android-15;$env:Path"
$lib="$t/android-35/android.jar"
function Assert-Build { if($LASTEXITCODE -ne 0){ throw 'Build failed' } }
$dir="$t/build-1.2"
New-Item -ItemType Directory -Force "$dir/classes","$dir/dex" | Out-Null
javac -encoding UTF-8 --release 8 -classpath $lib -d "$dir/classes" Main.java Layout.java Reader.java Grade.java Workbook.java AnswerGrid.java ExamLibrary.java StableScan.java Marked.java Album.java
Assert-Build
jar cf "$dir/app.jar" -C "$dir/classes" .
Assert-Build
java -cp "$t/android-15/lib/d8.jar" com.android.tools.r8.D8 --min-api 26 --lib $lib --output "$dir/dex" "$dir/app.jar"
Assert-Build
Copy-Item res "$dir" -Recurse -Force
Copy-Item AndroidManifest.xml "$dir" -Force
Set-Location $dir
aapt2 compile "$dir\res\drawable\icon.xml" -o "$dir/res.zip"
Assert-Build
aapt2 link -I $lib --manifest AndroidManifest.xml -o "$dir/base.apk" "$dir/res.zip"
Assert-Build
jar uf "$dir/base.apk" -C "$dir/dex" classes.dex
Assert-Build
zipalign -f 4 "$dir/base.apk" "$dir/aligned.apk"
Assert-Build
$keys="$HOME/.android-omr-release"
New-Item -ItemType Directory -Force $keys | Out-Null
$ks="$keys/phieu.p12"
$secret="$keys/signing.xml"
if(!(Test-Path $secret)){
 if(Test-Path $ks){throw 'Missing signing password'}
 $bytes=New-Object byte[] 32
 $rng=[Security.Cryptography.RandomNumberGenerator]::Create()
 $rng.GetBytes($bytes)
 ConvertTo-SecureString ([Convert]::ToBase64String($bytes)) -AsPlainText -Force | Export-Clixml $secret
}
$env:OMR_SIGN_PASS=[Net.NetworkCredential]::new('',(Import-Clixml $secret)).Password
try {
 if(!(Test-Path $ks)){
  keytool -genkeypair -keystore $ks -storetype PKCS12 -storepass:env OMR_SIGN_PASS -keypass:env OMR_SIGN_PASS -alias phieu -keyalg RSA -keysize 3072 -validity 11000 -dname "CN=Cham Phieu"
  Assert-Build
 }
 $apk="$HOME/Desktop/Cham-Phieu-1.2.apk"
 java -jar "$t/android-15/lib/apksigner.jar" sign --ks $ks --ks-pass env:OMR_SIGN_PASS --out $apk "$dir/aligned.apk"
 Assert-Build
 java -jar "$t/android-15/lib/apksigner.jar" verify --verbose $apk
 Assert-Build
 aapt dump badging $apk | Select-Object -First 12
} finally {
 Remove-Item Env:OMR_SIGN_PASS -ErrorAction SilentlyContinue
}
