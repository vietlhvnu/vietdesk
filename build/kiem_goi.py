"""Chấm ba gói cài VietDesk đã build. Chạy trong Linux/WSL (cần dpkg-deb, và aapt + apksigner của Android SDK).

    python3 kiem_goi.py <thư mục ra> --bien <tệp biến build> [--sdk <android-sdk>] [--chi deb,apk,exe]

Tệp biến build có VIETDESK_MAY_CHU và VIETDESK_KHOA; script không in khoá ra màn hình.
Thoát 0 khi mọi mục đạt, 1 khi có mục hỏng, 2 khi tham số không hợp lệ.
"""
import argparse
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

PHIEN_BAN = "1.5.5"
MAY_CHU_GOC = b"rs-ny.rustdesk.com"
KHOA_GOC = b"OeVuKk5nlHiXp+APNn0Y3pC1Iwpwn44JGqrQCsWqmBw="
DEV_ANDROID = "CN=Android Debug"

LOI = []


def dat(muc, dung, chi_tiet=""):
    print(f"{'ĐẠT  ' if dung else 'HỎNG '} {muc}{': ' + chi_tiet if chi_tiet else ''}")
    if not dung:
        LOI.append(muc)
    return dung


def chay(*lenh, han=60):
    r = subprocess.run([str(x) for x in lenh], capture_output=True, text=True, errors="replace", timeout=han)
    return r.returncode, r.stdout + r.stderr


def mot_tep(goc, mau, muc):
    ds = sorted(goc.glob(mau))
    dat(f"{muc}: có đúng một tệp {mau}", len(ds) == 1, f"thấy {len(ds)}" if len(ds) != 1 else ds[0].name)
    return ds[0] if len(ds) == 1 else None


def kiem_loi_rust(muc, tep, bien):
    """Thư viện Rust phải mang đúng máy chủ và khoá, không còn mặc định của RustDesk."""
    b = tep.read_bytes()
    dat(f"{muc}: có địa chỉ máy chủ", bien["VIETDESK_MAY_CHU"].encode() in b)
    dat(f"{muc}: có khoá công khai", bien["VIETDESK_KHOA"].encode() in b)
    dat(f"{muc}: không còn máy chủ RustDesk", MAY_CHU_GOC not in b)
    dat(f"{muc}: không còn khoá RustDesk", KHOA_GOC not in b)
    dat(f"{muc}: tên ứng dụng VietDesk", b"VietDesk" in b)


def kiem_deb(ra, bien, tam):
    deb = mot_tep(ra, "vietdesk-*.deb", "deb")
    if not deb:
        return
    for truong, mong in (("Package", "vietdesk"), ("Version", PHIEN_BAN), ("Architecture", "amd64")):
        _, co = chay("dpkg-deb", "-f", deb, truong)
        dat(f"deb: {truong} = {mong}", co.strip() == mong, co.strip())
    for truong in ("Conflicts", "Replaces", "Breaks", "Provides"):
        _, co = chay("dpkg-deb", "-f", deb, truong)
        dat(f"deb: không có {truong}", co.strip() == "", co.strip())
    # Dịch vụ chạy bằng root: mọi tệp phải thuộc root, người khác không ghi được, không có setuid.
    ma, ke = chay("dpkg-deb", "-c", deb)
    muc = [d.split(None, 5) for d in ke.splitlines()]
    la = [m[5] for m in muc if m[1] != "root/root" or "s" in m[0].lower()
          or (m[0][0] != "l" and "w" in (m[0][5], m[0][8]))]
    dat("deb: mọi tệp thuộc root, người khác không ghi được, không setuid", ma == 0 and len(muc) > 50 and not la, ", ".join(la[:3]))
    ma, _ = chay("dpkg-deb", "-R", deb, tam / "deb", han=120)
    if not dat("deb: giải nén được", ma == 0):
        return
    goc = tam / "deb"
    tep = [p.relative_to(goc).as_posix() for p in goc.rglob("*") if not p.is_dir() and "DEBIAN" not in p.relative_to(goc).parts]
    # Tên thư viện nội bộ giữ nguyên, nhưng phải nằm trong thư mục riêng của VietDesk.
    la = [t for t in tep if "rustdesk" in t.lower() and not re.search(r"^usr/(share|lib)/vietdesk/.*librustdesk\.so$", t)]
    dat("deb: không ghi vào đường dẫn của RustDesk", not la, ", ".join(la[:4]))
    ngoai = [t for t in tep if "vietdesk" not in t.lower()]
    dat("deb: mọi tệp nằm trong tên vietdesk", not ngoai, ", ".join(ngoai[:4]))
    for t in ("usr/share/doc/vietdesk/LICENCE", "usr/share/doc/vietdesk/NOTICE.md"):
        dat(f"deb: có {t}", (goc / t).is_file())
    drm = goc / "usr/lib/vietdesk/libdrmtap.so.0"
    dat("deb: có thư viện chụp DRM", drm.exists() or drm.is_symlink())
    dat("deb: thư viện chụp DRM ra được I420", drm.exists() and b"drmtap_set_yuv420\0" in drm.read_bytes())
    for s in ("preinst", "postinst", "prerm", "postrm"):
        p = goc / "DEBIAN" / s
        b = p.read_bytes() if p.is_file() else b""
        dat(f"deb: {s} chạy được, không nhắc RustDesk",
            b.startswith(b"#!") and b"\r" not in b and b"rustdesk" not in b.lower() and os.access(p, os.X_OK))
    lib = [p for p in goc.rglob("librustdesk.so") if p.is_file()]
    if dat("deb: có đúng một librustdesk.so", len(lib) == 1):
        kiem_loi_rust("deb", lib[0], bien)
        _, thieu = chay("ldd", lib[0])
        print("      thư viện hệ thống còn thiếu trên máy build:", [x.split()[0] for x in thieu.splitlines() if "not found" in x])


