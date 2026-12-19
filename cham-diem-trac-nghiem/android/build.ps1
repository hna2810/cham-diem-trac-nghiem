$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$t="$HOME/android-omr-tools"
$env:JAVA_HOME=(Get-ChildItem "$t/zulu*-jdk*" -Directory | Select-Object -First 1).FullName
$env:Path="$env:JAVA_HOME/bin;$t/android-15;$env:Path"
$lib="$t/android-35/android.jar"
function Assert-Build { if($LASTEXITCODE -ne 0){ throw 'Build failed' } }
$dir="$t/build-offline"
New-Item -ItemType Directory -Force "$dir/classes","$dir/dex" | Out-Null
javac -encoding UTF-8 --release 8 -classpath $lib -d "$dir/classes" Main.java Layout.java Reader.java Grade.java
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
if(!(Test-Path "$t/test.jks")){keytool -genkeypair -keystore "$t/test.jks" -storepass android -keypass android -alias androiddebugkey -keyalg RSA -keysize 2048 -validity 3650 -dname "CN=OMR Android Test"}
Assert-Build
java -jar "$t/android-15/lib/apksigner.jar" sign --ks "$t/test.jks" --ks-pass pass:android --out "$HOME/Desktop/Cham-Phieu-Offline.apk" "$dir/aligned.apk"
Assert-Build
java -jar "$t/android-15/lib/apksigner.jar" verify --verbose "$HOME/Desktop/Cham-Phieu-Offline.apk"
Assert-Build
aapt dump badging "$HOME/Desktop/Cham-Phieu-Offline.apk" | Select-Object -First 12
