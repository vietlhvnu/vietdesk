#!/bin/bash
# Thay gói VietDesk đang cài. Giữ nguyên ID, mật khẩu, cấu hình; không đụng RustDesk.
#   sudo bash vietdesk-cai/nang-cap.sh       lên bản I420 (card đồ hoạ tự đổi màu); không chạy ổn định thì tự quay về bản cũ
#   sudo bash vietdesk-cai/nang-cap.sh cu    quay về bản cũ, tức bản giảm trễ cài trước đó
set -euo pipefail
D=$(dirname "$(readlink -f "$0")")
MOI=vietdesk-1.5.5-i420.deb; SHA_MOI=85134399e17530c24880542818e2b4d2849c42d24038bb6587b40537fed5d511
CU=vietdesk-1.5.5-giam-tre.deb; SHA_CU=acc051c8490188a0b3567c75185356f8e17498fad7fb6915d74ed43204741d01
HAN=${HAN:-60}; NHAT_KY=/var/log/vietdesk-nang-cap.log

noi() { printf '\n== %s\n' "$*"; }
[ "$(id -u)" = 0 ] || { echo "Cần chạy bằng sudo."; exit 1; }
NGUOI=$(stat -c %U "$D")
kiem() { runuser -u "$NGUOI" -- bash "$D/kiem.sh" luc-cai; }
tinh_trang() {
  echo "VietDesk: gói $(dpkg-query -W -f '${db:Status-Status}' vietdesk 2>/dev/null || true), dịch vụ $(systemctl is-active vietdesk || true). RustDesk: $(systemctl is-active rustdesk || true)."
}

# Gói đầu tiên (x86_64.deb) để tệp thuộc người dùng thường, trong khi dịch vụ chạy bằng root nạp các tệp đó.
ve_root() {
  { dpkg -L vietdesk | xargs -d '\n' stat -c '%u %n' 2>/dev/null || true; } | sed -n 's/^[1-9][0-9]* //p' | xargs -rd '\n' chown -h root:root
}

cai() { # cài gói $1, chờ kiem.sh đạt 5 giây liền
  local r on=0 het
  for _ in $(seq 60); do # mã 2: apt đang giữ khoá của dpkg, thử lại tới 5 phút
    r=0; dpkg -i "$1" || r=$?
    [ "$r" = 2 ] || break
    sleep 5
  done
  [ "$r" = 0 ] && ve_root || return 1
  het=$((SECONDS + HAN))
  while [ "$SECONDS" -lt "$het" ]; do
    if kiem >/dev/null; then on=$((on + 1)); else on=0; fi
    [ "$on" -lt 5 ] || return 0
    sleep 1
  done
  kiem || true
  return 1
}

# Chạy ở tiến trình riêng (gọi bằng setsid ở dưới), đầu ra vào nhật ký: Ctrl-C hay đứt SSH không cắt ngang dpkg,
# và việc quay về bản cũ vẫn xảy ra.
if [ "${1:-}" = --thay ]; then
  date '+%F %T'
  if cai "$2/dich.deb"; then exit 0; fi
  [ -f "$2/lui.deb" ] || { echo "Bản cũ chưa chạy ổn định. $(tinh_trang)"; exit 1; }
  echo "Bản mới không chạy ổn định: cài lại bản cũ."
  if cai "$2/lui.deb"; then echo "Đã về bản cũ, đang chạy bình thường."; else echo "Bản cũ cũng chưa chạy ổn định. $(tinh_trang)"; fi
  exit 1
fi

noi "1/3 Kiểm gói"
case "${1:-}" in
  "") dich=$MOI; bam=$SHA_MOI; ten="bản mới (I420)" ;;
  cu) dich=$CU; bam=$SHA_CU; ten="bản cũ (giảm trễ)" ;;
  *) echo "Không hiểu '$1'. Để trống là lên bản mới, 'cu' là về bản cũ."; exit 1 ;;
esac
dpkg-query -W vietdesk >/dev/null 2>&1 || { echo "Máy này chưa cài VietDesk, dùng cai.sh."; exit 1; }
bash "$D/kiem.sh" du-phong || { echo "Chưa đổi gì."; exit 1; }
# Dừng dịch vụ là giết mọi tiến trình trong cgroup của nó, kể cả script này nếu gọi từ đó.
! grep -q 'vietdesk\.service' /proc/self/cgroup || { echo "Đây là Terminal của chính VietDesk, thay gói sẽ tắt nó giữa chừng. Chưa đổi gì: chạy lại qua SSH hoặc RustDesk."; exit 1; }
# Gói đầu tiên để thư mục cho người dùng thường ghi được: tệp lạ nằm sẵn ở đó sẽ được dịch vụ root nạp.
khac=$(LC_ALL=C comm -3 <(dpkg -L vietdesk | grep -E '^/usr/(share|lib)/vietdesk(/|$)' | LC_ALL=C sort) \
  <(find /usr/share/vietdesk /usr/lib/vietdesk ! -name '*.dpkg-new' ! -name '*.dpkg-tmp' | LC_ALL=C sort))
[ -z "$khac" ] || { printf 'Thư mục của VietDesk khác với gói đã cài, chưa đổi gì:\n%s\n' "$khac"; exit 1; }
tam=$(mktemp -d); trap 'rm -rf "$tam"' EXIT
# Chép vào thư mục của root rồi mới kiểm băm, để gói không bị đổi giữa lúc kiểm và lúc cài.
install -m 600 "$D/$dich" "$tam/dich.deb"
echo "$bam  $tam/dich.deb" | sha256sum -c --quiet
if [ "$dich" = "$MOI" ]; then
  install -m 600 "$D/$CU" "$tam/lui.deb"
  echo "$SHA_CU  $tam/lui.deb" | sha256sum -c --quiet
fi
systemctl show rustdesk -p MainPID --value > "$tam/rustdesk-truoc.txt"
bash "$D/kiem.sh" phien > "$tam/phien-truoc.txt"
cat /proc/sys/kernel/random/boot_id > "$tam/khoi-dong-truoc.txt"
install -o "$NGUOI" -m 644 "$tam"/*-truoc.txt "$D/"
if [ "$dich" = "$MOI" ]; then
  # Mục hỏng sẵn sẽ bị tính cho bản mới. Riêng quyền sở hữu tệp thì gói đầu tiên vốn sai, bản mới sửa.
  hong=$(kiem | grep HỎNG | grep -v 'thuộc root' || true)
  [ -z "$hong" ] || { printf 'Máy đang có mục HỎNG từ trước, chưa đổi gói. Sửa xong rồi chạy lại:\n%s\n' "$hong"; exit 1; }
fi
echo "Gói đúng: $ten."

noi "2/3 Thay gói, khoảng 15 giây (lâu hơn nếu máy đang cập nhật phần mềm khác). Cửa sổ VietDesk sẽ rớt rồi tự nối lại, đừng đóng nó."
trap '' HUP INT TERM
r=0; setsid -w bash "$D/nang-cap.sh" --thay "$tam" > "$NHAT_KY" 2>&1 </dev/null || r=$?
if [ "$r" != 0 ]; then cat "$NHAT_KY"; exit 1; fi

noi "3/3 Kiểm lại"
kiem
echo; echo "Xong: đang dùng $ten. Nhật ký: $NHAT_KY"
[ "$dich" != "$MOI" ] || echo "Xem lại hình trong cửa sổ VietDesk. Không ổn thì về bản cũ: sudo bash $D/nang-cap.sh cu"
