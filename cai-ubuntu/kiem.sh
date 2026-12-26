#!/bin/bash
# Kiểm VietDesk đã cài cạnh RustDesk. Không cần sudo, không in khoá hay mật khẩu. Exit 0 = đạt hết.
#   kiem.sh phien   chỉ in các phiên màn hình đang mở
D=$(dirname "$(readlink -f "$0")")
NGUOI=$(stat -c %U "$D")
NHA=$(getent passwd "$NGUOI" | cut -d: -f6)
phien() {
  loginctl list-sessions --no-legend | awk '{print $1}' | while read -r s; do
    t=$(loginctl show-session "$s" -p Type --value 2>/dev/null)
    c=$(loginctl show-session "$s" -p Class --value 2>/dev/null)
    n=$(loginctl show-session "$s" -p Name --value 2>/dev/null)
    if [ "$c" = user ] && { [ "$t" = wayland ] || [ "$t" = x11 ]; }; then echo "$s:$n:$t"; fi
  done | sort
}
if [ "${1:-}" = phien ]; then phien; exit 0; fi

hong=0
xet() { if [ "$2" = 0 ]; then echo "  ĐẠT   $1"; else echo "  HỎNG  $1"; hong=1; fi; }
echo "VietDesk"
[ "$(dpkg-query -W -f '${db:Status-Status} ${Version}' vietdesk 2>/dev/null)" = "installed 1.5.5" ]; xet "gói vietdesk 1.5.5" $?
systemctl is-active -q vietdesk; xet "dịch vụ đang chạy" $?
systemctl is-enabled -q vietdesk; xet "dịch vụ tự bật khi khởi động" $?
pgrep -u "$NGUOI" -f 'vietdesk --server' >/dev/null; xet "máy chủ chạy trong phiên của $NGUOI" $?
[ -S /tmp/VietDesk-service/ipc_drm ]; xet "kênh chụp DRM đã mở" $?
python3 -I - "$NHA/.config/vietdesk/VietDesk.toml" 2>/dev/null <<'PY'
import sys, tomllib
sys.exit(0 if tomllib.load(open(sys.argv[1], "rb")).get("key_confirmed") is True else 1)
PY
xet "đã đăng ký khoá với máy chủ riêng" $?
echo "RustDesk và phiên của anh"
[ "$(dpkg-query -W -f '${db:Status-Status}' rustdesk 2>/dev/null)" = installed ]; xet "gói rustdesk còn nguyên" $?
systemctl is-active -q rustdesk; xet "dịch vụ RustDesk đang chạy" $?
pgrep -u "$NGUOI" -f 'rustdesk --server' >/dev/null; xet "RustDesk chạy trong phiên của $NGUOI" $?
# PID và số phiên chỉ so được trong cùng một lần khởi động máy.
cung=1
if [ -s "$D/khoi-dong-truoc.txt" ] && [ "$(cat /proc/sys/kernel/random/boot_id)" != "$(cat "$D/khoi-dong-truoc.txt")" ]; then
  cung=0; echo "  BỎ QUA so PID và phiên: máy đã khởi động lại từ lúc cài"
fi
if [ "$cung" = 1 ] && [ -s "$D/rustdesk-truoc.txt" ]; then
  [ "$(systemctl show rustdesk -p MainPID --value)" = "$(cat "$D/rustdesk-truoc.txt")" ]; xet "RustDesk không bị khởi động lại" $?
fi
if [ "$cung" = 1 ] && [ -s "$D/phien-truoc.txt" ]; then
  nay=$(phien); [ "$nay" = "$(cat "$D/phien-truoc.txt")" ]; m=$?
  xet "phiên màn hình y như trước (${nay//$'\n'/ })" $m
fi
! ss -ltnH '( sport = :3389 )' | grep -q .; xet "cổng 3389 vẫn đóng" $?
exit $hong
