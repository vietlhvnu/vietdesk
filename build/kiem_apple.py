"""Kiểm TĨNH phần macOS/iOS của VietDesk và workflow Apple. Không biên dịch gì.

    python kiem_apple.py [thư mục gốc kho]     # mặc định: thư mục cha của build/

Cần Pillow và PyYAML. Thoát 0 khi mọi mục đạt, 1 khi có mục hỏng.
"""
import json
import plistlib
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import yaml
from PIL import Image

GOC = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
APP = GOC / "app"
TEN, MA_GOI, SCHEME = "VietDesk", "vn.settle.vietdesk", "vietdesk"
NEN = (0x0B, 0x5D, 0x4E)
CAM = re.compile(r"(?i)rustdesk|carriez|purslane")
LOI = []


def can(dung, thong_bao):
    if not dung:
        LOI.append(thong_bao)


def doc(duong):
    return (APP / duong).read_text(encoding="utf-8").replace("\r\n", "\n")


def chuoi(x):
    """Mọi khoá và giá trị chuỗi trong một cây plist."""
    if isinstance(x, str):
        yield x
    elif isinstance(x, dict):
        for k, v in x.items():
            yield k
            yield from chuoi(v)
    elif isinstance(x, list):
        for v in x:
            yield from chuoi(v)


def doc_pbxproj(s):
    """Đọc plist kiểu cũ của Xcode; sai cú pháp thì ném lỗi."""
    tho = re.findall(r'"(?:\\.|[^"\\])*"|/\*.*?\*/|//[^\n]*|[{}()=;,]|[^\s{}()=;,"]+', s, re.S)
    t = [x for x in tho if not x.startswith(("/*", "//"))]
    i = 0

    def an(ky_vong=None):
        nonlocal i
        x = t[i]
        i += 1
        if ky_vong and x != ky_vong:
            raise ValueError(f"cần {ky_vong!r}, gặp {x!r} (token {i})")
        return x

    def gia_tri():
        x = an()
        if x == "{":
            d = {}
            while t[i] != "}":
                k = gia_tri()
                an("=")
                d[k] = gia_tri()
                an(";")
            an("}")
            return d
        if x == "(":
            ds = []
            while t[i] != ")":
                ds.append(gia_tri())
                if t[i] == ",":
                    an()
            an(")")
            return ds
        if x in "})=;,":
            raise ValueError(f"thừa {x!r} (token {i})")
        return x[1:-1] if x.startswith('"') else x

    kq = gia_tri()
    if i != len(t):
        raise ValueError("còn dữ liệu sau dấu đóng cuối")
    return kq


def kiem_plist():
    tep = [p for goc in ("flutter/macos", "flutter/ios") for p in (APP / goc).rglob("*")
           if p.suffix in (".plist", ".entitlements")
           and not {"Pods", "ephemeral", "build", ".symlinks"} & set(p.relative_to(APP).parts)]
    can(len(tep) >= 8, f"chỉ thấy {len(tep)} tệp plist/entitlements")
    for p in tep:
        ten = p.relative_to(APP).as_posix()
        try:
            d = plistlib.loads(p.read_bytes())
        except Exception as e:
            can(False, f"{ten}: không parse được ({e})")
            continue
        for c in chuoi(d):
            can(not CAM.search(c), f"{ten}: còn chuỗi {c!r}")

    for he in ("macos", "ios"):
        duong = f"flutter/{he}/Runner/Info.plist"
        d = plistlib.loads((APP / duong).read_bytes())
        url = d.get("CFBundleURLTypes", [{}])[0]
        can(url.get("CFBundleURLSchemes") == [SCHEME], f"{duong}: URL scheme phải là {SCHEME}")
        can(url.get("CFBundleURLName") == MA_GOI, f"{duong}: CFBundleURLName phải là {MA_GOI}")
        can(d.get("CFBundleIdentifier") == "$(PRODUCT_BUNDLE_IDENTIFIER)", f"{duong}: bundle ID phải lấy từ Xcode")
        for k in ("NSCameraUsageDescription",):
            can(bool(d.get(k)), f"{duong}: thiếu nhãn quyền {k}")
        if he == "ios":
            can(d.get("CFBundleName") == TEN and d.get("CFBundleDisplayName") == TEN, f"{duong}: tên phải là {TEN}")
        else:
            can(d.get("CFBundleName") == "$(PRODUCT_NAME)", f"{duong}: tên phải lấy từ PRODUCT_NAME")
            can(bool(d.get("NSMicrophoneUsageDescription")), f"{duong}: thiếu nhãn quyền micro")


