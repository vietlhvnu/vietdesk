"""Kiểm cây nguồn VietDesk theo 9 quyết định thương hiệu. Chỉ dùng thư viện chuẩn.

    python kiem_nguon.py [thư mục nguồn]     # mặc định: ./app cạnh thư mục build
    python kiem_nguon.py --phat-hanh         # trước khi phát cho người khác: việc đang hoãn cũng là hỏng
    python kiem_nguon.py --in-bam            # in băm hiện tại của các tệp/đoạn được ghim

Thoát 0 khi mọi mục đạt, 1 khi có mục hỏng.
"""
import hashlib
import re
import sys
from pathlib import Path

BUILD = Path(__file__).resolve().parent
CO = {"--phat-hanh", "--in-bam"}
DOI_SO = [a for a in sys.argv[1:] if a not in CO]
APP = Path(DOI_SO[0]).resolve() if DOI_SO else BUILD.parent / "app"
PHAT_HANH = "--phat-hanh" in sys.argv
HOAN = []

LOI = []
MUC = ""
BO_DEM = {}


def loi(thong_bao):
    LOI.append((MUC, thong_bao))


def doc(duong):
    if duong not in BO_DEM:
        p = APP / duong
        if not p.is_file():
            loi(f"thiếu tệp {duong}")
            BO_DEM[duong] = ""
        else:
            BO_DEM[duong] = p.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
    return BO_DEM[duong]


def co(duong, mau, ly_do):
    if not re.search(mau, doc(duong), re.M | re.S):
        loi(f"{duong}: {ly_do}")


def khong(duong, mau, ly_do):
    if re.search(mau, doc(duong), re.M | re.S):
        loi(f"{duong}: {ly_do}")


def bam(du_lieu):
    return hashlib.sha256(du_lieu.replace(b"\r\n", b"\n")).hexdigest()


def khoi(duong, dau, cuoi):
    """Đoạn từ mốc dau tới mốc cuoi (không gồm cuoi)."""
    s = doc(duong)
    a = s.find(dau)
    z = s.find(cuoi, a + len(dau)) if a >= 0 else -1
    if a < 0 or z < 0:
        loi(f"{duong}: không thấy đoạn {dau!r}")
        return ""
    return s[a:z]


CFG = "libs/hbb_common/src/config.rs"


# ------------------------------------------------------------------ 1. tên
def qd1_ten():
    co(CFG, r'APP_NAME: RwLock<String> = RwLock::new\("VietDesk"\.to_owned\(\)\)', "APP_NAME phải là VietDesk")
    for d in ("flutter/linux/CMakeLists.txt", "flutter/windows/CMakeLists.txt"):
        co(d, r'^set\(BINARY_NAME "vietdesk"\)', "BINARY_NAME phải là vietdesk")
    co("flutter/linux/CMakeLists.txt", r'^set\(APPLICATION_ID "vn\.settle\.vietdesk"\)', "GApplication ID trùng RustDesk")
    for ten, gia_tri in (("ProductName", "VietDesk"), ("OriginalFilename", "vietdesk.exe")):
        co("flutter/windows/runner/Runner.rc", rf'VALUE "{ten}", "{re.escape(gia_tri)}"', f"{ten} sai")
        for d in ("Cargo.toml", "libs/portable/Cargo.toml"):
            co(d, rf'^{ten} = "{re.escape(gia_tri)}"', f"{ten} sai")
    co("flutter/windows/runner/main.cpp", r'app_name = L"VietDesk"', "tên cửa sổ mặc định sai")
    a = re.search(r'kWindowClassName\[\] = L"(\w+)"', doc("flutter/windows/runner/win32_window.cpp"))
    b = re.search(r'FLUTTER_RUNNER_WIN32_WINDOW_CLASS: &\'static str = "(\w+)"', doc("src/platform/windows.rs"))
    if not (a and b and a[1] == b[1] and a[1] != "FLUTTER_RUNNER_WIN32_WINDOW"):
        loi("window class phải riêng và giống nhau giữa runner và windows.rs")
    khong("src/platform/windows.rs", r"54E86BC2-6C85-41F3-A9EB-1A94AC9B1F93",
          "còn khoá gỡ cài đặt đời cũ của RustDesk, sẽ cài đè vào thư mục RustDesk")
    for d in ("src/privacy_mode/win_topmost_window.rs", "libs/portable/src/main.rs"):
        khong(d, r"RuntimeBroker_rustdesk", "tiến trình broker trùng tên, taskkill sẽ giết của RustDesk")
    co("libs/portable/src/main.rs", r'APP_PREFIX: &str = "vietdesk"', "thư mục giải nén portable sai")
    khong("src/platform/windows.rs", r'starts_with\("rustdesk', "dọn tệp tạm đụng tệp của RustDesk")
    khong("src/server/dbus.rs", r"org\.rustdesk", "tên D-Bus trùng RustDesk")
    co("src/server/dbus.rs", r'DBUS_NAME: &str = "vn\.settle\.vietdesk"', "tên D-Bus sai")
    co("src/core_main.rs",
       r'args\[0\] == "--uninstall-amyuni-idd" \{[^}]*?if crate::platform::windows::is_service_registered\("RustDesk"\) \{[^}]*\} else \{[^}]*uninstall_driver\(\)',
       "gỡ VietDesk sẽ gỡ driver màn hình ảo mà RustDesk đang dùng")


# ------------------------------------------------------------------ 2. Android
def qd2_android():
    g = "flutter/android/app/build.gradle"
    co(g, r'applicationId "vn\.settle\.vietdesk"', "applicationId sai")
    co(g, r'namespace "com\.carriez\.flutter_hbb"', "namespace Kotlin phải giữ nguyên")
    m = "flutter/android/app/src/main/AndroidManifest.xml"
    co(m, r'android:label="VietDesk"', "nhãn ứng dụng sai")
    co(m, r'android:label="VietDesk Input"', "nhãn dịch vụ nhập liệu sai")
    co(m, r'android:scheme="vietdesk"', "URI scheme trùng RustDesk")
    khong(m, r'android:(name|authorities|scheme|label)="[^"]*(rustdesk|com\.carriez\.flutter_hbb\.DEBUG)', "định danh trùng RustDesk")
    khong("flutter/android/app/src/main/kotlin/com/carriez/flutter_hbb/BootReceiver.kt",
          r'"com\.carriez\.flutter_hbb\.', "action broadcast trùng RustDesk")
    co("flutter/android/app/src/main/res/values/strings.xml", r'name="app_name">VietDesk<', "app_name sai")


