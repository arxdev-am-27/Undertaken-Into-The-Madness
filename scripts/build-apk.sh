#!/usr/bin/env bash
# Builds an APK of the current web build. `pnpm apk` makes a debug one. `pnpm apk release` signs with
# the release key named by UNDERTAKEN_KEYSTORE_PROPERTIES (default: beside the toolchain).
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
toolchain="${ANDROID_TOOLCHAIN:-/mnt/arx_primary/Archives/Android_Toolchain}"

# shellcheck disable=SC1091
source "$toolchain/env.sh"
# env.sh selects JDK 17 for other projects. Capacitor 7 compiles with Java 21.
export JAVA_HOME="${UNDERTAKEN_JAVA_HOME:-/usr/lib/jvm/java-21-openjdk-amd64}"

# Gradle builds a mirror on the toolchain drive, which keeps its large output out of this project
# folder and so out of the Arx Cloud index.
stage="${UNDERTAKEN_BUILD_DIR:-$toolchain/build/undertaken}"

pnpm --dir "$root" build
pnpm --dir "$root/apps/game" cap:sync

capacitor="$(dirname "$(realpath "$root/apps/game/node_modules/@capacitor/android/package.json")")"
capacitor_relative="${capacitor#"$root"/}"
mkdir -p "$stage/apps/android" "$stage/$capacitor_relative"
rsync -a --delete --exclude build --exclude .gradle "$root/apps/android/" "$stage/apps/android/"
rsync -a --delete --exclude build "$capacitor/" "$stage/$capacitor_relative/"
# Capacitor plugins resolve to their own folders in the pnpm store, so mirror each of those too.
grep -oP "projectDir = new File\('\K\.\./\.\./[^']+" "$root/apps/android/capacitor.settings.gradle" | sort -u | while read -r plugin; do
  relative="${plugin#../../}"
  mkdir -p "$stage/$relative"
  rsync -a --delete --exclude build "$root/$relative/" "$stage/$relative/"
done

if [ "${1:-debug}" = release ]; then
  export UNDERTAKEN_KEYSTORE_PROPERTIES="${UNDERTAKEN_KEYSTORE_PROPERTIES:-$toolchain/keys/undertaken-release.properties}"
  "$stage/apps/android/gradlew" -p "$stage/apps/android" assembleRelease --console=plain
  echo "APK: $stage/apps/android/app/build/outputs/apk/release/app-release.apk"
else
  "$stage/apps/android/gradlew" -p "$stage/apps/android" assembleDebug --console=plain
  echo "APK: $stage/apps/android/app/build/outputs/apk/debug/app-debug.apk"
fi
