#!/bin/bash
# Kiểm VietDesk đã cài cạnh RustDesk. Không cần sudo, không in khoá hay mật khẩu. Exit 0 = đạt hết.
#   kiem.sh phien      chỉ in các phiên màn hình đang mở
#   kiem.sh du-phong   exit 0 nếu còn đường khác vào máy khi VietDesk hỏng, không thì in lý do
#   kiem.sh luc-cai    cai.sh và nang-cap.sh dùng: thêm mục RustDesk giữ nguyên như trước khi cài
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
rd_goi() { [ "$(dpkg-query -W -f '${db:Status-Status}' rustdesk 2>/dev/null)" = installed ]; }
# Tắt hẳn (systemctl disable) là chủ ý của chủ máy; bật sẵn mà không chạy là hỏng.
rd_tat() { rd_goi && ! systemctl is-enabled -q rustdesk 2>/dev/null && ! systemctl is-active -q rustdesk; }
du_phong() {
  if ! rd_tat; then
    systemctl is-active -q rustdesk || { echo "RustDesk đang không chạy. Bật lại: sudo systemctl start rustdesk. Không dùng nữa thì tắt hẳn: sudo systemctl disable --now rustdesk"; return 1; }
  elif ! systemctl is-active -q ssh.service ssh.socket; then
    echo "RustDesk đã tắt hẳn mà SSH cũng không chạy. Bật SSH: sudo systemctl enable --now ssh"; return 1
  fi
}
case "${1:-}" in phien) phien; exit 0 ;; du-phong) du_phong; exit ;; esac

hong=0
xet() { if [ "$2" = 0 ]; then echo "  ĐẠT   $1"; else echo "  HỎNG  $1"; hong=1; fi; }
echo "VietDesk"
[ "$(dpkg-query -W -f '${db:Status-Status} ${Version}' vietdesk 2>/dev/null)" = "installed 1.5.5" ]; xet "gói vietdesk 1.5.5" $?
# Dịch vụ chạy bằng root nạp các tệp này: thuộc người khác là người đó chiếm được quyền root.
! dpkg -L vietdesk 2>/dev/null | xargs -d '\n' stat -c '%u' 2>/dev/null | grep -qv '^0$'; xet "mọi tệp của gói thuộc root" $?
systemctl is-active -q vietdesk; xet "dịch vụ đang chạy" $?
systemctl is-enabled -q vietdesk; xet "dịch vụ tự bật khi khởi động" $?
pgrep -u "$NGUOI" -f 'vietdesk --server' >/dev/null; xet "máy chủ chạy trong phiên của $NGUOI" $?
ss -xlH src /tmp/VietDesk-service/ipc_drm | grep -q .; xet "kênh chụp DRM đã mở" $?
python3 -I - "$NHA/.config/vietdesk/VietDesk.toml" 2>/dev/null <<'PY'
import sys, tomllib
sys.exit(0 if tomllib.load(open(sys.argv[1], "rb")).get("key_confirmed") is True else 1)
PY
xet "đã đăng ký khoá với máy chủ riêng" $?
echo "RustDesk và phiên của anh"
if rd_tat; then
  echo "  BỎ QUA RustDesk: đã tắt hẳn (bật lại: sudo systemctl enable --now rustdesk)"
  du_phong; xet "còn SSH làm đường vào dự phòng" $?
else
  rd_goi; xet "gói rustdesk còn nguyên" $?
  systemctl is-active -q rustdesk; xet "dịch vụ RustDesk đang chạy" $?
  pgrep -u "$NGUOI" -f 'rustdesk --server' >/dev/null; xet "RustDesk chạy trong phiên của $NGUOI" $?
fi
# Chỉ xét trong lúc cài: xong rồi thì chủ máy tắt, bật RustDesk lúc nào cũng được.
if [ "${1:-}" = luc-cai ]; then
  [ "$(systemctl show rustdesk -p MainPID --value)" = "$(cat "$D/rustdesk-truoc.txt")" ]; xet "RustDesk giữ nguyên như trước khi cài" $?
fi
# Số phiên chỉ so được trong cùng một lần khởi động máy.
if [ -s "$D/khoi-dong-truoc.txt" ] && [ "$(cat /proc/sys/kernel/random/boot_id)" != "$(cat "$D/khoi-dong-truoc.txt")" ]; then
  echo "  BỎ QUA so phiên màn hình: máy đã khởi động lại từ lúc cài"
elif [ -s "$D/phien-truoc.txt" ]; then
  nay=$(phien); [ "$nay" = "$(cat "$D/phien-truoc.txt")" ]; m=$?
  xet "phiên màn hình y như trước (${nay//$'\n'/ })" $m
fi
! ss -ltnH '( sport = :3389 )' | grep -q .; xet "cổng 3389 vẫn đóng" $?
exit $hong