# ------------------------------------------------------------------ 3. phiên bản
def qd3_phien_ban():
    co("Cargo.toml", r'\A\[package\]\nname = "rustdesk"\nversion = "1\.5\.5"', "phải giữ phiên bản lõi 1.5.5")
    co("flutter/pubspec.yaml", r"^version: 1\.5\.5\+", "phải giữ phiên bản lõi 1.5.5")


# ------------------------------------------------------------------ 4. ID
def qd4_id():
    than = khoi(CFG, "fn get_auto_id()", "pub fn get_auto_password")
    if "vietdesk_id_from_mac(&ma.bytes())" not in than:
        loi("get_auto_id không dùng ID có trộn")
    co(CFG, r'const VIETDESK_ID_SALT: &\[u8\] = b"vietdesk";', "thiếu chuỗi trộn")
    ham = khoi(CFG, "fn vietdesk_id_from_mac", "\n}\n")
    for can in ("hasher.update(mac);", "hasher.update(VIETDESK_ID_SALT);", "& AUTO_ID_MASK",
                "if id == rustdesk_id_from_mac(mac)"):
        if can not in ham:
            loi(f"vietdesk_id_from_mac thiếu {can!r}")
    co(CFG, r"const AUTO_ID_MASK: u32 = 0x1FFFFFFF;", "khoảng ID khác bản gốc")
    # Giá trị vàng trong unit test phải đúng với SHA-256 tính độc lập ở đây.
    mac = bytes([0x02, 0x11, 0x22, 0x33, 0x44, 0x55])
    vang = int.from_bytes(hashlib.sha256(mac + b"vietdesk").digest()[:4], "big") & 0x1FFFFFFF
    t = doc(CFG)
    if f"assert_eq!(vietdesk_id_from_mac(&mac), {vang:_});" not in t:
        loi("unit test ID thiếu hoặc giá trị vàng sai")
    co(CFG, r"fn id_differs_from_rustdesk_and_stays_in_range", "thiếu unit test khác bản gốc/trong khoảng")


# ------------------------------------------------------------------ 5. máy chủ
def qd5_may_chu():
    for bien, env in (("VIETDESK_MAY_CHU", "VIETDESK_MAY_CHU"), ("RS_PUB_KEY", "VIETDESK_KHOA")):
        co(CFG, rf'const {bien}: &str = match option_env!\("{env}"\) \{{\s*Some\(v\) => v,\s*None => "",\s*\}};',
           f"{bien} phải lấy từ {env}, rỗng khi thiếu")
    co(CFG, r"pub const RENDEZVOUS_SERVERS: &\[&str\] = if VIETDESK_MAY_CHU\.is_empty\(\) \{\s*&\[\]\s*\} else \{\s*&VIETDESK_DANH_SACH\s*\};",
       "danh sách máy chủ chỉ được chứa VIETDESK_MAY_CHU")
    co(CFG, r"const VIETDESK_DANH_SACH: \[&str; 1\] = \[VIETDESK_MAY_CHU\];", "danh sách máy chủ lạ")
    co(CFG, r"if !rendezvous_server\.is_empty\(\) && !rendezvous_server\.contains\(':'\)",
       "máy chủ rỗng bị biến thành ':21116'")
    for p in ma_rust():
        s = bo_test(p.read_text(encoding="utf-8", errors="replace"))
        r = p.relative_to(APP).as_posix()
        if re.search(r"RENDEZVOUS_SERVERS\s*\[", s):
            loi(f"{r}: chỉ mục không canh trên danh sách máy chủ")
        for mau, ten in ((r"rs-ny|rs-sg|rs-cn", "máy chủ rendezvous của RustDesk"),
                         (r"OeVuKk5nlHiXp", "khoá công khai của RustDesk"),
                         (r"admin\.rustdesk\.com", "API server mặc định của RustDesk")):
            if re.search(mau, s):
                loi(f"{r}: còn {ten}")
    co("src/client.rs", r"if rendezvous_server\.is_empty\(\) \{\s*bail!\(\"server_not_configured_tip\"\);",
       "kết nối khi chưa có máy chủ phải báo người dùng")
    co("src/client.rs", r"let Some\(first\) = RENDEZVOUS_SERVERS\.first\(\) else", "nhánh 'public' chưa canh danh sách rỗng")
    d = "flutter/lib/desktop/pages/connection_page.dart"
    co(d, r"offstage:\s*!\(!_svcStopped\.value && _svcIsUsingPublicServer\.value\)", "câu nhắc chưa có máy chủ hiện sai lúc")
    co(d, r"_svcIsUsingPublicServer = false\.obs", "câu nhắc chưa có máy chủ chớp lên lúc mở ứng dụng")
    api = khoi("src/common.rs", "fn get_api_server_(", "pub fn is_public(")
    if not re.search(r'\n    "".to_owned\(\)\n\}', api):
        loi("get_api_server_ phải trả rỗng khi không có máy chủ")
    co("src/common.rs", r"pub fn using_public_server\(\) -> bool \{[^}]*RENDEZVOUS_SERVERS\.is_empty\(\)\s*&&",
       "máy chủ dựng sẵn bị coi là máy chủ công cộng")
    khong("src/ipc.rs", r"urls\.map\(", "IPC biến danh sách rỗng thành [\"\"]")
    co("src/ui_interface.rs", r'if rendezvous_servers\.is_empty\(\) \{\s*return "server_not_configured_tip";',
       "đổi ID khi không có máy chủ sẽ được chấp nhận mà không kiểm trùng")
    for d in ("src/lang/en.rs", "src/lang/vi.rs"):
        co(d, r'\("server_not_configured_tip", "[^"]+"\)', "thiếu câu báo người dùng")


    for can, ly_do in (
            (r"VIETDESK_MAY_CHU\.is_empty\(\) == RS_PUB_KEY\.is_empty\(\),", "máy chủ và khoá phải đi cùng nhau"),
            (r"RS_PUB_KEY\.is_empty\(\) \|\| khoa_hop_le\(RS_PUB_KEY\),", "khoá không được kiểm lúc build"),
            (r"may_chu_hop_le\(VIETDESK_MAY_CHU\),", "máy chủ không được kiểm lúc build"),
            (r"fn public_key_validation\(\)", "thiếu unit test cho hàm kiểm khoá")):
        co(CFG, can, ly_do)
    # Màn hình chính phải báo khi chưa cấu hình máy chủ, không đợi trạng thái ready.
    d = "flutter/lib/desktop/pages/connection_page.dart"
    w = khoi(d, "setupServerWidget() =>", "basicWidget() =>")
    if not re.search(r"offstage:\s*!\(!_svcStopped\.value && _svcIsUsingPublicServer\.value\),", w) or "SvcStatus" in w:
        loi(f"{d}: câu 'chưa có máy chủ' không hiện được")
    co("flutter/lib/models/server_model.dart",
       r"final noServer = await bind\.mainIsUsingPublicServer\(\);\s*if \(noServer != _noServerConfigured\) \{\s*_noServerConfigured = noServer;\s*notifyListeners\(\);",
       "mobile không theo dõi việc chưa có máy chủ")
    co("flutter/lib/mobile/pages/server_page.dart",
       r"Widget ConnectionStateNotification\(\) \{\s*if \(serverModel\.noServerConfigured\) \{.*?translate\('server_not_configured_tip'\)",
       "mobile không báo chưa có máy chủ")