def kiem_xcode():
    for he in ("macos", "ios"):
        duong = f"flutter/{he}/Runner.xcodeproj/project.pbxproj"
        try:
            doi_tuong = doc_pbxproj(doc(duong))["objects"]
        except Exception as e:
            can(False, f"{duong}: không parse được ({e})")
            continue
        cau_hinh = [o["buildSettings"] for o in doi_tuong.values() if o["isa"] == "XCBuildConfiguration"]
        ma = [c["PRODUCT_BUNDLE_IDENTIFIER"] for c in cau_hinh if "PRODUCT_BUNDLE_IDENTIFIER" in c]
        can(ma == [MA_GOI] * 3, f"{duong}: bundle ID {ma}, cần 3 lần {MA_GOI}")
        doi = {c[k] for c in cau_hinh for k in c if k.startswith("DEVELOPMENT_TEAM")}
        can(doi <= {""}, f"{duong}: còn team ký của người khác {doi}")
        san_pham = [o.get("path", "") for o in doi_tuong.values()
                    if o.get("explicitFileType") == "wrapper.application"]
        mong = f"{TEN}.app" if he == "macos" else "Runner.app"
        can(san_pham == [mong], f"{duong}: sản phẩm {san_pham}, cần {mong}")

    duong = "flutter/macos/Runner.xcodeproj/xcshareddata/xcschemes/Runner.xcscheme"
    ten = {e.get("BuildableName") for e in ET.fromstring((APP / duong).read_bytes()).iter("BuildableReference")}
    can(ten == {f"{TEN}.app"}, f"{duong}: BuildableName {ten}")

    cau = dict(re.findall(r"^(\w+)\s*=\s*(.*)$", doc("flutter/macos/Runner/Configs/AppInfo.xcconfig"), re.M))
    can(cau.get("PRODUCT_NAME") == TEN, "AppInfo.xcconfig: PRODUCT_NAME")
    can(cau.get("PRODUCT_BUNDLE_IDENTIFIER") == MA_GOI, "AppInfo.xcconfig: bundle ID")
    can("dựa trên RustDesk" in cau.get("PRODUCT_COPYRIGHT", "") and "AGPL-3.0" in cau.get("PRODUCT_COPYRIGHT", ""),
        "AppInfo.xcconfig: thiếu ghi công RustDesk, AGPL-3.0")

    xib = ET.fromstring((APP / "flutter/macos/Runner/Base.lproj/MainMenu.xib").read_bytes())
    mo_dun = [e.get("customModule") for e in xib.iter() if e.get("customModule")]
    can(mo_dun == [TEN, TEN], f"MainMenu.xib: customModule {mo_dun} phải trùng tên module {TEN}")
    for p in list((APP / "flutter/macos/Runner").rglob("*.xib")) + list((APP / "flutter/ios/Runner").rglob("*.storyboard")):
        for e in ET.fromstring(p.read_bytes()).iter():
            for k in ("title", "text", "toolTip", "placeholderString"):
                can(not CAM.search(e.get(k) or ""), f"{p.name}: còn chữ {e.get(k)!r}")

    for p in list((APP / "flutter/macos/Runner").glob("*.swift")) + list((APP / "flutter/ios/Runner").glob("*.swift")):
        for c in re.findall(r'"((?:\\.|[^"\\\n])*)"', p.read_text(encoding="utf-8")):
            # Hai định danh nội bộ phải khớp phía Dart/plugin, người dùng không thấy.
            if c not in ("RustDeskPlugin", "org.rustdesk.rustdesk/host"):
                can(not CAM.search(c), f"{p.name}: còn chữ {c!r}")

    cargo = doc("Cargo.toml")
    khoi = re.search(r"^\[package\.metadata\.bundle\]\n(.*?)(?=^\[)", cargo, re.M | re.S)
    can(khoi and f'name = "{TEN}"' in khoi[1] and f'identifier = "{MA_GOI}"' in khoi[1], "Cargo.toml: phần bundle")


