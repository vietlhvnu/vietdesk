#!/bin/bash
# Thay gói VietDesk đang cài. Giữ nguyên ID, mật khẩu, cấu hình; không đụng RustDesk.
#   sudo bash vietdesk-cai/nang-cap.sh       lên bản vá quyền thư mục; không chạy ổn định thì tự quay về bản cũ
#   sudo bash vietdesk-cai/nang-cap.sh cu    quay về bản cũ, tức bản I420 cài trước đó
set -euo pipefail
[ "$(id -u)" = 0 ] && [ "${SUDO_UID:-0}" != 0 ] || { echo "Cần chạy bằng sudo từ tài khoản thường."; exit 1; }
# Thư mục này là của người dùng thường. Root chỉ chạy bản chép ở thư mục của root, để không ai đổi được mã
# giữa chừng; kiem.sh và mọi lần ghi vào thư mục này thì chạy bằng chính người dùng đó.
if [ "${1:-}" != --tu ]; then
  D=$(dirname "$(readlink -f "$0")")
  tam=$(mktemp -d /tmp/vietdesk-cai.XXXXXX); trap 'rm -rf "$tam"' EXIT
  install -m 600 "$D/nang-cap.sh" "$tam/"
  exec bash "$tam/nang-cap.sh" --tu "$D" "$@"
fi
tam=${0%/*}; D=$2; shift 2
[[ $tam == /tmp/vietdesk-cai.* ]] || { echo "--tu chỉ để script tự gọi."; exit 1; }

MOI=vietdesk-1.5.5-va-quyen.deb; SHA_MOI=143b6c02afeee905179abb8968f69572cf70a91b4d136d0fd3e0988799ab9213
CU=vietdesk-1.5.5-i420.deb; SHA_CU=85134399e17530c24880542818e2b4d2849c42d24038bb6587b40537fed5d511
HAN=${HAN:-60}; NHAT_KY=/var/log/vietdesk-nang-cap.log

noi() { printf '\n== %s\n' "$*"; }
NGUOI=$SUDO_USER # không hỏi chủ của $D: người dùng tráo được thư mục đó
kiem() { runuser -u "$NGUOI" -- bash "$D/kiem.sh" "$@"; }
ghi() { runuser -u "$NGUOI" -- tee "$D/$1" >/dev/null; }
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
    if kiem luc-cai >/dev/null; then on=$((on + 1)); else on=0; fi
    [ "$on" -lt 5 ] || return 0
    sleep 1
  done
  kiem luc-cai || true
  return 1
}

# Chạy ở tiến trình riêng (gọi bằng setsid ở dưới), đầu ra vào nhật ký: Ctrl-C hay đứt SSH không cắt ngang dpkg,
# và việc quay về bản cũ vẫn xảy ra.
if [ "${1:-}" = --thay ]; then
  date '+%F %T'
  if cai "$tam/dich.deb"; then exit 0; fi
  [ -f "$tam/lui.deb" ] || { echo "Bản cũ chưa chạy ổn định. $(tinh_trang)"; exit 1; }
  echo "Bản mới không chạy ổn định: cài lại bản cũ."
  if cai "$tam/lui.deb"; then echo "Đã về bản cũ, đang chạy bình thường."; else echo "Bản cũ cũng chưa chạy ổn định. $(tinh_trang)"; fi
  exit 1
fi

trap 'rm -rf "$tam"' EXIT
noi "1/3 Kiểm gói"
case "${1:-}" in
  "") dich=$MOI; bam=$SHA_MOI; ten="bản mới (vá quyền)" ;;
  cu) dich=$CU; bam=$SHA_CU; ten="bản cũ (I420)" ;;
  *) echo "Không hiểu '$1'. Để trống là lên bản mới, 'cu' là về bản cũ."; exit 1 ;;
esac
dpkg-query -W vietdesk >/dev/null 2>&1 || { echo "Máy này chưa cài VietDesk, dùng cai.sh."; exit 1; }
kiem du-phong || { echo "Chưa đổi gì."; exit 1; }
# Dừng dịch vụ là giết mọi tiến trình trong cgroup của nó, kể cả script này nếu gọi từ đó.
! grep -q 'vietdesk\.service' /proc/self/cgroup || { echo "Đây là Terminal của chính VietDesk, thay gói sẽ tắt nó giữa chừng. Chưa đổi gì: chạy lại qua SSH hoặc RustDesk."; exit 1; }
# Gói đầu tiên để thư mục cho người dùng thường ghi được: tệp lạ nằm sẵn ở đó sẽ được dịch vụ root nạp.
khac=$(LC_ALL=C comm -3 <(dpkg -L vietdesk | grep -E '^/usr/(share|lib)/vietdesk(/|$)' | LC_ALL=C sort) \
  <(find /usr/share/vietdesk /usr/lib/vietdesk ! -name '*.dpkg-new' ! -name '*.dpkg-tmp' | LC_ALL=C sort))
[ -z "$khac" ] || { printf 'Thư mục của VietDesk khác với gói đã cài, chưa đổi gì:\n%s\n' "$khac"; exit 1; }
# Chép vào thư mục của root rồi mới kiểm băm, để gói không bị đổi giữa lúc kiểm và lúc cài.
install -m 600 "$D/$dich" "$tam/dich.deb"
echo "$bam  $tam/dich.deb" | sha256sum -c --quiet
if [ "$dich" = "$MOI" ]; then
  install -m 600 "$D/$CU" "$tam/lui.deb"
  echo "$SHA_CU  $tam/lui.deb" | sha256sum -c --quiet
fi
systemctl show rustdesk -p MainPID --value | ghi rustdesk-truoc.txt
kiem phien | ghi phien-truoc.txt
ghi khoi-dong-truoc.txt < /proc/sys/kernel/random/boot_id
if [ "$dich" = "$MOI" ]; then
  # Mục hỏng sẵn sẽ bị tính cho bản mới. Riêng quyền sở hữu tệp thì gói đầu tiên vốn sai, bản mới sửa.
  hong=$(kiem luc-cai | grep HỎNG | grep -v 'thuộc root' || true)
  [ -z "$hong" ] || { printf 'Máy đang có mục HỎNG từ trước, chưa đổi gói. Sửa xong rồi chạy lại:\n%s\n' "$hong"; exit 1; }
fi
echo "Gói đúng: $ten."

noi "2/3 Thay gói, khoảng 15 giây (lâu hơn nếu máy đang cập nhật phần mềm khác). Cửa sổ VietDesk sẽ rớt rồi tự nối lại, đừng đóng nó."
trap '' HUP INT TERM
r=0; setsid -w bash "$0" --tu "$D" --thay > "$NHAT_KY" 2>&1 </dev/null || r=$?
if [ "$r" != 0 ]; then cat "$NHAT_KY"; exit 1; fi

noi "3/3 Kiểm lại"
kiem luc-cai
echo; echo "Xong: đang dùng $ten. Nhật ký: $NHAT_KY"
[ "$dich" != "$MOI" ] || echo "Xem lại hình trong cửa sổ VietDesk. Không ổn thì về bản cũ: sudo bash $D/nang-cap.sh cu"