# ------------------------------------------------------------------ 6. kiểm bản mới
def qd6_ban_moi():
    khong("libs/hbb_common/src/lib.rs", r"api\.rustdesk\.com", "còn URL hỏi bản mới của RustDesk")
    co("src/common.rs",
       r"pub async fn do_check_software_update\(\)[^{]*\{\n(?:\s*//[^\n]*\n)*\s*if is_custom_client\(\) \{\s*return Ok\(\(\)\);",
       "do_check_software_update phải thoát ngay (đường tự cập nhật đi qua đây)")
    co("src/common.rs", r'pub fn is_custom_client\(\) -> bool \{\s*get_app_name\(\) != "RustDesk"\s*\}',
       "is_custom_client bị đổi")
    co("flutter/lib/desktop/pages/desktop_setting_page.dart",
       r"isWindows && bind\.mainIsInstalled\(\) && !bind\.isCustomClient\(\)", "còn nút tự cập nhật")
    co("flutter/lib/mobile/pages/server_page.dart", r"int _countdown = 12;", "mất đếm ngược cảnh báo lừa đảo trên Android")
    khong("src/ipc.rs", r'name == "hide_cm" \{\s*value = if [^{]*is_custom_client',
          "mở thêm đường ẩn cửa sổ quản lý kết nối")


# ------------------------------------------------------------------ 7. Linux
def qd7_linux():
    co(CFG, r'#\[cfg\(target_os = "linux"\)\]\s*m\.insert\("allow-drm-capture"\.to_owned\(\), "Y"\.to_owned\(\)\);',
       "Linux chưa bật sẵn allow-drm-capture")
    co(CFG, r"DEFAULT_SETTINGS: RwLock<HashMap<String, String>> = RwLock::new\(vietdesk_default_settings\(\)\)",
       "giá trị mặc định không được nạp")
    d = "libs/scrap/src/common/drmtap_dl.rs"
    co(d, r'INSTALLED: &str = "/usr/lib/vietdesk/libdrmtap\.so\.0"', "đường dẫn DRM sai")
    khong(d, r"/usr/lib/rustdesk", "đường dẫn DRM đụng RustDesk")
    # Bản vá chỉ mở thêm một hàm của thư viện; mất nó thì máy vẫn chạy nhưng đổi màu chậm lại.
    co("build.py", r"libdrmtap-yuv420\.diff'\)\n +system2\(f'git -C \"\{src\}\" checkout -q -- \.'\)\n +system2\(f'git -C \"\{src\}\" apply \"\{patch\}\"'\)$", "build.py không áp bản vá libdrmtap")
    co(".github/patches/libdrmtap-yuv420.diff", r"^\+int drmtap_set_yuv420\(drmtap_ctx \*ctx, int on\);$", "bản vá libdrmtap thiếu hàm")
    co(d, r'b"drmtap_set_yuv420"', "không nạp hàm drmtap_set_yuv420")
    co("res/rustdesk.service", r"^ExecStart=/usr/bin/vietdesk --service$", "service sai")
    co("res/rustdesk.service", r"^PIDFile=/run/vietdesk\.pid$", "PIDFile sai")
    for f in ("res/DEBIAN/postinst", "res/DEBIAN/postrm", "res/DEBIAN/preinst", "res/DEBIAN/prerm",
              "res/rustdesk.service", "res/rustdesk.desktop", "res/rustdesk-link.desktop"):
        khong(f, r"(?i)rustdesk", "gói Linux còn đụng tên của RustDesk")
        khong(f, r"libsciter", "xoá tệp của gói khác")
    co("res/rustdesk-link.desktop", r"^MimeType=x-scheme-handler/vietdesk;", "URI scheme sai")
    b = khoi("build.py", "def generate_control_file(", "\ndef main():")
    for mau, ly_do in ((r"Package: vietdesk$", "tên gói sai"),):
        if not re.search(mau, b, re.M):
            loi(f"build.py: {ly_do}")
    if re.search(r"^(Conflicts|Replaces|Breaks|Provides):", b, re.M):
        loi("build.py: gói .deb không được Conflicts/Replaces/Breaks/Provides")
    for m in re.findall(r"""tmpdeb/[^\s'"]*rustdesk[^\s'"]*""", b):
        if not m.endswith("/lib/librustdesk.so"):
            loi(f"build.py: ghi vào đường dẫn của RustDesk: {m}")
    for can in ("tmpdeb/usr/lib/vietdesk/libdrmtap.so.0", "b'/usr/lib/vietdesk/libdrmtap.so.0'",
                "files/systemd/vietdesk.service", "applications/vietdesk.desktop",
                "applications/vietdesk-link.desktop", "apps/vietdesk.png", "apps/vietdesk.svg",
                "vietdesk-{version}-install.exe", "/vietdesk.exe'"):
        if can not in b:
            loi(f"build.py: thiếu {can}")