def kiem_dich_vu():
    """Chạy lại đúng chuỗi thay thế của correct_app_name trên các mẫu launchd và AppleScript."""
    cfg = doc("libs/hbb_common/src/config.rs")
    org = re.search(r'ORG: RwLock<String> = RwLock::new\("([^"]+)"', cfg)[1]
    app = re.search(r'APP_NAME: RwLock<String> = RwLock::new\("([^"]+)"', cfg)[1]
    can(app == TEN, "APP_NAME phải là VietDesk")
    day_du = f"{org}.{app}"
    rs = doc("src/platform/macos.rs")
    ham = re.search(r"^fn correct_app_name\(.*?^}", rs, re.M | re.S)[0]
    gia_tri = {"&bundleid": MA_GOI, "&crate::get_full_name()": day_du,
               "&crate::get_app_name()": app, "&crate::get_app_name().to_lowercase()": app.lower()}
    thay = re.findall(r's = s\.replace\("([^"]+)", (.+?)\);', ham)
    can(len(thay) == ham.count(".replace("), "correct_app_name: có lệnh replace mà bộ kiểm không đọc được")
    la = [v for _, v in thay if v not in gia_tri]
    if la:
        can(False, f"correct_app_name: biểu thức lạ {la}")
        return

    def sua(s):
        for cu, moi in thay:
            s = s.replace(cu, gia_tri[moi])
        return s

    ra = {}
    for ten in ("agent.plist", "daemon.plist", "install.scpt", "uninstall.scpt", "update.scpt"):
        ra[ten] = sua(doc(f"src/platform/privileges_scripts/{ten}"))
        sot = sorted(set(re.findall(r"(?i)\S*(?:rustdesk|carriez)\S*", ra[ten])))
        can(not sot, f"{ten} sau khi thay tên còn {sot}")

    for ten, duoi, tep in (("agent.plist", "server", TEN), ("daemon.plist", "service", "service")):
        d = plistlib.loads(ra[ten].encode("utf-8"))
        can(d["Label"] == f"{day_du}_{duoi}", f"{ten}: Label {d['Label']}, cần {day_du}_{duoi}")
        can(d["ProgramArguments"][0] == f"/Applications/{TEN}.app/Contents/MacOS/{tep}", f"{ten}: đường chạy")
        can(d["AssociatedBundleIdentifiers"] == MA_GOI, f"{ten}: AssociatedBundleIdentifiers")

    mong = {f"/Library/LaunchDaemons/{day_du}_service.plist", f"/Library/LaunchAgents/{day_du}_server.plist"}
    for ten in ("install.scpt", "uninstall.scpt", "update.scpt"):
        thay_duoc = set(re.findall(r"/Library/Launch(?:Daemons|Agents)/[\w.\-]+\.plist", ra[ten]))
        can(thay_duoc == mong, f"{ten}: tệp launchd {sorted(thay_duoc)}")
    can(f"/Library/Preferences/{day_du}/" in ra["install.scpt"], "install.scpt: thư mục cấu hình")

    that = rs.split("\nmod update_tests", 1)[0]
    can("com.carriez.{}" not in that, "macos.rs: còn ghép nhãn launchd com.carriez.{}")
    for dong in that.split("\n"):
        d = dong.strip()
        if "com.carriez" in d and not d.startswith(("//", "s = s.replace(")):
            can(False, f"macos.rs: còn com.carriez ở {d[:80]!r}")
    # Ghi, kiểm, gỡ, cập nhật phải dùng cùng một tên; lệch một chỗ là cài xong mà app tưởng chưa cài.
    ghep = re.findall(r'"(?:/Library/Launch(?:Daemons|Agents)/)?\{\}_(?:service|server)(?:\.plist)?",\s*([^\s,)]+\)?)', that)
    can(len(ghep) >= 11, f"macos.rs: chỉ thấy {len(ghep)} chỗ ghép tên launchd, cần ít nhất 11")
    for ten in ghep:
        can(ten == "crate::get_full_name()", f"macos.rs: tên launchd ghép bằng {ten}")


