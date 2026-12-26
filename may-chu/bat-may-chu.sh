#!/bin/bash
# Mở tường lửa cho mạng nội bộ, rồi trỏ RustDesk của máy này sang máy chủ riêng.
# Lỗi hoặc bị ngắt giữa chừng thì tự lùi. Lùi bằng tay: sudo bash lui-may-chu.sh
set -euo pipefail
T=$(dirname "$(readlink -f "$0")")
. "$T/chung.sh"
[ -s "$T/data/id_ed25519.pub" ] || { echo "Chưa có khoá máy chủ, chưa đổi gì. Chạy: bash $T/dung.sh"; exit 1; }
KHOA=$(cat "$T/data/id_ed25519.pub")
kiem() { python3 -I "$T/do_may_chu.py" "$DIA_CHI" "$KHOA" "$@"; }

echo "== 1/4 Kiểm trước khi đổi"
kiem || { echo "Máy chủ riêng chưa chạy đúng, chưa đổi gì. Chạy: bash $T/dung.sh"; exit 1; }
rustdesk_chay || { echo "RustDesk chưa chạy trong phiên của $CHU, chưa đổi gì."; exit 1; }
for cap in "key=$KHOA" "relay-server=$DIA_CHI" "custom-rendezvous-server=$DIA_CHI"; do
  cu=$(doc_tc "${cap%%=*}")
  if [ -n "$cu" ] && [ "$cu" != "${cap#*=}" ]; then echo "RustDesk đã có sẵn ${cap%%=*} khác, chưa đổi gì."; exit 1; fi
done

lui() {
  trap - ERR; trap '' INT TERM HUP; set +e   # đang lùi thì không để bị ngắt nữa
  echo; echo "LỖI: $1. Đang lùi lại, nhật ký: $NHAT_KY"
  bash "$T/lui-may-chu.sh" --giu-may-chu > "$NHAT_KY" 2>&1
  cat "$NHAT_KY"; exit 1
}
trap 'lui "lệnh ở dòng $LINENO"' ERR
trap 'lui "bị ngắt"' INT TERM HUP

echo "== 2/4 Mở cổng 21115-21117 cho $MANG"
ufw allow proto tcp from "$MANG" to any port 21115:21117 comment vietdesk
ufw allow proto udp from "$MANG" to any port 21116 comment vietdesk

echo "== 3/4 Trỏ RustDesk sang $DIA_CHI"
dat_tc key "$KHOA" || lui "không đặt được khoá"
dat_tc relay-server "$DIA_CHI" || lui "không đặt được máy chủ trung chuyển"
dat_tc custom-rendezvous-server "$DIA_CHI" || lui "không đặt được máy chủ"

echo "== 4/4 Chờ máy này lên máy chủ riêng (tối đa khoảng 1 phút)"
ma=$(rustdesk --get-id 2>/dev/null | tail -n 1)
[[ $ma =~ ^[A-Za-z0-9_-]{6,}$ ]] || lui "không đọc được ID"
for _ in $(seq 12); do
  if ra=$(kiem --id "$ma"); then
    trap - ERR INT TERM HUP
    echo "$ra"; echo; echo "XONG phía máy này. ID: $ma"
    echo "Còn lại: khai máy chủ $DIA_CHI trên từng máy dùng để điều khiển."; exit 0
  fi
  sleep 3
done
echo "$ra"; lui "RustDesk không lên máy chủ riêng"
