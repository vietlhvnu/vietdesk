#!/usr/bin/env bash
# Tạo khoá ký Android một lần, đã có thì giữ nguyên. Cách dùng: tao-khoa-android.sh <thư mục khoá ngoài nguồn>
# Mật khẩu sinh ngẫu nhiên, chỉ nằm trong key.properties, không in ra màn hình và không vào dòng lệnh.
source "$(dirname "$(readlink -f "$0")")/chung.sh"
[ $# -eq 1 ] || loi "cách dùng: $0 <thư mục khoá>"
d=$1; ks=vietdesk.jks
if [ -e "$d/$ks" ] || [ -e "$d/key.properties" ]; then
  [ -f "$d/$ks" ] && [ -f "$d/key.properties" ] || loi "$d chỉ có một nửa bộ khoá; không ghi đè, hãy kiểm tay"
  noi "dùng lại khoá ở $d"; exit 0
fi
umask 077
mkdir -p "$d"
MK=$(openssl rand -hex 24); export MK
keytool -genkeypair -keystore "$d/$ks" -storetype PKCS12 -alias vietdesk -keyalg RSA -keysize 4096 \
  -validity 10950 -dname "CN=VietDesk" -storepass:env MK -keypass:env MK >/dev/null 2>&1 || loi "keytool hỏng"
printf 'storePassword=%s\nkeyPassword=%s\nkeyAlias=vietdesk\nstoreFile=%s\n' "$MK" "$MK" "$ks" > "$d/key.properties"
noi "đã tạo khoá mới ở $d (hãy sao lưu: mất khoá thì không cập nhật được ứng dụng đã cài)"
