# VietDesk changes · Lịch sử thay đổi

This log traces changes in the VietDesk repository. The version 1.5.5 identifies the RustDesk baseline. Dates below refer to commits, not published installers. See [NOTICE.md](NOTICE.md) for the original authors and license.

## Unreleased · Chưa phát hành

- The package checker now rejects an empty or unknown format passed to `--chi`. A typo such as `debb` previously let a run succeed without checking any package.
- Pull requests and pushes to `main` run source checks and tests for build settings and package selection.
- Added Vietnamese and English contribution instructions, issue forms, a pull request template and guidance for private security reports.

## 2026-12-27 · Ubuntu

- [Directory ownership](https://github.com/vietlhvnu/vietdesk/commit/2ad965e4dc90012312bad61c4f9ccd69485313b8) and [installation paths](https://github.com/vietlhvnu/vietdesk/commit/c6009080886b8b18483641c3db043424c4dd770e). The Debian package sets root ownership and prepares the installation directories before unpacking.
- [Linux tests](https://github.com/vietlhvnu/vietdesk/commit/db8da752e91c176545fa6fb7307dc34224760df7). The Linux test script accepts a bridge directory to include capture tests.
- [Screen changes](https://github.com/vietlhvnu/vietdesk/commit/6d4f84930ef21a49c455388d50ba56fa87971336) and [I420 conversion](https://github.com/vietlhvnu/vietdesk/commit/3a7aeac8784e02a3cbbf8a1998ad96a7d661e7c2). On supported Intel hardware, capture can react to screen updates and use the GPU for color conversion. See the [README](README.md) for fallback conditions.
- [Upgrade and rollback](https://github.com/vietlhvnu/vietdesk/commit/05b0d177b40411df15c51177b1412cc5a6fb65e0). The upgrade script retains the previous package for recovery. Follow-up changes use [a root-owned copy](https://github.com/vietlhvnu/vietdesk/commit/cf5bbe128db1feb0b34d6702386490d3af45eaad) and [the sudo caller](https://github.com/vietlhvnu/vietdesk/commit/14043d3b72bdd825e4249f3c3c923de2cf2f58b5).

## 2026-12-26 · Project baseline

- [Original snapshot](https://github.com/vietlhvnu/vietdesk/commit/b18b9bfaaa4677d62a9157000979f92c41b55bcc) records the upstream source for comparison.
- [VietDesk changes](https://github.com/vietlhvnu/vietdesk/commit/b00993442c93734cf5b37aecbb5692d34c5b7cc5) introduce separate application identifiers, build-time server selection, packaging scripts and a self-hosting setup.

## Cách đối chiếu

Để xem phần VietDesk bổ sung sau mốc mã gốc, chạy lệnh sau ở gốc kho có đầy đủ lịch sử Git. Thay `HEAD` bằng mã commit cần kiểm tra nếu muốn đối chiếu một bản cụ thể.

```bash
git log --oneline b18b9bf..HEAD
git diff --stat b18b9bf..HEAD -- build cai-ubuntu may-chu app/libs/scrap
```

Lệnh thứ hai chỉ thống kê một số thư mục tiêu biểu. Bỏ phần từ `--` trở đi để xem toàn bộ thay đổi.
