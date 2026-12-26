#!/usr/bin/env bash
# Build .deb x86_64 (flutter-build.yml:2086-2317). Cách dùng: build-deb.sh <nguồn> <bridge> <ra> [tên]
source "$(dirname "$(readlink -f "$0")")/chung.sh"
[ $# -ge 3 ] || loi "cách dùng: $0 <nguồn> <bridge> <ra> [tên]"
NGUON=$(readlink -f "$1"); BRIDGE=$(readlink -f "$2"); RA=$(readlink -m "$3"); TEN=${4:-$(basename "$NGUON")}
CAY="$WORKROOT/$TEN-deb"
export PATH="$FLUTTER_BUILD/bin:$PATH" PUB_CACHE="$TC/pub-build" VCPKG_ROOT="$VCPKG_LINUX"

chuan_bi_cay "$NGUON" "$CAY"
ap_bridge "$BRIDGE" "$CAY"
va_flutter "$CAY"
nap_bien "$CAY"
cd "$CAY"
sed -i 's/\["cdylib", "staticlib", "rlib"\]/["cdylib"]/g' Cargo.toml   # flutter-build.yml:2086
vcpkg_cai "$VCPKG_ROOT" "$CAY" x64-linux

noi "cargo build (chờ khoá LTO)"
khoa_build timeout 10800 cargo build --locked --lib --features hwcodec,flutter,unix-file-copy-paste,drm,drm-wake --release

(cd flutter && timeout 1200 flutter pub get --enforce-lockfile)
rm -f ./*.deb
export DEB_ARCH=amd64
khoa_build timeout 7200 python3 ./build.py --flutter --skip-cargo
shopt -s nullglob; debs=(./*.deb)
[ ${#debs[@]} -eq 1 ] || loi "mong đợi đúng 1 .deb, thấy ${#debs[@]}"
dich="$RA/$(basename "${debs[0]}" .deb)-x86_64.deb"
mkdir -p "$RA"; cp "${debs[0]}" "$dich"
dpkg-deb -I "$dich"
[ "$(dpkg-deb -f "$dich" Version)" = "$(phien_ban "$CAY")" ] || loi "sai version trong deb"
sha256sum "$dich"