# ------------------------------------------------------------------ 8. biểu tượng, giới thiệu
BIEU_TUONG_GOC = {
    "flutter/android/app/src/main/res/drawable/floating_window.xml": "35a66b779662840b",
    "flutter/android/app/src/main/res/mipmap-hdpi/ic_launcher.png": "1f87822ca5d105f2",
    "flutter/android/app/src/main/res/mipmap-hdpi/ic_launcher_foreground.png": "b56e6e0d80632e83",
    "flutter/android/app/src/main/res/mipmap-hdpi/ic_launcher_round.png": "17404f48dde44f56",
    "flutter/android/app/src/main/res/mipmap-hdpi/ic_stat_logo.png": "84ed4f3e3573acd2",
    "flutter/android/app/src/main/res/mipmap-mdpi/ic_launcher.png": "e77a959f633cb389",
    "flutter/android/app/src/main/res/mipmap-mdpi/ic_launcher_foreground.png": "3e49431a00b64d65",
    "flutter/android/app/src/main/res/mipmap-mdpi/ic_launcher_round.png": "1ff98105d9548109",
    "flutter/android/app/src/main/res/mipmap-mdpi/ic_stat_logo.png": "fd13575b1671efaf",
    "flutter/android/app/src/main/res/mipmap-xhdpi/ic_launcher.png": "7e8a8559bf5b083a",
    "flutter/android/app/src/main/res/mipmap-xhdpi/ic_launcher_foreground.png": "514fed6c13844f24",
    "flutter/android/app/src/main/res/mipmap-xhdpi/ic_launcher_round.png": "4ae50cab870e3ef1",
    "flutter/android/app/src/main/res/mipmap-xhdpi/ic_stat_logo.png": "01c99be02130fcfd",
    "flutter/android/app/src/main/res/mipmap-xxhdpi/ic_launcher.png": "0bf118738de97fe1",
    "flutter/android/app/src/main/res/mipmap-xxhdpi/ic_launcher_foreground.png": "26b8ebab07d80a38",
    "flutter/android/app/src/main/res/mipmap-xxhdpi/ic_launcher_round.png": "974fa3c31a182539",
    "flutter/android/app/src/main/res/mipmap-xxhdpi/ic_stat_logo.png": "0af6cff7c507155a",
    "flutter/android/app/src/main/res/mipmap-xxxhdpi/ic_launcher.png": "9dae8dfd4067d434",
    "flutter/android/app/src/main/res/mipmap-xxxhdpi/ic_launcher_foreground.png": "18c515e1782ed11f",
    "flutter/android/app/src/main/res/mipmap-xxxhdpi/ic_launcher_round.png": "c8d702832d2e67a9",
    "flutter/android/app/src/main/res/mipmap-xxxhdpi/ic_stat_logo.png": "c35a371ed4be95d7",
    "flutter/assets/icon.svg": "4d6ecc2b45571382",
    "flutter/windows/runner/resources/app_icon.ico": "ad2212ac3c29ba60",
    "res/128x128.png": "7c5a9c6caf88923b",
    "res/128x128@2x.png": "550164bf8aa50ccd",
    "res/32x32.png": "1874500535461527",
    "res/64x64.png": "dd5445c7499499ad",
    "res/design.svg": "6c700c102c8b9733",
    "res/icon.ico": "2163f6a4a192e8dc",
    "res/icon.png": "5e59ade7f747b4cd",
    "res/logo-header.svg": "7ba554d8c5e231da",
    "res/logo.svg": "9d090a828bd2c8db",
    "res/mac-icon.png": "c47f8e1b1968b1a0",
    "res/mac-tray-dark-x2.png": "358ae6a7cd043c16",
    "res/mac-tray-light-x2.png": "30b914645edc7788",
    "res/scalable.svg": "fd74e32e142f06cc",
    "res/tray-icon.ico": "47c04c61824bfeb5",
}
LOGO_NHUNG_GOC = {"3961d90e5511d093", "b404893ab0d7e369"}


def qd8_bieu_tuong():
    for d, goc in BIEU_TUONG_GOC.items():
        p = APP / d
        if not p.is_file():
            loi(f"thiếu biểu tượng {d}")
        elif bam(p.read_bytes()).startswith(goc):
            loi(f"{d}: vẫn là biểu tượng của RustDesk")
    # Tệp mipmap mới thêm vào nguồn cũng phải nằm trong danh sách trên.
    for p in APP.glob("flutter/android/app/src/main/res/mipmap-*/*.png"):
        if p.relative_to(APP).as_posix() not in BIEU_TUONG_GOC:
            loi(f"{p.name}: biểu tượng chưa được kiểm")
    nhung = re.findall(r"data:image/png;base64,[A-Za-z0-9+/=]+", doc("src/ui.rs"))
    if len(nhung) != 2 or any(bam(x.encode())[:16] in LOGO_NHUNG_GOC for x in nhung):
        loi("src/ui.rs: còn logo RustDesk nhúng base64")
    lic = APP / "LICENCE"
    if not lic.is_file() or not bam(lic.read_bytes()).startswith("8486a10c4393cee1"):
        loi("LICENCE thiếu hoặc bị sửa")
    # Flutter đóng flutter/assets/ vào gói Android và Windows: bản sao phải y hệt bản gốc.
    for ten in ("LICENCE", "NOTICE.md"):
        a, b = APP / ten, APP / "flutter/assets" / ten
        if not (a.is_file() and b.is_file() and bam(a.read_bytes()) == bam(b.read_bytes())):
            loi(f"flutter/assets/{ten} thiếu hoặc khác {ten}: gói cài không mang đúng giấy phép")
    co("flutter/pubspec.yaml", r"^  assets:\n    - assets/$", "pubspec không đóng gói flutter/assets/")
    for mau in (r"RustDesk", r"1\.5\.5", r"Affero", r"Purslane"):
        co("NOTICE.md", mau, f"NOTICE thiếu {mau}")
    co("flutter/lib/consts.dart", r"^const String kVietDeskSourceUrl = '(https://[^'\s]+)?';", "thiếu hằng liên kết mã nguồn")
    if re.search(r"^const String kVietDeskSourceUrl = '';", doc("flutter/lib/consts.dart"), re.M):
        cau = "chưa có liên kết mã nguồn, bắt buộc trước khi phát cho người khác"
        if PHAT_HANH:
            loi(cau)
        else:
            HOAN.append(f"HOÃN 8: {cau}")
    co("flutter/lib/consts.dart", r"^const String kCoreVersion = '1\.5\.5';", "thiếu phiên bản lõi")
    w = khoi("flutter/lib/common.dart", "Widget vietDeskOrigin()", "Widget loadPowered(")
    for can in ("Text('${translate('powered_by_me')} $kCoreVersion'),\n      const Text('AGPL-3.0'),",
                "if (kVietDeskSourceUrl.isNotEmpty)"):
        if can not in w:
            loi(f"common.dart: vietDeskOrigin thiếu {can}")
    for d, n in (("flutter/lib/desktop/pages/desktop_setting_page.dart", 1),
                 ("flutter/lib/mobile/pages/settings_page.dart", 2)):
        if doc(d).count("vietDeskOrigin()") != n:
            loi(f"{d}: màn Giới thiệu thiếu ghi công RustDesk/AGPL")
    co("src/lang/vi.rs", r'\("powered_by_me", "Dựa trên RustDesk"\)', "thiếu câu 'Dựa trên RustDesk'")
    co("src/lang.rs",
       r'if s\.contains\("RustDesk"\)\s*&& !name\.starts_with\("upgrade_rustdesk_server_pro"\)\s*&& name != "powered_by_me"\s*\{',
       "thay tên sẽ xoá mất ghi công")
    b = doc("build.py")
    if b.count("system2('cp ../LICENCE ../NOTICE.md tmpdeb/usr/share/doc/vietdesk/')") != 2:
        loi("build.py: cả hai đường đóng deb phải kèm LICENCE và NOTICE.md")


