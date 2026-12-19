#!/bin/sh
# Gradle wrapper shim: uses system gradle if available, otherwise downloads Gradle 8.7 (CI-friendly).
set -e
GRADLE_VERSION="8.7"
APP_HOME=$(dirname "$0")
APP_HOME=$(cd "$APP_HOME" && pwd)
if [ -f "$APP_HOME/gradle/wrapper/gradle-wrapper.jar" ]; then
  exec java -jar "$APP_HOME/gradle/wrapper/gradle-wrapper.jar" "$@"
fi
if command -v gradle >/dev/null 2>&1; then
  exec gradle "$@"
fi
GRADLE_HOME="$HOME/.gradle-dist/gradle-$GRADLE_VERSION"
if [ ! -x "$GRADLE_HOME/bin/gradle" ]; then
  mkdir -p "$HOME/.gradle-dist"
  cd "$HOME/.gradle-dist"
  echo "Downloading Gradle $GRADLE_VERSION..."
  if command -v curl >/dev/null 2>&1; then
    curl -L -o gradle.zip "https://services.gradle.org/distributions/gradle-$GRADLE_VERSION-bin.zip"
  else
    wget -O gradle.zip "https://services.gradle.org/distributions/gradle-$GRADLE_VERSION-bin.zip"
  fi
  unzip -q -o gradle.zip
  rm gradle.zip
fi
exec "$GRADLE_HOME/bin/gradle" "$@"
