#!/usr/bin/env bash
# Unit test phần VietDesk thêm trong hbb_common. Cách dùng: kiem-thu.sh <thư mục nguồn> [tên]
source "$(dirname "$(readlink -f "$0")")/chung.sh"
[ $# -ge 1 ] || loi "cách dùng: $0 <nguồn> [tên]"
NGUON=$(readlink -f "$1"); TEN=${2:-$(basename "$NGUON")}
CAY="$WORKROOT/$TEN-test"
export VCPKG_ROOT="$VCPKG_LINUX" CARGO_TARGET_DIR="$WORKROOT/$TEN-test-target"
chuan_bi_cay "$NGUON" "$CAY"
cd "$CAY"
log="$WORKROOT/$TEN-test.log"
timeout 3600 cargo test --locked -p hbb_common --lib vietdesk_tests 2>&1 | tee "$log"
grep -Eq '^test result: ok\. [1-9][0-9]* passed' "$log" || loi "không có test nào chạy đạt"
