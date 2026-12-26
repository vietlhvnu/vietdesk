#!/usr/bin/env bash
# Cài toolchain vào $HOME/vd-tc (chạy lại được). Cách dùng: cai-cong-cu.sh [apt|rust|flutter|android|vcpkg|all]
source "$(dirname "$(readlink -f "$0")")/chung.sh"

GOI_APT=(autoconf automake autopoint build-essential ca-certificates clang cmake curl file g++ g++-multilib gcc
  gcc-multilib git libasound2-dev libayatana-appindicator3-dev libc6-dev libclang-dev libdrm-dev libegl1-mesa-dev
  libgles2-mesa-dev libgstreamer-plugins-base1.0-dev libgstreamer1.0-dev libgtk-3-dev libpulse-dev libssl-dev
  libtool libunwind-dev libva-dev libxcb-randr0-dev libxcb-shape0-dev libxcb-xfixes0-dev libxdo-dev libxfixes-dev
  liblzma-dev llvm-dev meson nasm ninja-build openjdk-17-jdk-headless pkg-config python3 rsync tree unzip wget
  xz-utils zip)

cai_apt() {
  local thieu=()
  for g in "${GOI_APT[@]}"; do
    dpkg-query -W -f='${Status}' "$g" 2>/dev/null | grep -q 'install ok installed' || thieu+=("$g")
  done
  [ ${#thieu[@]} -eq 0 ] && { noi "apt: đủ gói"; return; }
  noi "apt cài ${#thieu[@]} gói"
  sudo timeout 900 apt-get -o DPkg::Lock::Timeout=300 update -q
  sudo DEBIAN_FRONTEND=noninteractive timeout 2400 apt-get -o DPkg::Lock::Timeout=300 install -y -q "${thieu[@]}"
}

cai_rust() {
  if ! command -v rustup >/dev/null; then
    local u=https://static.rust-lang.org/rustup/dist/x86_64-unknown-linux-gnu/rustup-init
    local ma; ma=$(timeout 60 curl -fsSL "$u.sha256" | awk '{print $1}')
    tai_ve "$u" "$TAI/rustup-init" sha256 "$ma"
    chmod +x "$TAI/rustup-init"
    timeout 900 "$TAI/rustup-init" -y --profile minimal --default-toolchain "$RUST_VER" --no-modify-path
  fi
  timeout 900 rustup toolchain install "$RUST_VER" --profile minimal -c rustfmt -t aarch64-linux-android
  rustup default "$RUST_VER"
}

cai_flutter_mot() { # <phiên bản> <sha256 trong releases_linux.json>
  local v=$1 dich="$TC/flutter-$1"
  [ -f "$dich/.xong" ] && { noi "flutter $v đã có"; return; }
  local tep="$TAI/flutter_linux_$v-stable.tar.xz"
  tai_ve "https://storage.googleapis.com/flutter_infra_release/releases/stable/linux/flutter_linux_$v-stable.tar.xz" "$tep" sha256 "$2"
  mkdir -p "$TC/giai-$v"
  tar -xJf "$tep" -C "$TC/giai-$v"
  [ ! -e "$dich" ] || mv "$dich" "$dich.hong.$$"
  mv "$TC/giai-$v/flutter" "$dich"
  rmdir "$TC/giai-$v"
  git config --global --add safe.directory "$dich"
  "$dich/bin/flutter" config --no-analytics >/dev/null
  timeout 900 "$dich/bin/flutter" --version
  touch "$dich/.xong"
}

cai_flutter() {
  cai_flutter_mot "$BRIDGE_FLUTTER" 9c5f70ba118b9163552144901a2efd91d40b22a68a04e67271d6a5ad936e8368 &
  local p=$!
  cai_flutter_mot "$BUILD_FLUTTER" a7c82f551a9eae018e078f6bb186171e5a77920d35a3d75a61d9a593d0a9e4ae
  wait "$p"
}

cai_android() {
  local sm="$ANDROID_HOME/cmdline-tools/19.0/bin/sdkmanager"
  if [ ! -x "$sm" ]; then
    # sha1 theo https://dl.google.com/android/repository/repository2-1.xml (cmdline-tools;19.0)
    tai_ve https://dl.google.com/android/repository/commandlinetools-linux-13114758_latest.zip \
      "$TAI/cmdline-tools.zip" sha1 5fdcc763663eefb86a5b8879697aa6088b041e70
    mkdir -p "$ANDROID_HOME/cmdline-tools"
    unzip -qo "$TAI/cmdline-tools.zip" -d "$ANDROID_HOME/cmdline-tools/tam"
    mv "$ANDROID_HOME/cmdline-tools/tam/cmdline-tools" "$ANDROID_HOME/cmdline-tools/19.0"
    rmdir "$ANDROID_HOME/cmdline-tools/tam"
  fi
  yes | timeout 600 "$sm" --sdk_root="$ANDROID_HOME" --licenses >/dev/null || true
  timeout 3600 "$sm" --sdk_root="$ANDROID_HOME" "platform-tools" "platforms;android-36" \
    "build-tools;35.0.0" "build-tools;36.0.0" "ndk;$NDK_PKG" </dev/null | tr '\r' '\n' | grep -v '%' || true
  [ -x "$ANDROID_NDK_HOME/ndk-build" ] || loi "NDK chưa cài được"
  grep Pkg.Revision "$ANDROID_NDK_HOME/source.properties"
}

cai_vcpkg_mot() { # <thư mục>
  local d=$1
  if [ ! -d "$d/.git" ]; then
    timeout 1800 git clone -q https://github.com/microsoft/vcpkg.git "$d"
  fi
  git -C "$d" checkout -q "$VCPKG_COMMIT"
  [ "$(git -C "$d" rev-parse HEAD)" = "$VCPKG_COMMIT" ] || loi "vcpkg sai commit"
  [ -x "$d/vcpkg" ] || timeout 900 "$d/bootstrap-vcpkg.sh" -disableMetrics
}

cai_vcpkg() {
  if [ ! -x "$TC/cmake-$CMAKE_VER/bin/cmake" ]; then
    local ten="cmake-$CMAKE_VER-linux-x86_64"
    # sha256 theo cmake-4.3.0-SHA-256.txt của Kitware
    tai_ve "https://github.com/Kitware/CMake/releases/download/v$CMAKE_VER/$ten.tar.gz" "$TAI/$ten.tar.gz" sha256 \
      201bdabe17a54e017f119cffa247648e9c44327e52473c2cc60a88fded94652a
    mkdir -p "$TC/cmake-$CMAKE_VER"
    tar -xzf "$TAI/$ten.tar.gz" -C "$TC/cmake-$CMAKE_VER" --strip-components=1
  fi
  cai_vcpkg_mot "$VCPKG_LINUX"
  cai_vcpkg_mot "$VCPKG_ANDROID"
}

case "${1:-all}" in
  apt) cai_apt ;;
  rust) cai_rust ;;
  flutter) cai_flutter ;;
  android) cai_android ;;
  vcpkg) cai_vcpkg ;;
  all)
    cai_apt
    declare -A pid
    for p in rust flutter android vcpkg; do "cai_$p" >"$TC/cai-$p.log" 2>&1 & pid[$p]=$!; done
    hong=0
    for p in "${!pid[@]}"; do
      if wait "${pid[$p]}"; then noi "$p: xong"; else noi "$p: HỎNG, xem $TC/cai-$p.log"; hong=1; fi
    done
    [ $hong -eq 0 ] ;;
  *) loi "tham số lạ: $1" ;;
esac
noi "cai-cong-cu ${1:-all}: xong"