def kiem_bieu_tuong():
    def gan(a, b):
        return all(abs(x - y) <= 3 for x, y in zip(a, b))

    thu = APP / "flutter/ios/Runner/Assets.xcassets/AppIcon.appiconset"
    for a in json.loads((thu / "Contents.json").read_text(encoding="utf-8"))["images"]:
        co = round(float(a["size"].split("x")[0]) * int(a["scale"].rstrip("x")))
        with Image.open(thu / a["filename"]) as im:
            can(im.size == (co, co) and im.mode == "RGB", f"{a['filename']}: {im.size} {im.mode}")
            can(gan(im.convert("RGB").getpixel((0, 0)), NEN), f"{a['filename']}: không phải biểu tượng VietDesk")
    with Image.open(APP / "flutter/macos/Runner/AppIcon.icns") as im:
        im = im.convert("RGBA")
        w = im.width
        can(w >= 512, f"AppIcon.icns: cỡ lớn nhất chỉ {w}")
        can(gan(im.getpixel((w // 2, w * 13 // 100)), NEN) and im.getpixel((0, 0))[3] == 0,
            "AppIcon.icns: không phải biểu tượng VietDesk")


def kiem_workflow():
    tho = (GOC / ".github/workflows/apple.yml").read_text(encoding="utf-8").replace("\r\n", "\n")
    try:
        wf = yaml.safe_load(tho)
    except yaml.YAMLError as e:
        can(False, f"apple.yml: YAML hỏng ({e})")
        return
    kich = wf.get("on", wf.get(True))  # YAML 1.1 đọc khoá "on" thành True
    can(list(kich) == ["workflow_dispatch"], "apple.yml: chỉ được chạy tay")
    can(kich["workflow_dispatch"]["inputs"]["nhung_may_chu"]["default"] is False, "apple.yml: nhúng máy chủ phải mặc định tắt")
    can(wf.get("permissions") == {"contents": "read"}, "apple.yml: permissions phải đúng contents: read")
    can(wf["defaults"]["run"]["working-directory"] == "app", "apple.yml: working-directory phải là app")
    can(set(wf["jobs"]) == {"bridge", "macos", "ios"}, "apple.yml: thiếu job")
    kien_truc = {m["target"] for m in wf["jobs"]["macos"]["strategy"]["matrix"]["include"]}
    can(kien_truc == {"x86_64-apple-darwin", "aarch64-apple-darwin"}, f"apple.yml: kiến trúc macOS {kien_truc}")
    # Bộ tính năng như bản gốc phát hành; screencapturekit cần macOS 12.3 nên chỉ có ở arm64.
    chung = {"flutter", "hwcodec", "unix-file-copy-paste"}
    for m in wf["jobs"]["macos"]["strategy"]["matrix"]["include"]:
        mong = chung | ({"screencapturekit"} if m["arch"] == "aarch64" else set())
        can(set(m["features"].split(",")) == mong, f"apple.yml: macOS {m['arch']} build với {m['features']}")
    lenh = {ten: "\n".join(b.get("run", "") for b in job["steps"]) for ten, job in wf["jobs"].items()}
    can('cargo build --locked --features "${{ matrix.features }}" --release' in lenh["macos"], "apple.yml: lệnh cargo macOS")
    can("cargo build --locked --features flutter,hwcodec --release --target aarch64-apple-ios --lib" in lenh["ios"],
        "apple.yml: lệnh cargo iOS")
    can("min=12.3" in lenh["macos"], "apple.yml: mốc macOS arm64 phải là 12.3, thấp hơn thì cài được mà không mở được")
    for ten in ("macos", "ios"):
        can(lenh[ten].count('git apply "$patch_file"\ngrep -q ') == 1, f"apple.yml: job {ten} vá Flutter mà không xác nhận")
    for ten, chay in lenh.items():
        can(not re.search(r"brew install[^\n]*\bllvm", chay), f"apple.yml: job {ten} cài llvm của brew, máy Intel sẽ hết giờ")

    goc_wf = doc(".github/workflows/flutter-build.yml") + doc(".github/workflows/bridge.yml")
    da_ghim = set(re.findall(r"uses:\s*([\w./-]+@[0-9a-f]{40})", goc_wf))
    for ten, job in wf["jobs"].items():
        han = job.get("timeout-minutes")
        can(isinstance(han, int) and 0 < han <= 360, f"apple.yml: job {ten} thiếu timeout-minutes")
        can("permissions" not in job, f"apple.yml: job {ten} tự nới quyền")
        da_git_init = False
        for b in job["steps"]:
            chay = b.get("run", "")
            da_git_init |= chay.strip() == "git init -q"
            if re.search(r"git apply \.github|apply_flutter_3\.44", chay):
                can(da_git_init, f"apple.yml: job {ten} vá trong app/ mà chưa git init, bản vá sẽ bị bỏ qua")
            if "uses" in b:
                can(b["uses"] in da_ghim, f"apple.yml: {b['uses']} không ghim theo SHA của bản gốc")
                if b["uses"].startswith("actions/upload-artifact@"):
                    can(1 <= b["with"].get("retention-days", 0) <= 7, f"apple.yml: job {ten} giữ artifact quá lâu")
                if b["uses"].startswith("actions/checkout@"):
                    can(b.get("with", {}).get("persist-credentials") is False, f"apple.yml: job {ten} persist-credentials")
            for duong in re.findall(r"\.github/(?:patches|scripts)/[\w.\-]+", chay):
                can((APP / duong).is_file(), f"apple.yml: thiếu {duong}")
            for k, v in b.get("env", {}).items():
                if k in ("VIETDESK_MAY_CHU", "VIETDESK_KHOA"):
                    can(v == f"${{{{ inputs.nhung_may_chu && secrets.{k} || '' }}}}", f"apple.yml: {k} = {v!r}")

    for k, v in wf["env"].items():
        if k.endswith(("VERSION", "COMMIT_ID")) or k == "VERSION":
            can(re.search(rf'^\s*{k}: "{re.escape(str(v))}"', goc_wf, re.M), f"apple.yml: {k}={v} lệch bản gốc")
    can(not {"VIETDESK_MAY_CHU", "VIETDESK_KHOA"} & set(wf["env"]), "apple.yml: máy chủ đặt ở env chung")
    for ten in set(re.findall(r"secrets\.(\w+)", tho)):
        can(ten in ("VIETDESK_MAY_CHU", "VIETDESK_KHOA"), f"apple.yml: dùng secret lạ {ten}")
    can(not re.search(r"(?<![A-Za-z0-9+/])[A-Za-z0-9+/]{43}=", tho), "apple.yml: có chuỗi giống khoá viết thẳng")
    can(not re.search(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])", tho), "apple.yml: có địa chỉ IP viết thẳng")
    can(not re.search(r"-----BEGIN|ghp_|github_pat_", tho), "apple.yml: có secret viết thẳng")


for muc in (kiem_plist, kiem_xcode, kiem_dich_vu, kiem_bieu_tuong, kiem_workflow):
    truoc = len(LOI)
    try:
        muc()
    except Exception as e:  # tệp thiếu hay đổi cấu trúc là hỏng, không phải bỏ qua
        LOI.append(f"{muc.__name__}: {type(e).__name__}: {e}")
    print("ĐẠT " if len(LOI) == truoc else "HỎNG", muc.__name__[5:])
    for dong in LOI[truoc:]:
        print("     -", dong)
can((GOC / "build/apple/CAI-DAT.md").is_file(), "thiếu build/apple/CAI-DAT.md")
if LOI and LOI[-1].startswith("thiếu build/apple"):
    print("HỎNG", LOI[-1])
print(f"{len(LOI)} lỗi (kiểm tĩnh, chưa biên dịch trên máy Apple)")
sys.exit(1 if LOI else 0)