# ------------------------------------------------------------------ 10. sống chung với RustDesk
# Ghim băm: regex không bắt được mọi cách viết làm VietDesk đụng tới RustDesk (mẫu pkill/kill rộng hơn,
# rm rộng hơn, hỏi service trả sai...). Đổi một tệp/đoạn dưới đây thì PHẢI đọc lại toàn bộ nó, chắc chắn
# không đụng gói, service, tiến trình, cấu hình, driver của RustDesk, rồi mới cập nhật băm
# (lấy băm mới bằng: python kiem_nguon.py --in-bam).
GHIM_TEP = {
    "res/DEBIAN/postinst": "a04303d343f6cbc584ef59a7ada88f6820899732a0213087baf68063e1cd441a",
    "res/DEBIAN/postrm": "730212c34d27c58c0a44b95ecd03245817d0dbbebd4f60a56e6f00a47c701617",
    "res/DEBIAN/preinst": "4d99fce65fd378c5bef1832f2599fd60c30e8f01f944b9613e813e8c0152ca30",
    "res/DEBIAN/prerm": "7700e81f38cc9624bf713dd4732c22ee0ed4b67be2d44ae038a9f3bd7f893d3b",
    "res/rustdesk.service": "8260b97d787a8670846dbc63a4f8527a0c462c31788ebcc41561188cd59c98d1",
    "res/rustdesk.desktop": "48daf91c8958e644591400496a54535344a64fd906005be4d2b86044c00e303d",
    "res/rustdesk-link.desktop": "549e7fd44154e5c75cba93ebbc3be3e0b22679380abcf76776fd33060e6531e5",
    "libs/remote_printer/src/lib.rs": "ae727ab523267edd978bc4568e6f2b638e5f91289ad0891cc68465646b66998b",
}
# tên: (tệp, mốc đầu, mốc cuối không gồm; None là hết tệp, băm)
GHIM_DOAN = {
    "linux: giết tiến trình --server": ("src/platform/linux.rs", "fn stop_rustdesk_servers()", "fn should_start_server(", "9b118b5a157169b689004c1f1cd2a747da3d9aaa9d62106635801beac346ba17"),
    "linux: gỡ/cài/dừng service": ("src/platform/linux.rs", "pub fn uninstall_service(", "pub fn check_autostart_config", "e574c4a25bd3b071d55bf1c3e9a8f6a9fba787cd0df2d90cbb983e2c78fb2f91"),
    "windows: is_service_registered": ("src/platform/windows.rs", "// Không hỏi được trình quản lý service", "pub fn is_x64(", "08a5da5f20259b6e0dad1dcbd87f7fa94a47dff31fe936b59483637f3b526389"),
    "core_main: gỡ driver màn hình ảo": ("src/core_main.rs", 'args[0] == "--uninstall-amyuni-idd"', 'args[0] == "--install-remote-printer"', "eb19fd292dba699702eab6d74630abad1c322f6bf829518cfe24b6acb14e5785"),
    "core_main: gỡ máy in": ("src/core_main.rs", 'args[0] == "--uninstall-remote-printer"', '#[cfg(target_os = "macos")]', "7e42c0c30c20097dfb916d09d1c084c3aabcdcd348cdeeea99e06616ad397419"),
    "remote_printer: cài/gỡ": ("libs/remote_printer/src/setup/setup.rs", "pub fn install_update_printer(", None, "916b9ab59051cfba6ed5a836b4e8849b287d780312952867b915d42183784ca7"),
    "config: thư mục IPC (Unix)": (CFG, "fn ipc_parent_dir_for_uid(", "macro_rules! serde_field_string", "a1edc7b015cb22933b6c349b877e882279bce3fd1d41fe817a751d2276457a1e"),
    "config: đường IPC": (CFG, "pub fn ipc_path(postfix: &str)", "pub fn icon_path()", "86b22fa82495c411d3d35932c5275ac5145878f3a3a4091429d6e69f29bef4e3"),
    "config: kiểm máy chủ và khoá": (CFG, "const fn may_chu_hop_le", "fn vietdesk_default_settings", "1445ef657bb90e61143a3ed5509284dbf4b0bf02f72820a0eb048e8e33705991"),
    "common: custom.txt": ("src/common.rs", "pub fn load_custom_client()", "pub fn is_empty_uni_link(", "ec27b3700ef027d5f95b4b309ea79de36b0a8b69c1e252b6825e232f60704b2f"),
}
# Mọi đích taskkill được phép trong windows.rs: đều suy từ tên ứng dụng.
TASKKILL_DUOC = {"{process_exe}", "{broker_exe}", "{app_name}.exe{filter}", "{}"}


def noi_dung_ghim(tep, dau, cuoi):
    if cuoi is not None:
        return khoi(tep, dau, cuoi)
    s = doc(tep)
    a = s.find(dau)
    if a < 0:
        loi(f"{tep}: không thấy đoạn {dau!r}")
        return ""
    return s[a:]


def bam_hien_tai():
    for d in GHIM_TEP:
        p = APP / d
        yield d, bam(p.read_bytes()) if p.is_file() else ""
    for ten, (tep, dau, cuoi, _) in GHIM_DOAN.items():
        yield ten, bam(noi_dung_ghim(tep, dau, cuoi).encode())


