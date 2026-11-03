#!/usr/bin/env bash
# Gradle'sız, doğrudan Android build-tools ile APK derler.
# Gerekli: JDK 17+, ANDROID_HOME altında platforms;android-34 ve build-tools;34.0.0
set -euo pipefail
cd "$(dirname "$0")"
SDK="${ANDROID_HOME:-/root/android-sdk}"
BT="$SDK/build-tools/34.0.0"
JAR="$SDK/platforms/android-34/android.jar"
OUT=build
rm -rf "$OUT" && mkdir -p "$OUT/gen" "$OUT/classes" "$OUT/dex"

"$BT/aapt2" compile --dir app/res -o "$OUT/res.zip"
"$BT/aapt2" link -I "$JAR" --manifest app/AndroidManifest.xml -A app/assets \
  --java "$OUT/gen" -o "$OUT/unsigned.apk" "$OUT/res.zip"

javac --release 11 -nowarn -classpath "$JAR" -d "$OUT/classes" \
  $(find app/src "$OUT/gen" -name '*.java') 2>&1 | grep -v "bootstrap classpath\|obsolete\|warning" || true
(cd "$OUT/classes" && jar cf ../classes.jar .)
"$BT/d8" --lib "$JAR" --min-api 24 --output "$OUT/dex" "$OUT/classes.jar"

cp "$OUT/unsigned.apk" "$OUT/app.apk"
(cd "$OUT/dex" && zip -q -j ../app.apk classes.dex)
"$BT/zipalign" -f -p 4 "$OUT/app.apk" "$OUT/aligned.apk"

KS=debug.keystore
[ -f "$KS" ] || keytool -genkeypair -keystore "$KS" -storepass android -keypass android \
  -alias kadir -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=Kadir" >/dev/null 2>&1
"$BT/apksigner" sign --ks "$KS" --ks-pass pass:android --key-pass pass:android \
  --out uskudar-sponsor-turu.apk "$OUT/aligned.apk"
"$BT/apksigner" verify uskudar-sponsor-turu.apk && echo "OK: $(pwd)/uskudar-sponsor-turu.apk"
