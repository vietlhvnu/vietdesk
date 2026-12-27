#!/usr/bin/env bash
# Unit test phần VietDesk thêm: hbb_common, và phần chụp màn hình Linux nếu có <bridge>.
# Cách dùng: kiem-thu.sh <thư mục nguồn> [tên] [bridge]
source "$(dirname "$(readlink -f "$0")")/chung.sh"
[ $# -ge 1 ] || loi "cách dùng: $0 <nguồn> [tên] [bridge]"
NGUON=$(readlink -f "$1"); TEN=${2:-$(basename "$NGUON")}; BRIDGE=${3:-}
CAY="$WORKROOT/$TEN-test"
export VCPKG_ROOT="$VCPKG_LINUX" CARGO_TARGET_DIR="$WORKROOT/$TEN-test-target" CARGO_INCREMENTAL=1
chuan_bi_cay "$NGUON" "$CAY"
[ -z "$BRIDGE" ] || ap_bridge "$(readlink -f "$BRIDGE")" "$CAY"
cd "$CAY"

# thu <tên log> <tham số của cargo test...>
thu() {
  local log="$WORKROOT/$TEN-test-$1.log"; shift
  noi "cargo test $*"
  timeout 3600 cargo test --locked --lib "$@" 2>&1 | tee "$log"
  grep -Eq '^test result: ok\. [1-9][0-9]* passed' "$log" || loi "không có test nào chạy đạt: $*"
}
thu hbb_common -p hbb_common vietdesk_tests
if [ -n "$BRIDGE" ]; then
  thu scrap -p scrap --features wayland,drm,hwcodec -- drm
  thu app --features hwcodec,flutter,unix-file-copy-paste,drm,drm-wake -- drm
fi
noi "đạt"
