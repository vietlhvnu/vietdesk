#!/usr/bin/env bash
# Biến và hàm dùng chung. Nạp bằng `source`, không chạy trực tiếp.
# Phiên bản lấy từ .github/workflows/{bridge,flutter-build}.yml của RustDesk 1.5.5.
set -euo pipefail

RUST_VER=1.75
BRIDGE_FLUTTER=3.22.3                 # bridge.yml:31-36
BUILD_FLUTTER=3.24.5                  # flutter-build.yml:31-32
FRB_VER=1.80.1                        # bridge.yml:15
EXPAND_VER=1.0.95                     # bridge.yml:14
CARGO_NDK_VER=3.1.2                   # flutter-build.yml:24
NDK_PKG=28.2.13676358                 # = r28c, flutter-build.yml:73
VCPKG_COMMIT=9e593bb18ea69cc5095e012465dcd675a822ed0d  # flutter-build.yml:69
CMAKE_VER=4.3.0                       # flutter-build.yml:70

TC="${TC:-$HOME/vd-tc}"
TAI="$TC/tai"
WORKROOT="${WORKROOT:-$HOME/vd-work}"
JOBS="${JOBS:-8}"
FLUTTER_BRIDGE="$TC/flutter-$BRIDGE_FLUTTER"
FLUTTER_BUILD="$TC/flutter-$BUILD_FLUTTER"
export ANDROID_HOME="$TC/android-sdk" ANDROID_SDK_ROOT="$TC/android-sdk"
export ANDROID_NDK_HOME="$ANDROID_HOME/ndk/$NDK_PKG" ANDROID_NDK_ROOT="$ANDROID_HOME/ndk/$NDK_PKG"
export JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64
# Hai gốc vcpkg riêng: manifest mode gỡ triplet không thuộc kế hoạch khỏi install root dùng chung.
VCPKG_LINUX="$TC/vcpkg-linux"
VCPKG_ANDROID="$TC/vcpkg-android"
export VCPKG_DOWNLOADS="$TC/vcpkg-downloads"
export CARGO_BUILD_JOBS="$JOBS"
export CARGO_INCREMENTAL=0
# PATH sạch: không để công cụ Windows lọt vào từ interop.
export PATH="$TC/cmake-$CMAKE_VER/bin:$HOME/.cargo/bin:$JAVA_HOME/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
mkdir -p "$TAI" "$WORKROOT" "$VCPKG_DOWNLOADS"

noi() { echo "[$(date +%H:%M:%S)] $*"; }
loi() { echo "LỖI: $*" >&2; exit 1; }

# tai_ve <url> <tệp> <sha1|sha256> <mã>
tai_ve() {
  local url=$1 dich=$2 loai=$3 ma=$4
  if [ -f "$dich" ] && echo "$ma  $dich" | "${loai}sum" -c --status -; then return 0; fi
  noi "tải $url"
  timeout 2400 curl -fsSL --retry 3 --connect-timeout 30 --speed-limit 10240 --speed-time 120 -o "$dich.part" "$url"
  echo "$ma  $dich.part" | "${loai}sum" -c --status - || loi "sai $loai: $url"
  mv "$dich.part" "$dich"
}

# chuan_bi_cay <nguồn> <cây làm việc>: chép nguồn sang ổ Linux, giữ cache build. Không sửa nguồn.
chuan_bi_cay() {
  local nguon=$1 cay=$2
  [ -f "$nguon/Cargo.toml" ] || loi "$nguon không có Cargo.toml"
  [ -f "$nguon/libs/hbb_common/Cargo.toml" ] || loi "$nguon thiếu libs/hbb_common"
  mkdir -p "$cay"
  # Nguồn trên /mnt/* báo mọi tệp 0777: đặt lại quyền để gói cài không có tệp ai cũng ghi được.
  rsync -a --chmod=D755,F644 --delete --exclude=.git --exclude=/target --exclude=/flutter/build --exclude=.dart_tool \
    --exclude=/third_party/libdrmtap --exclude=/flutter/android/.gradle "$nguon/" "$cay/"
  # build.rs sinh src/version.rs ngay trong cây, rsync vừa xoá nó; cargo chỉ sinh lại khi build.rs mới hơn.
  [ -f "$cay/src/version.rs" ] || touch "$cay/build.rs"
  # Nguồn chép từ Windows có thể mang CRLF làm hỏng shell script.
  find "$cay" -path "$cay/target" -prune -o -name '*.sh' -type f -exec sed -i 's/\r$//' {} +
  find "$cay" -path "$cay/target" -prune -o -type f \( -name '*.sh' -o -name '*.py' -o -name gradlew -o -path "$cay/res/DEBIAN/*" \) -exec chmod 755 {} +
}

