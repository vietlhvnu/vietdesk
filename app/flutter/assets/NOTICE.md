# VietDesk

VietDesk là bản sửa đổi của [RustDesk](https://github.com/rustdesk/rustdesk), lõi phiên bản 1.5.5,
kèm `libs/hbb_common` tại commit `4aa4ed26519b15ede45ca3fa5b955c687b4cd3ae`.

- Bản quyền mã gốc: Purslane Tech Pte. Ltd. và những người đóng góp cho RustDesk.
- Giấy phép: GNU Affero General Public License v3.0 (xem `LICENCE`). Bản sửa đổi giữ nguyên giấy phép.
- Mã nguồn VietDesk: <https://github.com/vietlhvnu/vietdesk>
- Thay đổi so với bản gốc (sửa ngày 26/12/2026): tên, biểu tượng, định danh gói, cách sinh ID, máy chủ mặc định
  đưa vào lúc build, tắt kiểm bản mới, bật sẵn chụp màn hình DRM trên Linux, cổng dò LAN riêng, không nhận cấu hình ký bằng
  khoá của RustDesk, màn Giới thiệu ghi công và liên kết mã nguồn, gói cài kèm `LICENCE` và `NOTICE.md`,
  thêm script build và script cài.

VietDesk không liên kết với RustDesk hay Purslane Tech.

## Build với máy chủ riêng

Đặt biến môi trường `VIETDESK_MAY_CHU` (host hoặc host:port) và `VIETDESK_KHOA` (khoá công khai của
máy chủ) lúc build. Phải đặt cả hai hoặc không đặt biến nào. Không đặt thì ứng dụng không có máy
chủ mặc định, người dùng tự nhập.
