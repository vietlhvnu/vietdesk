#!/usr/bin/env bash
# Đặt hoặc đổi mật khẩu cố định của VietDesk. Chạy: sudo bash vietdesk-cai/mat-khau.sh
set -u
# Bash đọc hết khối { } rồi mới chạy, nên trong lúc chờ gõ mật khẩu không ai tráo được mã cho root chạy.
{
[ "$(id -u)" = 0 ] || { echo "Cần chạy bằng sudo."; exit 1; }
echo "Đặt mật khẩu cho VietDesk (gõ không hiện chữ). Muốn giống RustDesk thì gõ đúng mật khẩu RustDesk."
IFS= read -rsp "Mật khẩu VietDesk mới (từ 8 ký tự): " a; echo
[ "${#a}" -ge 8 ] || { echo "Ngắn hơn 8 ký tự, chưa đổi gì."; exit 1; }
IFS= read -rsp "Gõ lại lần nữa: " b; echo
[ "$a" = "$b" ] || { echo "Hai lần gõ khác nhau, chưa đổi gì."; exit 1; }
# Lệnh gửi mật khẩu cho tiến trình "vietdesk --server" của người đang đăng nhập màn hình. Tiến trình đó
# tự khởi động lại sau mỗi lần nối nên có lúc chưa nhận được, phải thử lại.
# Lệnh vẫn exit 0 khi đặt hỏng, phải đọc chữ nó in ra.
het=$((SECONDS + ${HAN:-20}))
until vietdesk --password "$a" 2>/dev/null | grep 'Done!' >/dev/null; do
  [ "$SECONDS" -lt "$het" ] || { echo "VietDesk không nhận mật khẩu mới, chưa đổi gì. Kiểm: systemctl status vietdesk"; exit 1; }
  sleep 1
done
echo "Đã đặt mật khẩu. ID VietDesk của máy này: $(vietdesk --get-id 2>/dev/null | tail -1)"
exit; }
