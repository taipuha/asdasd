#!/bin/sh
# Скачивает тулчейн для сборки APK (JDK + aapt2 + d8 + ecj + apksigner).
# Всё кладётся в build/toolchain (не попадает в git).
set -e
ROOT=$(cd "$(dirname "$0")/.." && pwd)
TC="$ROOT/build/toolchain"
mkdir -p "$TC" "$TC/npm"
cd "$TC"

if [ ! -x "$TC/jdk/bin/java" ]; then
  python3 -m venv "$TC/venv"
  "$TC/venv/bin/pip" install -q --disable-pip-version-check jdk4py aapt2
  JDK=$(ls -d "$TC"/venv/lib/python*/site-packages/jdk4py/java-runtime)
  ln -sfn "$JDK" "$TC/jdk"
  # aapt2 кладётся пакетом без бита исполнения
  A2=$(ls "$TC"/venv/lib/python*/site-packages/aapt2/bin/Linux/aapt2)
  cp "$A2" "$TC/aapt2"
  chmod +x "$TC/aapt2"
else
  echo "jdk уже есть"
fi

# d8 (dexer) + apksigner/android.jar/ecj из npm-пакета minapk
if [ ! -f "$TC/d8.jar" ]; then
  cd "$TC/npm"
  npm pack @drxiaozhi/minapk >/dev/null 2>&1
  tar xzf drxiaozhi-minapk-*.tgz
  cp package/tools/d8.jar package/tools/apksigner.jar package/tools/ecj-3.45.0.jar \
     package/tools/android.jar "$TC"/
  cd "$TC"
else
  echo "d8/apksigner уже есть"
fi

chmod +x "$TC/aapt2" "$TC/jdk/bin/"* 2>/dev/null || true
"$TC/jdk/bin/java" -version >/dev/null 2>&1 && echo "java OK"
"$TC/aapt2" version 2>/dev/null || true
ls -la "$TC"/d8.jar "$TC"/apksigner.jar "$TC"/ecj-3.45.0.jar "$TC"/android.jar >/dev/null && echo "jar OK"
