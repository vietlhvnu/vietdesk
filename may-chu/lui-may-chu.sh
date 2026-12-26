#!/bin/bash
# Trả RustDesk của máy này về máy chủ mặc định, gỡ luật tường lửa, tắt hbbs + hbbr.
# Khoá và dữ liệu trong data/ được giữ lại. --giu-may-chu: không tắt hbbs + hbbr.
set -uo pipefail
T=$(dirname "$(readlink -f "$0")")
. "$T/chung.sh"
hong=0
rustdesk_chay || { echo "RustDesk không chạy trong phiên của $CHU nên có thể chưa xoá được tuỳ chọn."; hong=1; }
for k in custom-rendezvous-server relay-server key; do
  dat_tc "$k" "" || { echo "Chưa xoá được tuỳ chọn $k."; hong=1; }
done
ufw delete allow proto tcp from "$MANG" to any port 21115:21117 || hong=1
ufw delete allow proto udp from "$MANG" to any port 21116 || hong=1
if [ "${1:-}" != --giu-may-chu ]; then docker compose -f "$T/compose.yml" down || hong=1; fi
if [ "$hong" = 0 ]; then echo "Đã lùi: RustDesk dùng lại máy chủ mặc định."; else echo "Lùi CHƯA trọn, xem các dòng trên."; fi
exit $hong