def qd10_song_chung():
    cu = {**GHIM_TEP, **{k: v[3] for k, v in GHIM_DOAN.items()}}
    for ten, moi in bam_hien_tai():
        if moi != cu[ten]:
            loi(f"{ten}: nội dung đổi so với bản đã rà (xem chú thích GHIM)")
    co("src/core_main.rs",
       r'remote_printer::uninstall_printer\(\s*&crate::get_app_name\(\),\s*crate::platform::windows::is_service_registered\("RustDesk"\),\s*\);',
       "gỡ VietDesk sẽ xoá driver máy in mà RustDesk đang dùng")
    dich = set(re.findall(r"taskkill /F /IM ([^\s\"\\]+)", doc("src/platform/windows.rs")))
    if dich - TASKKILL_DUOC:
        loi(f"src/platform/windows.rs: taskkill nhắm đích lạ {sorted(dich - TASKKILL_DUOC)}")
    for p in sorted((APP / "res/DEBIAN").glob("*")):
        if b"\r" in p.read_bytes():
            loi(f"res/DEBIAN/{p.name}: có ký tự CR, dpkg sẽ không chạy được")
    s = "libs/remote_printer/src/setup/setup.rs"
    co(s, r"if !keep_driver \{\s*allow_err!\(uninstall_driver\(&rd_printer_driver_name\)\);\s*\}",
       "driver máy in dùng chung bị gỡ kể cả khi còn RustDesk")
    if doc(s).count("uninstall_driver(&rd_printer_driver_name)") != 1:
        loi(f"{s}: chỉ được gỡ driver ở một chỗ, có canh keep_driver")
    l = "src/lan.rs"
    m = re.search(r"^const VIETDESK_LAN_PORT: u16 = (\d+);", doc(l), re.M)
    if not m or 21114 <= int(m[1]) <= 21119:
        loi(f"{l}: cổng dò LAN phải riêng, ngoài 21114-21119")
    co(l, r"SocketAddr::from\(\(\[0, 0, 0, 0\], VIETDESK_LAN_PORT\)\)", "bên nghe không dùng cổng riêng")
    co(l, r"SocketAddr::from\(\(\[255, 255, 255, 255\], VIETDESK_LAN_PORT\)\)", "bên gửi không dùng cổng riêng")
    khong(l, r"RENDEZVOUS_PORT|get_broadcast_port", "còn cổng dò LAN của RustDesk")


# ------------------------------------------------------------------ 11. cấu hình ký bằng khoá RustDesk
def qd11_cau_hinh():
    co("src/common.rs",
       r'pub fn read_custom_client\(_config: &str\) \{\s*log::warn!\("Custom client config is not supported, ignored"\);\s*\}',
       "custom.txt ký bằng khoá RustDesk vẫn đổi được cấu hình")
    khong("src/common.rs", r"5Qbwsde3unUcJBtrx9ZkvUmwFNoExHzpryHuPUdqlWM", "còn khoá ký custom.txt của RustDesk")
    khong("src/custom_server.rs", r"sign::|const PK\b|PublicKey", "tên tệp exe vẫn nhận chữ ký của RustDesk")


# ------------------------------------------------------------------ 9. bí mật
IP_GOC = set("""01eff95b07 0546412d61 128aa678a5 12ca17b49a 19e3625597 26702f5a55 28f86f6520 32a5baf72f
37d7a80604 4088220d56 4cb92b6505 6694f83c9f 67e0142bdc 7607eb85d4 7e98fe6e1e 805ebf201c 8819ee3094
8c143b62bb 92b0b49676 9b702ec5f2 9bfa0b0bc6 9cfa701d59 a18544f33e a1ceb3dc7b cb5f37b476 cdd7d71747
debded7364 e02faa1220 e0e02f8dea e51d9e1ab0 efb7a11987 f1412386aa f33a774ede f45462bf3c f504734412
faf41c3700""".split())
KHOA_RIENG_GOC = {"libs/hbb_common/tests/data/websocket-key.pem"}
BO_QUA = {".git", "target", "node_modules", ".dart_tool", "__pycache__"}


# Địa chỉ mã nguồn công khai (AGPL bắt buộc nêu). Chỉ đúng chuỗi này được miễn mục "tên miền nội bộ".
LIEN_KET_NGUON = rb"https://github\.com/vietlhvnu/vietdesk(?![\w/-]|\.\w)"


def qd9_bi_mat():
    goc = [APP] + ([BUILD / "bieu-tuong"] if APP == BUILD.parent / "app" else [])
    tep = [p for g in goc for p in g.rglob("*") if p.is_file() and not BO_QUA & set(p.parts)]
    if APP == BUILD.parent / "app":
        tep.append(Path(__file__).resolve())
    for p in tep:
        r = p.relative_to(APP).as_posix() if APP in p.parents else "build/" + p.name
        if re.search(r"\.(jks|keystore|p12|pfx)$|^key\.properties$|^\.env(\..*)?$", p.name):
            loi(f"{r}: tệp bí mật trong nguồn")
        t = p.read_bytes()
        if re.search(rb"-----BEGIN [A-Z ]*PRIVATE KEY-----\s*[\r\n]+[A-Za-z0-9+/]{16}", t) and r not in KHOA_RIENG_GOC:
            loi(f"{r}: khoá riêng")
        if re.search(rb"VIETDESK_(KHOA|MAY_CHU)\s*[=:]\s*[\"']?(?!\$)[A-Za-z0-9+/]{2,}[.=A-Za-z0-9+/:-]{6,}", t):
            loi(f"{r}: gán sẵn giá trị VIETDESK_KHOA/VIETDESK_MAY_CHU")
        if re.search(rb"[A-Za-z0-9-]+\.settle\.vn", re.sub(LIEN_KET_NGUON, b"", t)):
            loi(f"{r}: tên miền nội bộ")
        for ip in re.findall(rb"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])", t):
            if p.suffix == ".svg" or p == Path(__file__).resolve():
                continue
            if hashlib.sha256(ip).hexdigest()[:10] not in IP_GOC:
                loi(f"{r}: địa chỉ IP không có trong bản gốc")


