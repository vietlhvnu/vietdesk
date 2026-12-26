# Phần dùng chung của bat-may-chu.sh và lui-may-chu.sh (nạp bằng source, chạy dưới sudo).
[ "$(id -u)" = 0 ] || { echo "Cần chạy bằng sudo."; exit 1; }
NHAT_KY=${THU_NHAT_KY:-/var/log/vietdesk-lui.log}
CHU=$(stat -c %U "$T")
muc() { sed -n "s/^$1=\([0-9./]*\)[[:space:]]*\(#.*\)\?$/\1/p" "$T/.env"; }
DIA_CHI=$(muc DIA_CHI); MANG=$(muc MANG)
[[ $DIA_CHI =~ ^[0-9]+(\.[0-9]+){3}$ && $MANG =~ ^[0-9]+(\.[0-9]+){3}/([89]|[12][0-9]|3[0-2])$ ]] ||
  { echo "DIA_CHI hoặc MANG trong .env không hợp lệ. Chưa đổi gì."; exit 1; }
# Không có tiến trình này thì `rustdesk --option` đọc/ghi cấu hình của root, không phải của người dùng.
rustdesk_chay() { pgrep -u "$CHU" -f 'rustdesk --server' >/dev/null; }
doc_tc() { rustdesk --option "$1" 2>/dev/null | tail -n 1; }
dat_tc() { rustdesk --option "$1" "$2" >/dev/null 2>&1 || true; [ "$(doc_tc "$1")" = "$2" ]; }
