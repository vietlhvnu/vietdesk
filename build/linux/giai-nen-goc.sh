#!/usr/bin/env bash
# Giải nén nguồn gốc: giai-nen-goc.sh <rd.tgz> <hbb.tgz> <thư mục nguồn đích>
source "$(dirname "$(readlink -f "$0")")/chung.sh"
[ $# -eq 3 ] || loi "cách dùng: $0 <rd.tgz> <hbb.tgz> <đích>"
[ -f "$3/.xong" ] && { noi "đã giải nén $3"; exit 0; }
mkdir -p "$3/libs/hbb_common"
tar -xzf "$1" -C "$3" --strip-components=1
tar -xzf "$2" -C "$3/libs/hbb_common" --strip-components=1
touch "$3/.xong"
noi "nguồn: $3"
