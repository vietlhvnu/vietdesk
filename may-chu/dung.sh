#!/bin/bash
# Dựng hbbs + hbbr. Không cần sudo. Chạy lại được; giữ nguyên khoá nếu đã có.
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
[ -e .env ] || { echo "Thiếu .env: chép từ .env.mau rồi điền."; exit 1; }
umask 077; mkdir -p data; chmod 700 data
docker compose up -d hbbs
for _ in $(seq 20); do [ -s data/id_ed25519 ] && [ -s data/id_ed25519.pub ] && break; sleep 0.5; done
[ -s data/id_ed25519 ] || { echo "hbbs chưa tạo được khoá:"; docker compose logs --tail 20 hbbs; exit 1; }
chmod 600 data/id_ed25519
docker compose up -d hbbr
echo "Khoá công khai: $(cat data/id_ed25519.pub)"
