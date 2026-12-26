#!/bin/bash
# Chạy thử bat/lui bằng lệnh giả, không cần sudo, không đụng máy thật.
set -u
G=$(cd "$(dirname "$0")" && pwd); W=$(mktemp -d); trap 'rm -rf "$W"' EXIT; sai=0
mkdir -p "$W/bin"; B=$W/bin
gia() { printf '#!/bin/bash\n%s\n' "$2" > "$B/$1"; chmod +x "$B/$1"; }
gia id '[ "$1" = -u ] && echo "${GIA_UID:-0}" || /usr/bin/id "$@"'
gia pgrep 'exit "${GIA_RUSTDESK:-0}"'
gia docker 'echo "$*" >> "$W/docker.log"'
gia sleep '[ -z "${GIA_NGAT:-}" ] || kill -"$GIA_NGAT" $PPID'
gia ufw 'echo "$*" >> "$W/ufw.log"; [ "$1" = delete ] || [ "$(grep -c "^allow" "$W/ufw.log")" != "${GIA_UFW_HONG:-0}" ]'
gia rustdesk 'if [ "$1" = --get-id ]; then echo "${GIA_ID-123456789}"; exit; fi
f=$W/tc-$2
if [ $# = 3 ]; then
  if [ -z "$3" ]; then rm -f "$f"; elif [ "$2" != "${GIA_TU_CHOI:-}" ]; then printf %s "$3" > "$f"; fi
else cat "$f" 2>/dev/null; echo; fi'
gia python3 'case "$*" in *"--id 123456789") echo x >> "$W/lan"; [ "$(wc -l < "$W/lan")" -ge "${GIA_LEN_SAU:-1}" ];; *--id*) exit 0;; *) exit "${GIA_MAY_CHU:-0}";; esac'
export W THU_NHAT_KY=$W/lui.log
TCP='allow proto tcp from 10.0.0.0/24 to any port 21115:21117'; UDP='allow proto udp from 10.0.0.0/24 to any port 21116'
THEM="$TCP comment vietdesk"$'\n'"$UDP comment vietdesk"; XOA="delete $TCP"$'\n'"delete $UDP"

moi() { rm -rf "$W/may" "$W"/tc-* "$W"/*.log "$W/lan"; mkdir -p "$W/may/data"; cp "$G"/*.sh "$W/may/"
        printf 'DIA_CHI=10.0.0.5\nMANG=10.0.0.0/24   # ghi chú\nNGUOI=1000:1000\n' > "$W/may/.env"
        echo KHOACONG= > "$W/may/data/id_ed25519.pub"; : > "$W/ufw.log"; : > "$W/docker.log"; }
chay() { ra=$(env PATH="$B:$PATH" "$@" 2>&1); ma=$?; }
bat() { chay "$@" bash "$W/may/bat-may-chu.sh"; }
xet() { if eval "$2"; then echo "ok   $1"; else echo "SAI  $1 (thoát $ma)"; sed 's/^/     /' <<<"$ra"; sai=1; fi; }
tc() { cat "$W/tc-$1" 2>/dev/null; }
trong() { [ -z "$(ls "$W"/tc-* 2>/dev/null)" ]; }
luat() { [ "$(cat "$W/ufw.log")" = "$1" ]; }
hong() { [ $ma = 1 ] && ! grep -q XONG <<<"$ra"; }
da_lui() { hong && trong && [ ! -s "$W/docker.log" ] && grep -q 'Đã lùi' <<<"$ra"; }
nguyen() { hong && luat ""; }

moi; bat; xet "bật: đủ 3 tuỳ chọn, đúng 2 luật" '[ $ma = 0 ] && grep -q XONG <<<"$ra" && [ "$(tc key)" = KHOACONG= ] && [ "$(tc relay-server)" = 10.0.0.5 ] && [ "$(tc custom-rendezvous-server)" = 10.0.0.5 ] && luat "$THEM"'
bat; xet "bật lại lần hai vẫn được" '[ $ma = 0 ]'
: > "$W/ufw.log"; chay bash "$W/may/lui-may-chu.sh"; xet "lùi: sạch tuỳ chọn, gỡ đúng 2 luật, tắt máy chủ" '[ $ma = 0 ] && trong && luat "$XOA" && grep -q "down$" "$W/docker.log"'
moi; bat GIA_LEN_SAU=5; xet "lên chậm vẫn chờ" '[ $ma = 0 ]'
moi; bat GIA_LEN_SAU=99; xet "không lên: tự lùi, giữ máy chủ" 'da_lui && luat "$THEM"$'"'\\n'"'"$XOA"'
for n in INT TERM HUP; do moi; bat GIA_LEN_SAU=99 GIA_NGAT=$n; xet "bị ngắt ($n): tự lùi" 'da_lui && luat "$THEM"$'"'\\n'"'"$XOA" && grep -q "bị ngắt" <<<"$ra"'; done
for i in "" "Installation and administrative privileges required!"; do moi; bat "GIA_ID=$i"; xet "ID đọc ra '${i:0:12}': tự lùi, không báo XONG" 'da_lui'; done
for k in key relay-server custom-rendezvous-server; do moi; bat GIA_TU_CHOI=$k; xet "RustDesk không nhận $k: tự lùi" 'da_lui'; done
for n in 1 2; do moi; bat GIA_UFW_HONG=$n; xet "luật ufw thứ $n lỗi: tự lùi, dừng ngay" 'da_lui && [ "$(grep -c ^allow "$W/ufw.log")" = '$n' ]'; done
moi; bat GIA_MAY_CHU=1; xet "máy chủ chưa chạy: không đổi gì" 'nguyen && trong'
moi; bat GIA_RUSTDESK=1; xet "RustDesk chưa chạy: không đổi gì" 'nguyen && trong'
moi; rm "$W/may/data/id_ed25519.pub"; bat; xet "chưa có khoá: không đổi gì" 'nguyen && trong'
for k in key relay-server custom-rendezvous-server; do moi; printf khac > "$W/tc-$k"; bat; xet "đã có sẵn $k khác: không đổi gì" 'nguyen && [ "$(tc '$k')" = khac ]'; done
for m in 0.0.0.0/0 10.0.0.0 '1;id'; do moi; sed -i "s|^MANG=.*|MANG=$m|" "$W/may/.env"; bat; xet "MANG=$m bị từ chối" 'nguyen'; done
moi; chay GIA_RUSTDESK=1 bash "$W/may/lui-may-chu.sh"; xet "lùi khi RustDesk không chạy: báo chưa trọn" '[ $ma = 1 ] && grep -q "CHƯA trọn" <<<"$ra" && luat "$XOA"'
moi; for f in bat lui; do chay GIA_UID=1000 bash "$W/may/$f-may-chu.sh"; xet "$f không sudo: dừng" 'nguyen'; done
exit $sai
