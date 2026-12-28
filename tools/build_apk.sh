#!/bin/sh
# Сборка APK Block Blast Duel без Gradle: ecj -> d8 -> aapt2 -> apksigner.
set -e
ROOT=$(cd "$(dirname "$0")/.." && pwd)
TC="$ROOT/build/toolchain"
B="$ROOT/build/apk"
DIST="$ROOT/apk"

JAVA="$TC/jdk/bin/java"
KEYTOOL="$TC/jdk/bin/keytool"
AAPT2="$TC/aapt2"
ANDROID_JAR="$TC/android.jar"
ECJ="$TC/ecj-3.45.0.jar"
D8="$TC/d8.jar"
APKSIGNER="$TC/apksigner.jar"
KEYSTORE="$ROOT/android/keystore/release.keystore"
ALIAS=blockblastduel
PASS=blockblastduel

if [ ! -x "$JAVA" ] || [ ! -f "$D8" ]; then
  echo ">> готовлю тулчейн"
  sh "$ROOT/tools/setup_toolchain.sh"
fi

echo ">> чищу build/apk"
rm -rf "$B"
mkdir -p "$B/assets/js" "$B/assets/vendor" "$B/assets/licenses" "$B/classes" "$B/dex"

echo ">> копирую веб-часть в assets"
node "$ROOT/tools/bundle_web.mjs"
mkdir -p "$B/assets/vendor"
cp "$ROOT/vendor/peerjs.min.js" "$B/assets/vendor/"
cp "$ROOT/LICENSE" "$B/assets/licenses/LICENSE.txt" 2>/dev/null || true
if [ -d "$ROOT/node_modules/peerjs" ]; then
  cp "$ROOT/node_modules/peerjs/LICENSE" "$B/assets/licenses/peerjs-LICENSE.txt" 2>/dev/null || true
fi

echo ">> иконки"
"$TC/venv/bin/python" "$ROOT/tools/make_icons.py" "$ROOT/android/icon-source.png" "$ROOT/android/res"

echo ">> aapt2 compile/link"
"$AAPT2" compile --dir "$ROOT/android/res" -o "$B/res.zip"
"$AAPT2" link -o "$B/base.apk" \
  -I "$ANDROID_JAR" \
  --manifest "$ROOT/android/AndroidManifest.xml" \
  -A "$B/assets" \
  --min-sdk-version 23 \
  --target-sdk-version 34 \
  --version-code 1 --version-name 1.0 \
  "$B/res.zip"

echo ">> ecj (javac-совместимый компилятор)"
SRC=$(find "$ROOT/android/java" -name '*.java')
"$JAVA" -jar "$ECJ" -source 8 -target 8 -encoding UTF-8 -nowarn \
  -bootclasspath "$ANDROID_JAR" -classpath "$ANDROID_JAR" \
  -d "$B/classes" $SRC

echo ">> d8"
find "$B/classes" -name '*.class' > "$B/classes.list"
"$JAVA" -cp "$D8" com.android.tools.r8.D8 --release --min-api 23 \
  --lib "$ANDROID_JAR" --output "$B/dex" $(cat "$B/classes.list")

echo ">> упаковка"
cp "$B/base.apk" "$B/unsigned.apk"
(cd "$B/dex" && zip -q -u "$B/unsigned.apk" classes.dex)
"$TC/venv/bin/python" "$ROOT/tools/align_apk.py" "$B/unsigned.apk" "$B/aligned.apk"

echo ">> ключ"
if [ ! -f "$KEYSTORE" ]; then
  mkdir -p "$(dirname "$KEYSTORE")"
  "$KEYTOOL" -genkeypair -keystore "$KEYSTORE" -alias "$ALIAS" \
    -keyalg RSA -keysize 2048 -validity 10950 \
    -storepass "$PASS" -keypass "$PASS" \
    -dname "CN=Block Blast Duel,O=Arena,C=SE" 2>/dev/null
fi

echo ">> подпись"
mkdir -p "$DIST"
"$JAVA" -jar "$APKSIGNER" sign \
  --ks "$KEYSTORE" --ks-key-alias "$ALIAS" \
  --ks-pass "pass:$PASS" --key-pass "pass:$PASS" \
  --v1-signing-enabled true --v2-signing-enabled true --v3-signing-enabled true \
  --v4-signing-enabled false \
  --out "$DIST/BlockBlastDuel.apk" "$B/aligned.apk"

echo ">> проверка подписи"
"$JAVA" -jar "$APKSIGNER" verify --print-certs "$DIST/BlockBlastDuel.apk"
ls -la "$DIST/BlockBlastDuel.apk"
echo "готово"