# ------------------------------------------------------------------ chuỗi "rustdesk" người dùng thấy
# (mẫu tệp, mẫu chuỗi, lý do). Chuỗi nào không khớp dòng nào là hỏng.
CHO_PHEP = [
    (r".", r"^librustdesk(\.(so|dll|dylib))?$|/lib/librustdesk\.so|librustdesk\.(so|dll)|liblibrustdesk", "tên thư viện nội bộ, giữ để giảm rủi ro"),
    (r"^Cargo\.toml$", r'^name = "librustdesk"$', "tên thư viện nội bộ, giữ để giảm rủi ro"),
    (r"^build\.py$", r"based on RustDesk, AGPL-3\.0", "ghi công bắt buộc"),
    (r"^build\.py$", r"RustDesk\.app|rustdesk\.dmg|RustDesk Installer", "đóng gói macOS, ngoài phạm vi"),
    (r"lib/common\.dart$", r"DISABLE_RUSTDESK_RESTORE_WINDOW_POSITION|rustDeskWinManager", "biến môi trường và log nội bộ"),
    (r"client/io_loop\.rs$", r"^upgrade_remote_rustdesk_client_to_\{1\.3\.9\}_tip$", "khoá dịch, translate() thay tên lúc hiển thị"),
    (r"platform/linux\.rs$", r"__RUSTDESK_SUDO_E_TEST_", "biến thử nội bộ của sudo"),
    (r"platform/windows(\.rs|/installer_)", r"failed to find rustdesk main window|RUSTDESK_MSI_EXIT_CODE|:rustdesk_install|RUSTDESK_INSTALL_EXIT_CODE|^rustdesk(-(cancel|copy|staging|install|handoff)-\{\})?$|rustdesk_installer_acl_", "log, biến batch và thư mục tạm có hậu tố ngẫu nhiên"),
    (r".", r"rustdesk_core_main|get_rustdesk_app_name|rustdesk_is_disable_installation", "ký hiệu FFI nội bộ"),
    (r".", r"github\.com/rustdesk", "liên kết tới mã nguồn/issue gốc"),
    (r".", r"rustdesk\.com/docs/", "tài liệu kỹ thuật của dự án gốc, chưa có tài liệu riêng"),
    (r".", r"org\.rustdesk\.rustdesk/(host|side_buttons)", "MethodChannel trong cùng tiến trình"),
    (r".", r"/@rustdesk/", "đường dẫn ảo trong giao thức tệp Android, đổi là lệch với máy bên kia"),
    (r".", r"^RUSTDESK_[A-Z_]+$|%RUSTDESK_OUTPUT_DIR%|RUSTDESK_(APPNAME|DRM|FORCED)", "biến môi trường nội bộ"),
    (r"lib/common\.dart$", r"^https://rustdesk\.com$", "liên kết ghi công 'Dựa trên RustDesk'"),
    (r"lib/common\.dart$", r"Ignore rustdesk://|Start closing RustDesk", "chỉ ghi log gỡ lỗi"),
    (r"lib/common/widgets/(dialog|login)\.dart$", r"^rustdesk$|verify_rustdesk_password_tip", "mã nhà cung cấp đăng nhập / khoá dịch"),
    (r"lib/consts\.dart$", r"^rustdesk_virtual_displays$", "khoá giao thức"),
    (r"lib/desktop/pages/desktop_home_page\.dart$", r"^rustdesk$|rustdesk\.com/download", "thẻ cập nhật, ẩn với bản VietDesk (isCustomClient)"),
    (r"lib/mobile/pages/connection_page\.dart$", r"rustdesk\.com/download", "thẻ cập nhật, ẩn với bản VietDesk (isCustomClient)"),
    (r"lib/.*\.dart$", r"^(About RustDesk|RustDesk storage|Keep RustDesk background service|upgrade_rustdesk_server_pro_to_\{1\.1\.10\}_tip)$", "khoá dịch, translate() thay tên lúc chạy"),
    (r"lib/mobile/pages/home_page\.dart$", r"^rustdesk://", "chỉ dùng cho bản web, ngoài phạm vi"),
    (r"lib/models/model\.dart$", r"^rustdesk_idd$", "định danh trình điều khiển màn hình ảo"),
    (r"lib/models/rustdesk_terminal\.dart$", r"\[RustDeskTerminal\]", "chỉ ghi log gỡ lỗi"),
    (r"FloatingWindowService\.kt$", r"^Show RustDesk$", "khoá dịch, translate() thay tên lúc chạy"),
    (r"(MainActivity|DocumentTree)\.kt$", r"^\.rustdesk-", "tệp tạm ẩn khi nhập tệp"),
    (r"ffi\.kt$", r"^rustdesk$", "tên thư viện nội bộ"),
    (r"CMakeLists\.txt$", r"RUSTDESK_LIB|librustdesk|rustdesk lib build type", "biến CMake trỏ thư viện nội bộ"),
    (r"runner/(main|flutter_window)\.cpp$", r"rustdesk: Flutter window|Failed to get rustdesk_core_main", "chỉ ghi log gỡ lỗi"),
    (r"Runner\.rc$|Cargo\.toml$", r"Based on RustDesk, AGPL-3\.0", "ghi công bắt buộc"),
    (r"^Cargo\.toml$|^libs/.*/Cargo\.toml$", r'^(name|default-run) = "rustdesk(-portable-packer)?"$|authors = |rustdesk-org|branch = "rustdesk', "tên crate và nguồn phụ thuộc"),
    (r"^build\.py$", r"rustdesk-org|librustdesk|target.release.rustdesk|rustdesk-portable-packer|res/rustdesk|\.\./res/rustdesk|rustdesk captures|rustdesk dlopens|rustdesk#|rustdesk never", "tên crate/tệp nguồn khi build"),
    (r"\.rs$", r"^RustDesk placeholder to clear the file clipboard$|^dyn\.com\.rustdesk\.owner$|rustdesk_clipboard|\.rustdesk_", "định dạng clipboard nội bộ"),
    (r"\.rs$", r"RustDesk (cannot reach|could not)", "thông báo lỗi, translate() thay tên lúc hiển thị"),
    (r"\.rs$", r"RustDeskIddDriver|RustDeskPrinterDriver|RustDesk v4 Printer Driver|^rustdesk_idd$|rustdesk_virtual_displays", "trình điều khiển đã ký của dự án gốc, không đổi được"),
    (r"privacy_mode/win_topmost_window\.rs$", r"^RustDeskPrivacyWindow(Class)?$", "lớp cửa sổ do WindowInjection.dll của dự án gốc tạo"),
    (r"src/core_main\.rs$", r"^RustDesk$|^RustDesk is installed, keep the shared", "hỏi service RustDesk để giữ driver dùng chung"),
    (r"src/(common|lang)\.rs$", r"^RustDesk$|^upgrade_rustdesk_server_pro$", "so tên để nhận bản đổi thương hiệu"),
    (r"src/common\.rs$", r"rustdesk\.com$|^\.rustdesk\.com$|^rustdesk$|Not a RustDesk|not a RustDesk release", "chặn gửi dữ liệu tới máy chủ RustDesk / kiểm URL bản mới đã tắt"),
    (r"src/(updater|update_metadata|updater/artifact|manual_update)\.rs$|src/updater/", r"(?i)rustdesk", "đường cập nhật đã tắt ở do_check_software_update"),
    (r"src/(manual_update\.rs|platform/(macos|delegate).*)|src/platform/macos/", r"(?i)rustdesk", "macOS, ngoài phạm vi"),
    (r"platform/windows(/|\.rs)", r"rustdesk-sciter|^rustdesk\.exe$|test_rustdesk\.log|SOFTWARE\\+RustDesk|rustdesk-verified-|DeleteRustDesk|RustDesk\.exe|C:\\+Program Files\\+RustDesk", "đường Sciter/chứng chỉ thử/chú thích, không hiện cho người dùng"),
    (r"custom_server\.rs$|naming\.rs$", r"rustdesk-(host|licensed|custom_serverd|-)", "định dạng tên tệp cấu hình của dự án gốc"),
    (r"libs/portable/src/(main|bin_reader)\.rs$", r"^rustdesk(-verified-)?$", "dấu nội bộ của gói portable"),
    (r"server/terminal_service\.rs$", r"rustdesk_term_(in|out)_", "tên pipe có hậu tố ngẫu nhiên"),
    (r"server/connection\.rs$", r"RustDesk://FsJob//Printer/", "đường dẫn ảo trong giao thức"),
    (r"(ui_session_interface|ui_interface|client/screenshot|platform/linux|ipc/auth|ui_cm_interface)\.rs$", r"rustdesk[_-](printer|screenshot|tty-greeter|portable-helper|read_|validation)", "tệp tạm"),
    (r"ui_session_interface\.rs$", r"rustdesk --port-forward", "trợ giúp của giao diện Sciter"),
    (r"src/ui\.rs$", r"share/rustdesk", "đường dẫn thư viện Sciter, không build"),
    (r"rendezvous_mediator\.rs$", r"rustdesk --deploy", "log quản trị cho server Pro"),
    (r"libs/clipboard/", r"rustdesk-cliprdr-fs|fuse\.rustdesk|\.rustdesk_", "nhãn hệ tệp FUSE trong thư mục IPC riêng"),
    (r"libs/base/src/fs", r"rustdesk_(download|e2e|rename|digest|validation)", "tệp tạm của test"),
    (r"libs/hbb_common/src/lib\.rs$", r"^rustdesk-(client|server)$", "kiểu yêu cầu, không còn URL để gửi"),
    (r"libs/hbb_common/src/(config|socket_client)\.rs$", r"^rustdesk docs|rustdesk\.com(:80)?$", "khoá tra liên kết tài liệu / test"),
    (r"server/(dbus|uinput)\.rs$", r"RustDesk DBus Error", "log gỡ lỗi"),
    (r"libs/(remote_printer|virtual_display|scrap/examples)", r"(?i)rustdesk", "trình điều khiển và ví dụ của dự án gốc"),
]

