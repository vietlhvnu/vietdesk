#!/usr/bin/env bash
# Sinh tệp flutter_rust_bridge (bridge.yml:90-135). Cách dùng: sinh-bridge.sh <thư mục nguồn> <thư mục ra> [tên]
source "$(dirname "$(readlink -f "$0")")/chung.sh"
[ $# -ge 2 ] || loi "cách dùng: $0 <nguồn> <ra> [tên]"
NGUON=$(readlink -f "$1"); RA=$(readlink -m "$2"); TEN=${3:-$(basename "$NGUON")}
CAY="$WORKROOT/$TEN-bridge"
TEP=(src/bridge_generated.rs src/bridge_generated.io.rs flutter/lib/generated_bridge.dart
  flutter/lib/generated_bridge.freezed.dart flutter/macos/Runner/bridge_generated.h flutter/ios/Runner/bridge_generated.h)

mkdir -p "$RA"; rm -f "$RA/XONG"
export PATH="$FLUTTER_BRIDGE/bin:$PATH" PUB_CACHE="$TC/pub-bridge"

cargo expand --version 2>/dev/null | grep -q " $EXPAND_VER\$" ||
  timeout 3600 cargo install cargo-expand --version "$EXPAND_VER" --locked
flutter_rust_bridge_codegen --version 2>/dev/null | grep -q " $FRB_VER\$" ||
  timeout 3600 cargo install flutter_rust_bridge_codegen --version "$FRB_VER" --features uuid --locked

chuan_bi_cay "$NGUON" "$CAY"
cd "$CAY"
sed -i 's/extended_text: 14.0.0/extended_text: 13.0.0/g' flutter/pubspec.yaml
git apply .github/patches/flutter_3.22_bridge_pubspec.lock.diff
(cd flutter && timeout 1200 flutter pub get --enforce-lockfile)
timeout 3600 flutter_rust_bridge_codegen --rust-input ./src/flutter_ffi.rs \
  --dart-output ./flutter/lib/generated_bridge.dart --c-output ./flutter/macos/Runner/bridge_generated.h
cp ./flutter/macos/Runner/bridge_generated.h ./flutter/ios/Runner/bridge_generated.h

for f in "${TEP[@]}"; do
  [ -s "$f" ] || loi "thiếu $f"
  mkdir -p "$RA/$(dirname "$f")"; cp -p "$f" "$RA/$f"
done
(cd "$RA" && sha256sum "${TEP[@]}" > SHA256SUMS && sha256sum -c --quiet SHA256SUMS)
date -Is > "$RA/XONG"
noi "bridge xong: $RA"
