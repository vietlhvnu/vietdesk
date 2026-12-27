#!/bin/bash
# Cài VietDesk cạnh RustDesk, không sửa gì của RustDesk. Chạy: sudo bash vietdesk-cai/cai.sh
# Lùi lại: sudo bash vietdesk-cai/lui.sh
set -euo pipefail
[ "$(id -u)" = 0 ] && [ "${SUDO_UID:-0}" != 0 ] || { echo "Cần chạy bằng sudo từ tài khoản thường."; exit 1; }
# Thư mục này là của người dùng thường. Root chỉ chạy bản chép ở thư mục của root, để không ai đổi được mã
# giữa chừng; kiem.sh và mọi lần ghi vào thư mục này thì chạy bằng chính người dùng đó.
if [ "${1:-}" != --tu ]; then
  D=$(dirname "$(readlink -f "$0")")
  tam=$(mktemp -d /tmp/vietdesk-cai.XXXXXX); trap 'rm -rf "$tam"' EXIT
  install -m 600 "$D/cai.sh" "$D/lui.sh" "$tam/"
  exec bash "$tam/cai.sh" --tu "$D" "$@"
fi
tam=${0%/*}; D=$2; shift 2
[[ $tam == /tmp/vietdesk-cai.* ]] || { echo "--tu chỉ để script tự gọi."; exit 1; }

GOI=vietdesk-1.5.5-va-quyen.deb
SHA=143b6c02afeee905179abb8968f69572cf70a91b4d136d0fd3e0988799ab9213
HAN=${HAN:-90}

noi() { printf '\n== %s\n' "$*"; }
# $1 = PID của RustDesk trước khi cài, 0 là đã tắt hẳn từ trước
anh_huong() { [ "$(systemctl show rustdesk -p MainPID --value)" != "$1" ] || { [ "$1" != 0 ] && ! systemctl is-active -q rustdesk; }; }
NGUOI=$SUDO_USER # không hỏi chủ của $D: người dùng tráo được thư mục đó
kiem() { runuser -u "$NGUOI" -- bash "$D/kiem.sh" "$@"; }
ghi() { runuser -u "$NGUOI" -- tee "$D/$1" >/dev/null; }

# Bước 2 chạy ở tiến trình riêng (gọi bằng setsid ở dưới), đầu ra vào tệp:
# Ctrl-C hay đứt SSH không cắt ngang dpkg, vì gói dở dang sẽ khoá apt của cả máy.
if [ "${1:-}" = --goi ]; then
  if ! dpkg -i "$2"; then echo "Cài gói hỏng: gỡ VietDesk."; RD_TRUOC=$3 bash "$tam/lui.sh"; exit 1; fi
  sleep 3
  if anh_huong "$3"; then echo "RustDesk bị ảnh hưởng: gỡ VietDesk ngay."; bash "$tam/lui.sh"; exit 1; fi
  exit 0
fi

rd=
# Mọi đường thoát lỗi đều qua đây. Việc làm trước, chữ in sau: cửa sổ có thể đã đóng.
ket() {
  local m=$?
  trap '' HUP INT TERM
  if [ "$m" = 0 ] || ! dpkg-query -W vietdesk >/dev/null 2>&1; then
    : # xong, hoặc chưa cài gì
  elif [ -n "$rd" ] && anh_huong "$rd"; then
    bash "$tam/lui.sh" || true
    echo "RustDesk bị dừng hoặc khởi động lại trong lúc cài nên đã gỡ VietDesk." || true
  else
    echo "Chưa xong. VietDesk đang có trên máy. Gỡ: sudo bash $D/lui.sh" || true
  fi
  rm -rf "$tam"
}
trap ket EXIT
trap 'echo "DỪNG ở dòng $LINENO." || true' ERR
trap 'exit 129' HUP; trap 'exit 130' INT; trap 'exit 143' TERM

noi "1/4 Kiểm gói và ghi lại trạng thái trước khi cài"
# Chép vào thư mục của root rồi mới kiểm băm, để gói không bị đổi giữa lúc kiểm và lúc cài.
install -m 600 "$D/$GOI" "$tam/v.deb"
echo "$SHA  $tam/v.deb" | sha256sum -c --quiet
kiem du-phong || { echo "Chưa cài gì."; exit 1; }
rd=$(systemctl show rustdesk -p MainPID --value)
echo "$rd" | ghi rustdesk-truoc.txt
kiem phien | ghi phien-truoc.txt
ghi khoi-dong-truoc.txt < /proc/sys/kernel/random/boot_id
echo "RustDesk PID $rd · phiên màn hình: $(kiem phien | tr '\n' ' ')"

noi "2/4 Cài VietDesk (khoảng 10 giây, Ctrl-C không có tác dụng ở bước này)"
trap '' HUP INT TERM
r=0; setsid -w bash "$0" --tu "$D" --goi "$tam/v.deb" "$rd" > "$tam/cai.log" 2>&1 </dev/null || r=$?
trap 'exit 129' HUP; trap 'exit 130' INT; trap 'exit 143' TERM
cat "$tam/cai.log"
[ "$r" = 0 ] || exit 1

noi "3/4 Chờ VietDesk chạy ổn định và đăng ký với máy chủ riêng (tối đa $HAN giây)"
on=0; het=$((SECONDS + HAN))
while [ "$SECONDS" -lt "$het" ] && [ "$on" -lt 5 ]; do
  if kiem luc-cai >/dev/null; then on=$((on + 1)); else on=0; fi
  sleep 1
done
if [ "$on" -lt 5 ]; then
  kiem luc-cai || true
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
kiem luc-cai
echo; echo "ID VietDesk của máy này: $(vietdesk --get-id 2>/dev/null | tail -1)"
if [ "$mk" = 0 ]; then
  # VietDesk đã cài xong: bỏ bẫy EXIT để dòng dưới đây là dòng cuối.
  trap - EXIT; rm -rf "$tam"
  echo "CÀI XONG nhưng CHƯA đặt mật khẩu cố định cho VietDesk. Đặt bằng: sudo bash $D/mat-khau.sh"
  exit 3
fi
