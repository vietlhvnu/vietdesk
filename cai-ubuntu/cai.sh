#!/bin/bash
# Cài VietDesk cạnh RustDesk, không sửa gì của RustDesk. Chạy: sudo bash vietdesk-cai/cai.sh
# Lùi lại: sudo bash vietdesk-cai/lui.sh
set -euo pipefail
D=$(dirname "$(readlink -f "$0")")
GOI=vietdesk-1.5.5-i420.deb
SHA=85134399e17530c24880542818e2b4d2849c42d24038bb6587b40537fed5d511
HAN=${HAN:-90}

noi() { printf '\n== %s\n' "$*"; }
# $1 = PID của RustDesk trước khi cài, 0 là đã tắt hẳn từ trước
anh_huong() { [ "$(systemctl show rustdesk -p MainPID --value)" != "$1" ] || { [ "$1" != 0 ] && ! systemctl is-active -q rustdesk; }; }
[ "$(id -u)" = 0 ] || { echo "Cần chạy bằng sudo."; exit 1; }

# Bước 2 chạy ở tiến trình riêng (gọi bằng setsid ở dưới), đầu ra vào tệp:
# Ctrl-C hay đứt SSH không cắt ngang dpkg, vì gói dở dang sẽ khoá apt của cả máy.
if [ "${1:-}" = --goi ]; then
  if ! dpkg -i "$2"; then echo "Cài gói hỏng: gỡ VietDesk."; RD_TRUOC=$3 bash "$D/lui.sh"; exit 1; fi
  sleep 3
  if anh_huong "$3"; then echo "RustDesk bị ảnh hưởng: gỡ VietDesk ngay."; bash "$D/lui.sh"; exit 1; fi
  exit 0
fi

NGUOI=$(stat -c %U "$D")
rd=
# Mọi đường thoát lỗi đều qua đây. Việc làm trước, chữ in sau: cửa sổ có thể đã đóng.
ket() {
  local m=$?
  trap '' HUP INT TERM
  rm -rf "$tam"
  [ "$m" != 0 ] && dpkg-query -W vietdesk >/dev/null 2>&1 || return 0
  if [ -n "$rd" ] && anh_huong "$rd"; then
    bash "$D/lui.sh" || true
    echo "RustDesk bị dừng hoặc khởi động lại trong lúc cài nên đã gỡ VietDesk." || true
  else
    echo "Chưa xong. VietDesk đang có trên máy. Gỡ: sudo bash $D/lui.sh" || true
  fi
}
tam=$(mktemp -d); trap ket EXIT
trap 'echo "DỪNG ở dòng $LINENO." || true' ERR
trap 'exit 129' HUP; trap 'exit 130' INT; trap 'exit 143' TERM

noi "1/4 Kiểm gói và ghi lại trạng thái trước khi cài"
# Chép vào thư mục của root rồi mới kiểm băm, để gói không bị đổi giữa lúc kiểm và lúc cài.
install -m 600 "$D/$GOI" "$tam/v.deb"
echo "$SHA  $tam/v.deb" | sha256sum -c --quiet
bash "$D/kiem.sh" du-phong || { echo "Chưa cài gì."; exit 1; }
rd=$(systemctl show rustdesk -p MainPID --value)
echo "$rd" > "$D/rustdesk-truoc.txt"
bash "$D/kiem.sh" phien > "$D/phien-truoc.txt"
cat /proc/sys/kernel/random/boot_id > "$D/khoi-dong-truoc.txt"
chown "$NGUOI:" "$D/rustdesk-truoc.txt" "$D/phien-truoc.txt" "$D/khoi-dong-truoc.txt"
echo "RustDesk PID $rd · phiên màn hình: $(tr '\n' ' ' < "$D/phien-truoc.txt")"

noi "2/4 Cài VietDesk (khoảng 10 giây, Ctrl-C không có tác dụng ở bước này)"
trap '' HUP INT TERM
r=0; setsid -w bash "$D/cai.sh" --goi "$tam/v.deb" "$rd" > "$tam/cai.log" 2>&1 </dev/null || r=$?
trap 'exit 129' HUP; trap 'exit 130' INT; trap 'exit 143' TERM
cat "$tam/cai.log"
[ "$r" = 0 ] || exit 1

noi "3/4 Chờ VietDesk chạy ổn định và đăng ký với máy chủ riêng (tối đa $HAN giây)"
on=0; het=$((SECONDS + HAN))
while [ "$SECONDS" -lt "$het" ] && [ "$on" -lt 5 ]; do
  if runuser -u "$NGUOI" -- bash "$D/kiem.sh" luc-cai >/dev/null; then on=$((on + 1)); else on=0; fi
  sleep 1
done
if [ "$on" -lt 5 ]; then
  runuser -u "$NGUOI" -- bash "$D/kiem.sh" luc-cai || true
  echo; echo "Còn mục HỎNG ở trên."
  exit 1
fi

noi "4/4 Mật khẩu cố định của VietDesk"
mk=0
if [ -t 0 ]; then
  for _ in 1 2 3; do
    read -rsp "Mật khẩu mới, từ 8 ký tự (Enter = bỏ qua): " a; echo
    [ -n "$a" ] || { echo "Bỏ qua, chưa đặt mật khẩu cố định."; break; }
    if [ "${#a}" -lt 8 ]; then echo "Ngắn hơn 8 ký tự."; continue; fi
    read -rsp "Gõ lại lần nữa: " b; echo
    if [ "$a" != "$b" ]; then echo "Hai lần gõ khác nhau."; continue; fi
    # Lệnh vẫn exit 0 khi đặt hỏng, phải đọc chữ nó in ra.
    if vietdesk --password "$a" 2>/dev/null | grep 'Done!' >/dev/null; then mk=1; echo "Đã đặt mật khẩu."; else echo "VietDesk không nhận mật khẩu này."; fi
    break
  done
  unset a b
fi

noi "Kiểm lại"
runuser -u "$NGUOI" -- bash "$D/kiem.sh" luc-cai
echo; echo "ID VietDesk của máy này: $(vietdesk --get-id 2>/dev/null | tail -1)"
if [ "$mk" = 0 ]; then
  # VietDesk đã cài xong: bỏ bẫy EXIT để dòng dưới đây là dòng cuối.
  trap - EXIT; rm -rf "$tam"
  echo "CÀI XONG nhưng CHƯA đặt mật khẩu cố định cho VietDesk. Đặt bằng: sudo bash $D/mat-khau.sh"
  exit 3
fi
