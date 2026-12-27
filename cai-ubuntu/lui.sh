#!/bin/bash
# Gỡ riêng VietDesk. RustDesk đang tắt thì bật lại, để máy còn đường điều khiển từ xa.
# Chạy: sudo bash vietdesk-cai/lui.sh
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "Cần chạy bằng sudo."; exit 1; }

# Chạy ở tiến trình riêng, đầu ra vào tệp: Ctrl-C hay đứt SSH không cắt ngang việc gỡ. Root chạy bản chép
# ở thư mục của root, vì tệp này có thể là của người dùng thường.
if [ "${1:-}" != --tach ]; then
  trap '' HUP INT TERM
  tam=$(mktemp -d); r=0
  install -m 600 "$0" "$tam/lui.sh"
  setsid -w bash "$tam/lui.sh" --tach > "$tam/log" 2>&1 </dev/null || r=$?
  cat "$tam/log" || true
  rm -rf "$tam"
  exit "$r"
fi

loi=0
truoc=$(systemctl show rustdesk -p MainPID --value)
if dpkg-query -W vietdesk >/dev/null 2>&1; then
  # --force-remove-reinstreq: gỡ được cả khi lần cài trước bị cắt ngang (mất điện, kill -9).
  if dpkg --force-remove-reinstreq -P vietdesk; then kq="Đã gỡ VietDesk."; else loi=1; kq="CHƯA gỡ được VietDesk, xem lỗi dpkg ở trên."; fi
else
  kq="VietDesk chưa cài, không có gì để gỡ."
fi
if pgrep -f '/vietdesk --(service|server|tray)' >/dev/null; then echo "CẢNH BÁO: còn tiến trình VietDesk, xem: pgrep -af vietdesk"; fi
# cai.sh truyền RD_TRUOC=0 khi RustDesk đã tắt từ trước lúc cài: cài hỏng thì để nguyên như vậy.
if [ "${RD_TRUOC:-}" != 0 ] && ! systemctl is-active -q rustdesk; then echo "RustDesk đang tắt, bật lại."; systemctl enable --now rustdesk || loi=1; fi
echo "$kq RustDesk: $(systemctl is-active rustdesk || true), PID $truoc -> $(systemctl show rustdesk -p MainPID --value)"
echo "Cấu hình VietDesk của người dùng, nếu có, còn ở ~/.config/vietdesk (giữ để cài lại vẫn cùng ID)."
exit "$loi"