phien_ban() { sed -n 's/^version *= *"\(.*\)"/\1/p' "$1/Cargo.toml" | head -1; }

ap_bridge() { # <thư mục bridge> <cây làm việc>
  [ -f "$1/XONG" ] || loi "bridge chưa xong (thiếu $1/XONG)"
  rsync -a --chmod=D755,F644 --exclude=XONG --exclude=SHA256SUMS "$1/" "$2/"
}

# nap_bien <cây>: nguồn có option_env!("VIETDESK_MAY_CHU") thì bắt buộc nạp biến từ tệp $VIETDESK_BIEN.
# Không in giá trị ra log.
nap_bien() {
  local f=${VIETDESK_BIEN:-}
  unset VIETDESK_MAY_CHU VIETDESK_KHOA
  grep -rqsF 'option_env!("VIETDESK_MAY_CHU")' "$1/libs/hbb_common/src" "$1/src" || return 0
  if [ "${VIETDESK_CONG_KHAI:-0}" = 1 ]; then noi "bản công khai: không nhúng máy chủ và khoá"; return 0; fi
  [ -n "$f" ] && [ -f "$f" ] || loi "thiếu tệp biến build: đặt VIETDESK_BIEN=<tệp>, hoặc VIETDESK_CONG_KHAI=1"
  VIETDESK_MAY_CHU=$(sed -n 's/\r$//; s/^VIETDESK_MAY_CHU=//p' "$f" | tail -1)
  VIETDESK_KHOA=$(sed -n 's/\r$//; s/^VIETDESK_KHOA=//p' "$f" | tail -1)
  [ -n "$VIETDESK_MAY_CHU" ] && [ -n "$VIETDESK_KHOA" ] || loi "$f thiếu VIETDESK_MAY_CHU hoặc VIETDESK_KHOA"
  export VIETDESK_MAY_CHU VIETDESK_KHOA
  noi "đã nạp máy chủ và khoá từ tệp biến (không in)"
}

# Bản vá Flutter SDK 3.24.5 (flutter-build.yml:1614-1620). Áp một lần, có khoá.
va_flutter() { # <cây làm việc>
  local p="$1/.github/patches/flutter_3.24.4_dropdown_menu_enableFilter.diff"
  [ -f "$p" ] || loi "thiếu $p"
  ( flock -w 600 9 || loi "không lấy được khoá flutter"
    cd "$FLUTTER_BUILD"
    if git apply --reverse --check "$p" 2>/dev/null; then noi "flutter đã vá"; else git apply "$p"; noi "đã vá flutter"; fi
  ) 9>"$TC/.khoa-flutter"
}

# vcpkg_cai <gốc vcpkg> <cây làm việc> <triplet>
vcpkg_cai() {
  local goc=$1 cay=$2 triplet=$3
  noi "vcpkg install $triplet"
  if ! (cd "$cay" && VCPKG_ROOT="$goc" VCPKG_MAX_CONCURRENCY="${VCPKG_JOBS:-$JOBS}" VCPKG_BINARY_SOURCES="clear;files,$TC/vcpkg-bincache,readwrite" \
        timeout 7200 "$goc/vcpkg" install --triplet "$triplet" --x-install-root="$goc/installed"); then
    find "$goc/buildtrees" -name '*.log' -newer "$cay/vcpkg.json" -size +0 2>/dev/null | head -20
    loi "vcpkg $triplet"
  fi
}

# Chỉ một lượt build release (LTO) chạy tại một thời điểm để không hết RAM.
khoa_build() { flock -w 14400 "$TC/.khoa-build" "$@"; }
mkdir -p "$TC/vcpkg-bincache"
