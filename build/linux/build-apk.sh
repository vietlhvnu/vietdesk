#!/usr/bin/env bash
# Build .apk arm64 (flutter-build.yml:1614-1760). Cách dùng: build-apk.sh <nguồn> <bridge> <ra> [tên]
# KHOA_ANDROID=<thư mục có key.properties và keystore>: ký bằng khoá đó. Không đặt thì ký debug.
# Đổi tên thư viện bằng LIB_CARGO / LIB_JNI khi nguồn khác đổi tên crate.
source "$(dirname "$(readlink -f "$0")")/chung.sh"
[ $# -ge 3 ] || loi "cách dùng: $0 <nguồn> <bridge> <ra> [tên]"
NGUON=$(readlink -f "$1"); BRIDGE=$(readlink -f "$2"); RA=$(readlink -m "$3"); TEN=${4:-$(basename "$NGUON")}
CAY="$WORKROOT/$TEN-apk"
LIB_CARGO=${LIB_CARGO:-liblibrustdesk.so}; LIB_JNI=${LIB_JNI:-librustdesk.so}
export PATH="$FLUTTER_BUILD/bin:$PATH" PUB_CACHE="$TC/pub-build" VCPKG_ROOT="$VCPKG_ANDROID"

command -v cargo-ndk >/dev/null && cargo ndk --version 2>/dev/null | grep -q " $CARGO_NDK_VER\$" ||
  timeout 3600 cargo install cargo-ndk --version "$CARGO_NDK_VER" --locked

chuan_bi_cay "$NGUON" "$CAY"
ap_bridge "$BRIDGE" "$CAY"
va_flutter "$CAY"
nap_bien "$CAY"
cd "$CAY"
vcpkg_cai "$VCPKG_ROOT" "$CAY" arm64-android
(cd flutter && timeout 1200 flutter pub get --enforce-lockfile)

noi "cargo ndk (chờ khoá LTO)"
khoa_build timeout 10800 bash ./flutter/ndk_arm64.sh
jni=flutter/android/app/src/main/jniLibs/arm64-v8a
mkdir -p "$jni"
cp "$ANDROID_NDK_HOME/toolchains/llvm/prebuilt/linux-x86_64/sysroot/usr/lib/aarch64-linux-android/libc++_shared.so" "$jni/"
cp "target/aarch64-linux-android/release/$LIB_CARGO" "$jni/$LIB_JNI"

sed -i 's/org.gradle.jvmargs=-Xmx1024M/org.gradle.jvmargs=-Xmx2g/g' flutter/android/gradle.properties
if [ -n "${KHOA_ANDROID:-}" ]; then
  kp="$KHOA_ANDROID/key.properties"
  [ -f "$kp" ] || loi "thiếu $kp"
  ks=$(sed -n 's/\r$//; s/^storeFile=//p' "$kp")
  [ -f "$KHOA_ANDROID/$ks" ] || loi "thiếu keystore $KHOA_ANDROID/$ks"
  trap 'rm -f "$CAY/flutter/android/key.properties"' EXIT
  (umask 077; { sed 's/\r$//' "$kp" | grep -v '^storeFile='; echo "storeFile=$KHOA_ANDROID/$ks"; } > flutter/android/key.properties)
else
  noi "không có KHOA_ANDROID: ký bằng khoá debug"
  sed -i 's/signingConfigs.release/signingConfigs.debug/g' flutter/android/app/build.gradle
fi
(cd flutter && khoa_build timeout 7200 flutter build apk --release --target-platform android-arm64 --split-per-abi)
apk=flutter/build/app/outputs/flutter-apk/app-arm64-v8a-release.apk
[ -f "$apk" ] || loi "không thấy $apk"
dich="$RA/$TEN-$(phien_ban "$CAY")-aarch64.apk"
mkdir -p "$RA"; cp "$apk" "$dich"
aapt="$ANDROID_HOME/build-tools/36.0.0/aapt"
"$aapt" dump badging "$dich" | grep -E "^(package|sdkVersion|targetSdkVersion|native-code)"
"$aapt" dump badging "$dich" | grep -q "native-code: 'arm64-v8a'" || loi "apk không phải arm64-v8a"
"$ANDROID_HOME/build-tools/36.0.0/apksigner" verify --print-certs "$dich" | grep -E 'SHA-256' 
sha256sum "$dich"
