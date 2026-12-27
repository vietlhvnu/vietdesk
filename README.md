# VietDesk

**Version:** 1.5.5 (theo lõi) · **Owner:** nhóm VietDesk · **Last reviewed:** 2026-12-26 · **Status:** Draft

> Dành cho người muốn tự build VietDesk và tự dựng máy chủ: VietDesk là gì, build thế nào, chạy máy chủ riêng ra sao.

[English summary](#english)

## 1. VietDesk là gì

VietDesk là ứng dụng điều khiển máy tính từ xa, chạy trên Windows, Ubuntu và Android. Ví dụ: ngồi ở máy này, mở VietDesk, nhập ID của máy kia rồi thao tác như ngồi trước nó.

VietDesk là bản sửa đổi của [RustDesk](https://github.com/rustdesk/rustdesk) 1.5.5. VietDesk không liên kết với RustDesk hay Purslane Tech.

Mã nguồn: <https://github.com/vietlhvnu/vietdesk>

## 2. Khác RustDesk chỗ nào

| Điểm | VietDesk |
|---|---|
| Tên, biểu tượng, định danh gói | Riêng (`vietdesk`, Android `vn.settle.vietdesk`) |
| Cài song song | Tên gói, service, thư mục cấu hình và cổng dò mạng nội bộ riêng, không đè lên RustDesk |
| ID của máy | Khác ID RustDesk trên cùng máy |
| Máy chủ mặc định | Không có sẵn. Người build đưa vào lúc build, hoặc người dùng tự nhập |
| Kiểm bản mới | Tắt |
| Chụp màn hình trên Linux | Bật sẵn đường DRM (đọc thẳng từ card đồ hoạ) |
| Tệp cấu hình ký bằng khoá RustDesk | Không nhận |

## 3. Build

Phần này đi từ máy trắng tới tệp cài đặt. Build Ubuntu trước, vì bản Windows dùng lại phần mã nối (bridge) sinh ra trên Linux.

### 3.1 Ubuntu (`.deb`)

Cần Ubuntu 22.04 (WSL2 cũng được) có quyền `sudo`. Chạy từ thư mục gốc của kho:

```bash
bash build/linux/cai-cong-cu.sh
bash build/linux/sinh-bridge.sh app ~/vd-bridge
VIETDESK_BIEN=~/bien-build.env bash build/linux/build-deb.sh app ~/vd-bridge ~/vd-ra
```

Tệp `bien-build.env` chứa hai dòng (xem mục 5):

```ini
VIETDESK_MAY_CHU=<địa chỉ máy chủ, có thể kèm :cổng>
VIETDESK_KHOA=<khoá công khai của máy chủ>
```

Chưa có máy chủ thì thay `VIETDESK_BIEN=...` bằng `VIETDESK_CONG_KHAI=1`.

### 3.2 Android (`.apk`, arm64)

Tạo khoá ký một lần rồi giữ kỹ: mất khoá thì không cập nhật được ứng dụng đã cài.

```bash
bash build/linux/tao-khoa-android.sh ~/.android-vietdesk
KHOA_ANDROID=~/.android-vietdesk VIETDESK_BIEN=~/bien-build.env \
  bash build/linux/build-apk.sh app ~/vd-bridge ~/vd-ra
```

Không đặt `KHOA_ANDROID` thì tệp được ký bằng khoá thử (debug).

### 3.3 Windows (`.exe`, x64)

Cần cài sẵn Visual Studio Build Tools (C++), Git, 7-Zip và Python 3.13 (cài cho người dùng hiện tại). Chép thư mục `~/vd-bridge` ở bước 3.1 sang `D:\vd-build\bridge-goc`, rồi chạy trong PowerShell:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File build\windows\cai-cong-cu.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File build\windows\build-win.ps1 -Nguon app -Ra D:\vd-build\ra\win -Bien C:\duong-dan\bien-build.env
```

Chưa có máy chủ thì thay `-Bien ...` bằng `-CongKhai`. Muốn đổi thư mục làm việc `D:\vd-build` thì đặt biến `VIETDESK_GOC`; `-Ra` phải nằm trong thư mục đó.

## 4. Dựng máy chủ riêng

Máy chủ giúp hai thiết bị tìm thấy nhau (`hbbs`) và chuyển tiếp dữ liệu khi chúng không nối thẳng được (`hbbr`). Cả hai là bản của dự án RustDesk, chạy bằng Docker.

```bash
cd may-chu
cp .env.mau .env      # điền DIA_CHI, MANG, NGUOI
bash dung.sh          # in ra khoá công khai của máy chủ
```

Mở cổng TCP 21115–21117 và UDP 21116 cho dải mạng được phép dùng.

Script `sudo bash bat-may-chu.sh` mở các cổng đó bằng `ufw` **và trỏ RustDesk đang cài trên chính máy chủ sang máy chủ riêng**. Chỉ chạy khi máy đó có RustDesk và bạn muốn đổi như vậy. Lùi lại bằng `sudo bash lui-may-chu.sh`. Tắt riêng máy chủ: `docker compose down`.

Thư mục `may-chu/data/` chứa khoá riêng của máy chủ. Sao lưu và không đưa lên git.

## 5. Biến môi trường lúc build

| Biến | Dùng cho | Ý nghĩa |
|---|---|---|
| `VIETDESK_MAY_CHU` | Mọi bản | Địa chỉ máy chủ nhúng vào ứng dụng |
| `VIETDESK_KHOA` | Mọi bản | Khoá công khai của máy chủ. Đặt cùng `VIETDESK_MAY_CHU`, hoặc không đặt cả hai |
| `VIETDESK_BIEN` | Linux, Android | Đường dẫn tệp chứa hai biến trên |
| `VIETDESK_CONG_KHAI=1` | Linux, Android | Build không nhúng máy chủ |
| `KHOA_ANDROID` | Android | Thư mục chứa khoá ký |
| `VIETDESK_GOC` | Windows, kiểm kho | Thư mục làm việc, mặc định `D:\vd-build` |
| `TC`, `WORKROOT`, `JOBS` | Linux | Thư mục công cụ, thư mục build, số việc chạy song song |

## 6. Cài trên Ubuntu cạnh RustDesk

Script trong `cai-ubuntu/` dành cho máy **đang chạy RustDesk** và muốn thêm VietDesk mà không làm đứt phiên. Đặt gói cài cùng thư mục, đúng tên ghi ở đầu script, rồi:

```bash
sudo bash cai.sh        # cài
sudo bash mat-khau.sh   # đặt hoặc đổi mật khẩu cố định
sudo bash nang-cap.sh   # đổi sang gói mới, giữ ID và mật khẩu; thêm chữ "cu" để về gói cũ
sudo bash lui.sh        # gỡ VietDesk
```

Cần đủ hai điều kiện trước khi chạy `cai.sh`:

- Bản build đã đặt máy chủ riêng (mục 5).
- Cổng 3389 đang đóng, tức máy không bật Remote Desktop.

Thiếu một điều kiện, `cai.sh` vẫn cài gói nhưng dừng ở bước 3/4 với mã 1 và chưa hỏi mật khẩu.

`cai.sh` chỉ cài gói có tên và mã băm SHA-256 ghi ở đầu script (biến `GOI`, `SHA`). Gói tự build có tên và mã khác: chạy `sha256sum` rồi sửa hai biến đó. Nếu chưa đặt được mật khẩu, `cai.sh` thoát với mã 3 và nói rõ ở dòng cuối.

`nang-cap.sh` cần cả gói mới lẫn gói cũ trong thư mục, tên và mã băm ghi ở đầu script. Gói mới không chạy ổn định trong 60 giây thì script tự cài lại gói cũ. Tắt hẳn RustDesk (`sudo systemctl disable --now rustdesk`) rồi thì các script vẫn chạy, miễn là SSH đang bật; riêng `lui.sh` sẽ bật lại RustDesk.

Dịch vụ chạy bằng root, nên khi cài hoặc nâng cấp, tệp nào nằm trong `/usr/share/vietdesk` và `/usr/lib/vietdesk` mà không thuộc gói sẽ bị chuyển sang `/var/lib/vietdesk-aside.*`, chỉ root đọc được.

Trên card Intel (driver `i915`), VietDesk chụp ngay khi màn hình đổi hình thay vì theo hẹn giờ. Muốn về cách hẹn giờ: `touch ~/.config/vietdesk/drm-timer` rồi nối lại; xoá tệp đó để bật lại.

Cũng trên card đó, card tự đổi màu sang dạng bộ nén AV1/VP8/VP9 cần (I420), nhờ bản vá `app/.github/patches/libdrmtap-yuv420.diff` mà `build.py` áp lên `libdrmtap` lúc build. Màn hình xoay, HDR, chiều ngang không chia hết cho 64 hay chiều cao không chia hết cho 4 thì tự dùng cách cũ, hình vẫn đúng.

Máy không có RustDesk thì cài thẳng bằng `sudo apt install ./vietdesk-1.5.5-x86_64.deb`.

## 7. Giới hạn hiện tại

- macOS và iOS đang làm, chưa dùng được.
- Chỉ build Android arm64 và Linux x86_64.
- Gói Windows chưa ký số, hệ điều hành có thể cảnh báo.
- Chưa có kênh tự cập nhật: cài bản mới bằng tay.

## 8. Kiểm trước khi phát hành

```bash
python3 build/kiem_nguon.py --phat-hanh   # đúng quyết định thương hiệu, đủ giấy phép
python3 build/kiem_cong_khai.py           # không lộ bí mật hay thông tin nội bộ
```

`kiem_cong_khai.py` cần tệp nguồn gốc `rd.tgz`, `hbb.tgz` trong `VIETDESK_GOC/goc`, cùng `may-chu/.env` và tệp biến build. Máy không có hai tệp sau thì thêm `--khong-co-bi-mat`.

## 9. Giấy phép và ghi công

VietDesk phát hành theo [GNU Affero General Public License v3.0](LICENCE). Bản quyền mã gốc thuộc Purslane Tech Pte. Ltd. và những người đóng góp cho RustDesk. Danh sách thay đổi ở [NOTICE.md](NOTICE.md).

Ai phát bản đã sửa, hoặc cho người khác dùng qua mạng, phải cung cấp mã nguồn tương ứng theo giấy phép này.

## Thuật ngữ

| Từ | Nghĩa |
|---|---|
| ID | Dãy số dùng để gọi một máy, giống số điện thoại |
| Build | Biến mã nguồn thành tệp cài đặt |
| Bridge | Phần mã tự sinh để giao diện nói chuyện được với lõi chương trình |
| `hbbs`, `hbbr` | Chương trình máy chủ tìm máy và chương trình chuyển tiếp dữ liệu |
| Khoá công khai | Chuỗi để ứng dụng nhận đúng máy chủ; công bố được |
| Khoá riêng, khoá ký | Chuỗi bí mật chứng minh mình là chủ máy chủ hoặc tác giả ứng dụng |
| DRM (Direct Rendering Manager) | Lớp của Linux quản lý card đồ hoạ |
| WSL2 (Windows Subsystem for Linux) | Cách chạy Linux bên trong Windows |
| Docker | Công cụ chạy chương trình trong hộp tách biệt |
| SHA-256 | Dấu vân tay của một tệp; tệp đổi một byte là dấu khác hẳn |

## English

VietDesk is a remote desktop application for Windows, Ubuntu and Android, modified from [RustDesk](https://github.com/rustdesk/rustdesk) 1.5.5. It is not affiliated with RustDesk or Purslane Tech.

Differences: its own name, icon and package identifiers so it installs next to RustDesk; a different device ID; no built-in public server (set `VIETDESK_MAY_CHU` and `VIETDESK_KHOA` at build time, or enter them in the app); update checks disabled. macOS and iOS are work in progress. Build scripts are in `build/`, the self-hosted server setup is in `may-chu/`.

Licensed under [AGPL-3.0](LICENCE). Original copyright belongs to Purslane Tech Pte. Ltd. and the RustDesk contributors; see [NOTICE.md](NOTICE.md) for the list of changes.
