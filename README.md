# VietDesk

[English](#english) · [Build](#build) · [Đóng góp](CONTRIBUTING.md) · [Bảo mật](SECURITY.md) · [Thay đổi](CHANGELOG.md)

**VietDesk giúp bạn điều khiển máy tính từ xa qua máy chủ do bạn chọn.** Ví dụ, bạn có thể dùng máy Windows để hỗ trợ một máy Ubuntu đã cho phép kết nối. VietDesk có tên gói, dịch vụ và thư mục cấu hình riêng để cài cạnh RustDesk.

VietDesk là bản sửa đổi độc lập từ [RustDesk](https://github.com/rustdesk/rustdesk) 1.5.5. Số 1.5.5 là phiên bản lõi. Khi báo lỗi, hãy ghi thêm mã commit của VietDesk. Dự án không liên kết với RustDesk hay Purslane Tech.

## 1. Bắt đầu từ đâu?

| Bạn muốn | Bước đầu tiên |
|---|---|
| Xem dự án thay đổi gì | Đọc [nhật ký thay đổi](CHANGELOG.md) và [ghi công](NOTICE.md). |
| Kiểm tra mã nguồn | Chạy ba lệnh trong [hướng dẫn đóng góp](CONTRIBUTING.md). Chưa cần cài ứng dụng hay tạo máy chủ. |
| Tự tạo gói cài đặt | Xem mục 3. Bắt đầu trên Ubuntu để tạo phần mã nối dùng chung. |
| Hỗ trợ một thiết bị | Chỉ kết nối khi được phép. Hãy xác nhận cả hai thiết bị đã cấu hình cùng máy chủ phù hợp. |

**Có thể tự build** cho Windows x64, Ubuntu x86_64 và Android arm64. Bản Windows chưa ký số. macOS và iOS vẫn đang phát triển. Máy chủ mặc định chỉ có khi người build chủ động cấu hình.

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

### Một phiên theo ID đi qua đâu?

Hình 1 mô tả phía máy điều khiển. Khi bạn nhập ID và mở phiên, giao diện Flutter chuyển yêu cầu cho lõi Rust. Dịch vụ `hbbs` giúp tìm thiết bị. Hai máy có thể truyền dữ liệu trực tiếp. Khi phải chuyển tiếp, ứng dụng dùng `hbbr` nếu dịch vụ này được cấu hình.

![Flutter mở phiên qua lõi Rust. Lõi Rust tìm thiết bị qua hbbs và kết nối trực tiếp hoặc qua hbbr.](.github/vietdesk.png)

*Hình 1. Máy điều khiển dùng các đường kết nối khác nhau để tìm thiết bị và truyền dữ liệu.*

| Muốn đọc mã nào? | Tệp bắt đầu |
|---|---|
| Mở phiên từ giao diện | [Flutter](app/flutter/lib/models/model.dart) và [hàm nối Rust](app/src/flutter_ffi.rs) |
| Kết nối trực tiếp và chuyển tiếp | [Client](app/src/client.rs) và [dịch vụ tự lưu trữ](may-chu/compose.yml) |
| Chụp màn hình Ubuntu | [Bộ chụp DRM](app/src/server/drm_capturer.rs) và [xử lý ảnh](app/libs/scrap/src/common/drm_reader.rs) |

<a id="build"></a>

## 3. Build

Bắt đầu trên một máy thử. Các script cài công cụ có thể cài thêm phần mềm và tải nhiều thư viện. Dùng thư mục riêng cho từng lần thử để giữ lại bản đang hoạt động.

```bash
git clone https://github.com/vietlhvnu/vietdesk.git
cd vietdesk
git rev-parse --short HEAD
```

Lưu lại mã commit vừa in. Mọi lệnh tiếp theo chạy từ gốc kho, trừ khi có ghi chú khác.

### 3.1 Ubuntu (`.deb`)

Cần Ubuntu 22.04 (WSL2 cũng được) có quyền `sudo`. Chạy từ thư mục gốc của kho:

```bash
bash build/linux/cai-cong-cu.sh
bash build/linux/sinh-bridge.sh app ~/vd-bridge
VIETDESK_CONG_KHAI=1 bash build/linux/build-deb.sh app ~/vd-bridge ~/vd-ra
```

Lệnh trên tạo gói không nhúng thông tin máy chủ. Kiểm tra kết quả trước khi cài. Lệnh đầu in tên gói, phiên bản và kiến trúc. Lệnh sau tính mã băm để so sánh với kết quả của script build.

```bash
dpkg-deb -f ~/vd-ra/vietdesk-1.5.5-x86_64.deb Package Version Architecture
sha256sum ~/vd-ra/vietdesk-1.5.5-x86_64.deb
```

Nếu muốn nhúng cấu hình riêng, thay `VIETDESK_CONG_KHAI=1` bằng `VIETDESK_BIEN=~/bien-build.env`. Đặt tệp này ngoài kho mã nguồn. Thay hai giá trị trong ngoặc bằng địa chỉ và **khoá công khai** của máy chủ.

```ini
VIETDESK_MAY_CHU=<địa chỉ máy chủ, có thể kèm :cổng>
VIETDESK_KHOA=<khoá công khai của máy chủ>
```

Không gửi gói có nhúng địa chỉ nội bộ lên kho công khai. Người nhận có thể đọc cấu hình nhúng trong gói.

### 3.2 Android (`.apk`, arm64)

Tạo khoá ký một lần rồi giữ kỹ: mất khoá thì không cập nhật được ứng dụng đã cài.

```bash
bash build/linux/tao-khoa-android.sh ~/.android-vietdesk
KHOA_ANDROID=~/.android-vietdesk VIETDESK_CONG_KHAI=1 \
  bash build/linux/build-apk.sh app ~/vd-bridge ~/vd-ra
```

Không đặt `KHOA_ANDROID` thì tệp được ký bằng khoá thử (debug).

### 3.3 Windows (`.exe`, x64)

Cần cài sẵn Visual Studio Build Tools (C++), Git, 7-Zip và Python 3.13 (cài cho người dùng hiện tại). Chép thư mục `~/vd-bridge` ở bước 3.1 sang `D:\vd-build\bridge-goc`, rồi chạy trong PowerShell:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File build\windows\cai-cong-cu.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File build\windows\build-win.ps1 -Nguon app -Ra D:\vd-build\ra\win -CongKhai
```

Khi cần nhúng cấu hình riêng, thay `-CongKhai` bằng `-Bien <đường dẫn tệp biến>`. Muốn đổi thư mục làm việc `D:\vd-build` thì đặt biến `VIETDESK_GOC`; `-Ra` phải nằm trong thư mục đó.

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

**Chỉ dùng sau khi đọc các điều kiện bên dưới.** Các lệnh dưới đây là các thao tác độc lập. Chọn đúng một thao tác cần thiết. Luôn chuẩn bị cách truy cập dự phòng trước khi đổi gói.

Script trong `cai-ubuntu/` dành cho máy **đang chạy RustDesk** và muốn thêm VietDesk mà không làm đứt phiên. Đặt gói cài cùng thư mục, đúng tên ghi ở đầu script, rồi:

| Mục đích | Lệnh trong thư mục `cai-ubuntu/` |
|---|---|
| Cài đặt | `sudo bash cai.sh` |
| Đặt hoặc đổi mật khẩu cố định | `sudo bash mat-khau.sh` |
| Nâng cấp | `sudo bash nang-cap.sh` |
| Quay lại gói cũ đã kiểm tra | `sudo bash nang-cap.sh cu` |
| Gỡ VietDesk | `sudo bash lui.sh` |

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

Quy trình [kiểm tra tự động](.github/workflows/checks.yml) chạy khi mở hoặc cập nhật pull request và khi đẩy mã vào `main`. Xem lệnh chạy tại máy trong [CONTRIBUTING.md](CONTRIBUTING.md). Các kiểm tra này chưa xác nhận một gói cài đặt chạy được.

Trước khi công bố, người bảo trì cần kiểm tra thêm trên máy có đủ dữ liệu đối chiếu.

```bash
python3 build/kiem_nguon.py --phat-hanh   # đúng quyết định thương hiệu, đủ giấy phép
python3 build/kiem_cong_khai.py           # không lộ bí mật hay thông tin nội bộ
```

`kiem_cong_khai.py` cần tệp nguồn gốc `rd.tgz`, `hbb.tgz` trong `VIETDESK_GOC/goc`, cùng `may-chu/.env` và tệp biến build. Máy không có hai tệp sau thì thêm `--khong-co-bi-mat`.

Chỉ dùng `build/kiem_goi.py` khi kiểm tra **gói có nhúng cấu hình riêng**. Trên Linux hoặc WSL, ví dụ sau chỉ kiểm tra gói Ubuntu. Thư mục đầu ra phải chứa đúng một gói phù hợp.

```bash
python3 build/kiem_goi.py ~/vd-ra --bien ~/bien-build.env --chi deb
```

Trước khi gửi gói cho người khác, hãy thử cài, mở phiên có sự đồng ý, ngắt kết nối và quay lui trên máy thử. Ghi rõ mã commit, nền tảng, cách xác minh và giới hạn còn lại.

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

VietDesk is an independently maintained modification of [RustDesk](https://github.com/rustdesk/rustdesk) 1.5.5. It supports self-hosted remote assistance on Windows x64, Ubuntu x86_64 and Android arm64. Use it only with permission. VietDesk is unaffiliated with RustDesk and Purslane Tech.

The client has separate package identifiers, settings, services and device IDs so that it can coexist with RustDesk. A public build has no preset server. Both endpoints need compatible server settings. The client uses `hbbs` for discovery and can connect directly or use `hbbr` for relay. Automatic update checks are disabled. Windows installers are unsigned. Apple builds are experimental.

### Try the source checks

Clone this repository, enter the project directory and follow [the three local checks](CONTRIBUTING.md). They require Python and Bash. No server or signing key is needed. See the [change history](CHANGELOG.md) to distinguish VietDesk work from the upstream baseline.

### Build an Ubuntu package

Use a dedicated Ubuntu 22.04 x86_64 build environment with sudo access. Review the [tool installer](build/linux/cai-cong-cu.sh) first. It installs packages and downloads build dependencies. Run these commands from the repository root.

```bash
bash build/linux/cai-cong-cu.sh
bash build/linux/sinh-bridge.sh app ~/vd-bridge
VIETDESK_CONG_KHAI=1 bash build/linux/build-deb.sh app ~/vd-bridge ~/vd-ra
```

Inspect the package under `~/vd-ra` before installation. Keep the generated bridge for Android and Windows builds. The scripts in `cai-ubuntu/` target specific package names and checksums and require a configured server. They are separate from the general build process.

For a private configuration, supply the server address and its public key together. Treat embedded settings as visible to anyone with the installer. Keep signing keys and private server keys outside this repository.

[Contributing](CONTRIBUTING.md) · [Private security reports](SECURITY.md) · [AGPL-3.0](LICENCE) · [Attribution](NOTICE.md)