TOKEN_RUST = re.compile(r'//[^\n]*|/\*.*?\*/|r(#*)"(.*?)"\1|"((?:\\.|[^"\\])*)"|\'(?:\\.|[^\'\\])\'', re.S)
TOKEN_C = re.compile(r'//[^\n]*|/\*.*?\*/|"((?:\\.|[^"\\\n])*)"|\'((?:\\.|[^\'\\\n])*)\'', re.S)


def bo_test(s):
    """Cắt phần unit test ở cuối tệp Rust."""
    s = s.replace("\r\n", "\n")
    m = re.search(r"^[ \t]*#\[cfg\((?:all\()?test\b[^\n]*\n(?:[ \t]*#\[[^\n]*\n)*[ \t]*(?:pub )?mod \w+ \{", s, re.M)
    return s[: m.start()] if m else s


def ma_rust():
    for g in ("src", "libs"):
        for p in (APP / g).rglob("*.rs"):
            r = p.relative_to(APP).as_posix()
            if r.startswith("src/lang/") or "/tests/" in r or re.search(r"tests?\.rs$", r):
                continue
            yield p


def chuoi_nguoi_dung_thay():
    for p in ma_rust():
        s = bo_test(p.read_text(encoding="utf-8", errors="replace"))
        for m in TOKEN_RUST.finditer(s):
            x = m.group(2) if m.group(2) is not None else m.group(3)
            if x is not None:
                yield p, x
    ds = [*APP.glob("flutter/lib/**/*.dart"), *APP.glob("flutter/android/app/src/main/**/*.kt"),
          *APP.glob("flutter/linux/*.cc"), *APP.glob("flutter/windows/runner/*.cpp")]
    for p in ds:
        r = p.relative_to(APP).as_posix()
        if "/web/" in r or "generated_" in r:
            continue
        for m in TOKEN_C.finditer(p.read_text(encoding="utf-8", errors="replace")):
            x = m.group(1) if m.group(1) is not None else m.group(2)
            if x is not None and not x.startswith("package:") and not x.endswith(".dart"):
                yield p, x
    khac = [APP / x for x in (
        "Cargo.toml", "libs/portable/Cargo.toml", "flutter/windows/runner/Runner.rc",
        "flutter/linux/CMakeLists.txt", "flutter/windows/CMakeLists.txt", "res/rustdesk.service",
        "res/rustdesk.desktop", "res/rustdesk-link.desktop", "res/DEBIAN/postinst", "res/DEBIAN/postrm",
        "res/DEBIAN/preinst", "res/DEBIAN/prerm", "flutter/android/app/src/main/AndroidManifest.xml",
        "flutter/android/app/src/main/res/values/strings.xml")]
    for p in khac:
        if p.is_file():
            for dong in p.read_text(encoding="utf-8", errors="replace").splitlines():
                if not dong.lstrip().startswith(("#", "<!--", "//")):
                    yield p, dong.strip()
    for dong in khoi("build.py", "def generate_control_file(", "\ndef main():").splitlines():
        if not dong.lstrip().startswith("#"):
            yield APP / "build.py", dong.strip()


def qd_chuoi():
    thay = set()
    for p, x in chuoi_nguoi_dung_thay():
        if not re.search(r"(?i)rustdesk", x):
            continue
        r = p.relative_to(APP).as_posix()
        if not any(re.search(t, r) and re.search(c, x) for t, c, _ in CHO_PHEP):
            thay.add(f"{r}: {x[:110]!r}")
    for t in sorted(thay):
        loi(t)


def main():
    global MUC
    if not (APP / "Cargo.toml").is_file():
        print(f"Không thấy cây nguồn: {APP}")
        return 1
    if "--in-bam" in sys.argv:
        for ten, h in bam_hien_tai():
            print(f"{h}  {ten}")
        return 0
    muc = [("1 tên", qd1_ten), ("2 Android", qd2_android), ("3 phiên bản", qd3_phien_ban), ("4 ID", qd4_id),
           ("5 máy chủ", qd5_may_chu), ("6 bản mới", qd6_ban_moi), ("7 Linux", qd7_linux),
           ("8 biểu tượng, giới thiệu", qd8_bieu_tuong), ("9 bí mật", qd9_bi_mat),
           ("10 sống chung với RustDesk", qd10_song_chung), ("11 cấu hình của RustDesk", qd11_cau_hinh),
           ("chuỗi 'rustdesk' còn lại", qd_chuoi)]
    for MUC, ham in muc:
        truoc = len(LOI)
        ham()
        n = len(LOI) - truoc
        print(f"{'ĐẠT ' if n == 0 else 'HỎNG'}  {MUC}" + (f" ({n})" if n else ""))
    for m, t in LOI[:80]:
        print(f"  [{m}] {t}")
    if len(LOI) > 80:
        print(f"  ... còn {len(LOI) - 80} lỗi")
    for h in HOAN:
        print(h)
    return 1 if LOI else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
