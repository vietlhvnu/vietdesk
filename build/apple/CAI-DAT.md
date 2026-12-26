# Cài VietDesk trên Mac và iPhone

Trạng thái: các bản này **chưa từng được build hay cài thử** trên máy Apple. Mã và workflow mới được kiểm tĩnh (`build/kiem_apple.py`). Dữ kiện lấy từ web có dẫn nguồn (đọc ngày 26/12/2026); chỗ ghi "chưa verify" là chưa có nguồn hoặc chưa thử.

## 1. Lấy bản cài

1. Mở kho trên GitHub, vào tab **Actions**, chọn **VietDesk Apple**, bấm **Run workflow**. Workflow phải nằm trên nhánh mặc định của kho.
2. Chờ chạy xong rồi tải ở mục **Artifacts** (giữ 7 ngày): `VietDesk-macos-aarch64` (Mac chip Apple), `VietDesk-macos-x86_64` (Mac Intel), `VietDesk-ios-unsigned`. Mỗi artifact là một tệp `.zip` bọc `.dmg` hoặc `.ipa`.

Ô **nhung_may_chu** mặc định tắt: bản build không có máy chủ, bạn nhập trong phần cài đặt mạng của ứng dụng (ID server và Key). Nếu muốn nhúng sẵn:

1. Tạo hai secret `VIETDESK_MAY_CHU` và `VIETDESK_KHOA` ở Settings > Secrets and variables > Actions.
2. Bật ô **nhung_may_chu** khi chạy.

Cân nhắc trước khi bật: artifact của kho công khai thì người có tài khoản GitHub tải được, và địa chỉ máy chủ cùng khoá công khai đọc ra được từ tệp chạy.

## 2. Mac (`.dmg`, ký ad-hoc)

1. Mở `.dmg`, kéo `VietDesk.app` vào `Applications`.
2. Mở VietDesk một lần cho macOS hiện cảnh báo. Vào **System Settings > Privacy & Security**, kéo xuống, bấm **Open Anyway**, rồi bấm **Open** ([Apple](https://support.apple.com/en-us/102445)).
3. Nếu macOS báo ứng dụng "bị hỏng" và không có nút Open Anyway, gỡ cờ cách ly (chỉ với bản do chính bạn build; chưa verify):

       xattr -dr com.apple.quarantine /Applications/VietDesk.app

4. Để máy Mac **bị điều khiển** được, cấp quyền trong Privacy & Security: **Screen Recording** (Ghi màn hình), **Accessibility** (Trợ năng), và **Input Monitoring** nếu ứng dụng đòi. Cấp xong thì thoát và mở lại ứng dụng.
5. Bấm cài dịch vụ trong ứng dụng nếu muốn điều khiển cả khi ở màn đăng nhập (cần mật khẩu quản trị). Dịch vụ mang tên `vn.settle.VietDesk_service` và `vn.settle.VietDesk_server`, không đè của RustDesk.

Giới hạn của chữ ký ad-hoc:

- Không công chứng (notarize), nên mỗi Mac mới đều phải bấm Open Anyway.
- Chữ ký đổi theo từng lần build, nên sau khi cập nhật có thể phải gỡ rồi cấp lại quyền Ghi màn hình và Trợ năng (chưa verify).
- Tự cập nhật không dùng được: VietDesk không kiểm bản mới; muốn lên bản mới thì tải `.dmg` mới.
- Mac Intel cần macOS 10.14 trở lên, Mac chip Apple cần 12.3 trở lên (theo cấu hình build).

## 3. iPhone, iPad (`.ipa` chưa ký, iOS 15 trở lên)

iPhone **chỉ điều khiển máy khác**, không bị điều khiển.

`.ipa` chưa ký không cài thẳng được: phải có công cụ ký lại bằng Apple ID của bạn.

| | Apple ID miễn phí | Apple Developer Program (99 USD/năm) |
|---|---|---|
| Hạn dùng mỗi lần cài | 7 ngày, hết hạn phải ký và cài lại | dài hơn, thường 1 năm (chưa verify) |
| Số ứng dụng tự cài trên một máy | tối đa 3 | không bị trần 3 (chưa verify) |
| App ID, thiết bị | tối đa 10 App ID, 3 thiết bị | theo hạn mức của chương trình (chưa verify) |
| Phát cho người khác | không | TestFlight hoặc Ad Hoc (chưa verify cho ứng dụng này) |

Nguồn: [so sánh tư cách thành viên](https://developer.apple.com/support/compare-memberships/), [phí đăng ký](https://developer.apple.com/support/enrollment/), [AltStore: hạn 7 ngày và 3 ứng dụng](https://faq.altstore.io/altstore-classic/your-altstore).

Cách cài bằng Apple ID miễn phí (chưa verify với ứng dụng này):

1. Cài [AltStore](https://altstore.io) hoặc [Sideloadly](https://sideloadly.io) trên máy tính (Windows hoặc Mac). Đây là công cụ bên thứ ba và sẽ hỏi Apple ID; nên dùng một Apple ID riêng.
2. Cắm iPhone, chọn tệp `.ipa`, đăng nhập để công cụ ký và cài.
3. Trên iPhone bật **Settings > Privacy & Security > Developer Mode** rồi khởi động lại (iOS 16 trở lên), và tin cậy hồ sơ nhà phát triển trong **Settings > General > VPN & Device Management** nếu được hỏi.

Có Mac thì có thể mở `flutter/ios/Runner.xcworkspace` bằng Xcode, chọn Team cá nhân rồi Run. Đường này cần build lõi Rust trước, và khả năng cao Personal Team từ chối quyền thông báo đẩy (`aps-environment`) trong `Runner.entitlements`; khi đó bỏ mục này ở mục Signing & Capabilities (chưa verify).

Có tài khoản trả phí: ký bằng chứng chỉ của bạn, điền `teamID` và `provisioningProfiles` vào `flutter/ios/exportOptions.plist`. Workflow hiện tại **không** ký bằng chứng chỉ nào.

## 4. Gỡ (Mac)

Gỡ dịch vụ trong ứng dụng trước, rồi kéo `VietDesk.app` vào Thùng rác. Cấu hình nằm ở `~/Library/Preferences/vn.settle.VietDesk/`.
