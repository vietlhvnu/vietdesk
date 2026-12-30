# Đóng góp cho VietDesk

[English](#english) · [Hướng dẫn build](README.md#build) · [Báo lỗi bảo mật](SECURITY.md)

Bạn có thể bắt đầu bằng cách kiểm tra hướng dẫn trên một máy sạch hoặc viết một ca kiểm thử cho lỗi đã gặp. Dùng thiết bị của bạn hoặc thiết bị bạn được phép thử.

## Chọn việc cần làm

| Khi gặp vấn đề | Nơi bắt đầu |
|---|---|
| Không mở được phiên | Ghi hệ điều hành hai đầu, phiên bản, bước đầu tiên không thành công và thông báo đã ẩn thông tin riêng. |
| Hình không thay đổi trên Ubuntu | Ghi loại GPU, phiên bản trình điều khiển, độ phân giải, màn hình có xoay hay không và thời điểm xảy ra. |
| Lỗi khi tạo gói | Ghi tên script, hệ điều hành và bước lỗi. Chỉ cho biết có nhúng máy chủ hay không. |
| Muốn đổi hành vi | Mô tả việc bạn cần làm, cách hiện tại và ví dụ cho thấy thay đổi đạt yêu cầu. |

Báo lỗi thông thường trong mục **Issues**. Nếu có nguy cơ lộ dữ liệu hoặc truy cập trái phép, dùng [kênh báo riêng](SECURITY.md). Không đính kèm cấu hình, ảnh màn hình chưa che hoặc toàn bộ nhật ký.

## Chạy kiểm tra trước khi sửa

Dùng Python 3.10 trở lên và Bash trên Ubuntu. Trên Windows, dùng Git for Windows cài ở đường dẫn mặc định và thay `python3` bằng `python`. Chạy từ gốc kho.

```bash
python3 -X utf8 build/kiem_nguon.py --phat-hanh
python3 -X utf8 build/tests/test_build.py
python3 -X utf8 build/tests/test_packages.py
```

Lệnh đầu kiểm tra các quy tắc đặt tên, cấu hình và đóng gói. Hai lệnh sau chạy thử với dữ liệu giả trong thư mục tạm. Mỗi lệnh phải trả mã 0. Nếu gặp lỗi trước khi sửa, ghi lại mã commit và kết quả để người khác phân biệt lỗi cũ với thay đổi mới.

## Chọn kiểm thử theo phần đã sửa

- **Cấu hình build.** Thử cả bản công khai và bản có cấu hình riêng bằng giá trị giả. Bản công khai phải bỏ biến kế thừa. Bản riêng thiếu một trong hai giá trị phải dừng.
- **Kiểm gói.** Gõ sai tên định dạng phải trả mã 2. Chọn đúng định dạng nhưng thiếu gói phải trả mã 1. Các bài kiểm thử này không ký hoặc cài phần mềm.
- **Lõi Rust.** Sau khi chuẩn bị môi trường Linux theo README, chạy bài kiểm thử bên dưới. Đổi tên `review` nếu thư mục làm việc đó đã được sử dụng. Script đồng bộ lại cây tạm và có thể xóa tệp trong cây đó.
- **Cài đặt hoặc chụp màn hình.** Thử trên máy riêng có cách khôi phục độc lập. Ghi kết quả trước và sau khi đổi phiên bản, kể cả chức năng nào chưa thử được.

```bash
bash build/linux/kiem-thu.sh app review
```

Khi có đủ bộ công cụ, thư viện và bridge tương ứng, dùng lệnh dưới để kiểm tra thêm đường chụp màn hình Linux.

```bash
bash build/linux/kiem-thu.sh app review ~/vd-bridge
```

## Gửi thay đổi

1. Tạo nhánh từ `main`. Giữ thay đổi đủ nhỏ để người khác có thể kiểm tra từng phần.
2. Với lỗi đã biết, thêm ca kiểm thử thất bại ở bản cũ và đạt sau khi sửa. Nếu chỉ kiểm tra thủ công được, ghi các bước và kết quả quan sát.
3. Chạy `git diff --check`. Rà cả tệp mới. Không đưa khoá, ID thiết bị, địa chỉ riêng hoặc gói do bạn tự ký vào kho.
4. Mở pull request. Nêu thay đổi xuất phát từ đâu, ảnh hưởng đến ai và cách quay lại nếu có lỗi. Ghi rõ phần kế thừa từ dự án khác để người duyệt đối chiếu.

## English

Start with a reproducible bug, a small test or a correction to the build guide. For a connection issue, identify the controller and the remote operating system, their versions and the first step that failed. Remove hostnames, device IDs, credentials and personal data. Report sensitive issues through [SECURITY.md](SECURITY.md).

Run the three Python commands above at the repository root. They need Python 3.10+ and Bash. On Windows, use Python and a default Git for Windows installation. These checks exercise build settings and package selection without installing a remote desktop client. For Rust changes, use the Linux test script after preparing the toolchain. Its optional bridge argument enables additional screen capture tests.

Submit a focused pull request against `main`. Include the result before and after the change, tests you could not run, upstream attribution and a rollback plan. Only test on devices you own or have permission to use.