def kiem_apk(ra, bien, tam, sdk):
    apk = mot_tep(ra, "vietdesk-*.apk", "apk")
    if not apk:
        return
    cong = sorted((sdk / "build-tools").glob("*"))
    if not dat("apk: có build-tools", bool(cong), str(sdk)):
        return
    _, b = chay(cong[-1] / "aapt", "dump", "badging", apk)
    for ten, mau in (("applicationId", r"package: name='vn\.settle\.vietdesk'"), ("versionName", rf"versionName='{re.escape(PHIEN_BAN)}'"),
                     ("nhãn", r"application-label:'VietDesk'"), ("arm64", r"native-code: 'arm64-v8a'")):
        dat(f"apk: {ten}", re.search(mau, b) is not None)
    dat("apk: không để chế độ gỡ lỗi", "application-debuggable" not in b)
    ma, ky = chay(cong[-1] / "apksigner", "verify", "--print-certs", apk)
    dat("apk: chữ ký hợp lệ", ma == 0)
    dat("apk: ký bằng khoá riêng, không phải khoá debug", ma == 0 and DEV_ANDROID not in ky)
    ma, _ = chay("unzip", "-q", "-o", apk, "lib/arm64-v8a/librustdesk.so", "-d", tam / "apk")
    if dat("apk: có librustdesk.so", ma == 0):
        kiem_loi_rust("apk", tam / "apk/lib/arm64-v8a/librustdesk.so", bien)


def kiem_exe(ra, bien):
    win = ra / "win"
    goi = mot_tep(win, "vietdesk-*.exe", "exe")
    if goi:
        b = goi.read_bytes()
        dat("exe: gói cài là PE và không rỗng ruột", b[:2] == b"MZ" and len(b) > 15_000_000, f"{len(b) / 1e6:.1f} MB")
        dat("exe: gói cài mang tên VietDesk", "ProductName\0\0VietDesk".encode("utf-16-le") in b or "ProductName\0VietDesk".encode("utf-16-le") in b)
    rel = win / "Release"
    chinh, dll = rel / "vietdesk.exe", rel / "librustdesk.dll"
    if dat("exe: có vietdesk.exe và librustdesk.dll", chinh.is_file() and dll.is_file()):
        b = chinh.read_bytes()
        for truong, gia_tri in (("ProductName", "VietDesk"), ("OriginalFilename", "vietdesk.exe")):
            mau = re.escape(truong.encode("utf-16-le")) + rb"(?:\0\0){1,3}" + re.escape((gia_tri + "\0").encode("utf-16-le"))
            dat(f"exe: {truong} = {gia_tri}", re.search(mau, b) is not None)
        kiem_loi_rust("exe", dll, bien)
        dat("exe: không còn tệp rustdesk.exe", not (rel / "rustdesk.exe").exists())
    for t in ("LICENCE", "NOTICE.md"):
        dat(f"exe: kèm {t}", (rel / t).is_file())


def chon_goi(gia_tri):
    goi = {ten.strip() for ten in gia_tri.split(",")}
    if not goi <= {"deb", "apk", "exe"}:
        raise argparse.ArgumentTypeError("chỉ nhận deb, apk, exe, cách nhau bằng dấu phẩy")
    return goi


def main():
    p = argparse.ArgumentParser()
    p.add_argument("ra", type=Path)
    p.add_argument("--bien", type=Path, required=True)
    p.add_argument("--sdk", type=Path, default=Path(os.environ.get("ANDROID_HOME", Path.home() / "vd-tc/android-sdk")))
    p.add_argument("--chi", type=chon_goi, default="deb,apk,exe")
    a = p.parse_args()
    bien = dict(d.split("=", 1) for d in a.bien.read_text().replace("\r", "").splitlines() if "=" in d and not d.startswith("#"))
    if not (bien.get("VIETDESK_MAY_CHU") and len(bien.get("VIETDESK_KHOA", "")) == 44):
        print("Tệp biến build thiếu VIETDESK_MAY_CHU hoặc VIETDESK_KHOA")
        return 1
    with tempfile.TemporaryDirectory(prefix="vd-kiem-") as t:
        tam = Path(t)
        if "deb" in a.chi:
            kiem_deb(a.ra, bien, tam)
        if "apk" in a.chi:
            kiem_apk(a.ra, bien, tam, a.sdk)
        if "exe" in a.chi:
            kiem_exe(a.ra, bien)
    print(f"\n{'ĐẠT TẤT CẢ' if not LOI else f'HỎNG {len(LOI)} mục'}")
    return 1 if LOI else 0


if __name__ == "__main__":
    sys.exit(main())
