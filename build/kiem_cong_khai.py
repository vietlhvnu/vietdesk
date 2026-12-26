"""Kiểm những tệp SẼ lên kho công khai (theo đúng luật .gitignore). Chỉ dùng thư viện chuẩn và git.

    python kiem_cong_khai.py [gốc kho]        # mặc định: thư mục cha của build/
        --khong-co-bi-mat   máy này không có may-chu/.env và tệp biến build (ví dụ bản clone công khai)

Cần nguồn gốc RustDesk (rd.tgz, hbb.tgz) trong VIETDESK_GOC\\goc (mặc định D:\\vd-build\\goc): dòng có sẵn
trong bản gốc không tính là lộ. Giá trị thật đọc từ may-chu/.env và VIETDESK_BIEN (mặc định
VIETDESK_GOC\\khoa\\bien-build.env), KHÔNG bao giờ in ra. Tên máy, tên người dùng lấy từ máy đang chạy
(biến môi trường, ~/.ssh/config, git config), thêm bằng VIETDESK_TEN_NOI_BO=a,b.
Thoát 0 khi mọi mục đạt, 1 khi có mục hỏng.
"""
import hashlib
import os
import re
import socket
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ARG = [a for a in sys.argv[1:] if not a.startswith("--")]
GOC_KHO = Path(ARG[0]).resolve() if ARG else Path(__file__).resolve().parent.parent
LAM_VIEC = Path(os.environ.get("VIETDESK_GOC") or r"D:\vd-build")
KHONG_BI_MAT = "--khong-co-bi-mat" in sys.argv
TRAN = 5 * 1024 * 1024

# Tệp cố ý không công khai: tài liệu nội bộ và phần quảng bá của bản gốc. Trùng với .gitignore có chủ ý:
# nới .gitignore để tệp nào ở đây lọt vào danh sách thì mục "tệp cố ý không công khai" đỏ.
LOAI = ("docs/", "app/README.md", "app/docs/", "app/fastlane/", "app/.github/FUNDING.yml", "app/.github/ISSUE_TEMPLATE/",
        "app/.github/pull_request_template.md", "app/res/rustdesk-banner.svg", "app/res/rustdesk-server-pro-ar.svg",
        "app/flutter/android/flutter_hbb_android.iml")

LIEN_KET = rb"https://github\.com/vietlhvnu/vietdesk(?![\w/-]|\.\w)"
IP_VI_DU = {b"10.0.0.0", b"10.0.0.5"}  # ví dụ trong .env.mau và thu.sh
IP_NOI_BO = (rb"(?<![\d.])(?:10(?:\.\d{1,3}){3}|192\.168(?:\.\d{1,3}){2}|172\.(?:1[6-9]|2\d|3[01])(?:\.\d{1,3}){2}"
             rb"|100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])(?:\.\d{1,3}){2})(?![\d.])")
MAU = [
    ("địa chỉ IP nội bộ", IP_NOI_BO),
    ("tên miền nội bộ", rb"(?<![A-Za-z0-9-])[A-Za-z0-9-]+\.settle\.vn"),
    ("đường dẫn hồ sơ người dùng", rb"(?i)[A-Z]:(?:\\{1,2}|/)Users(?:\\{1,2}|/)[A-Za-z0-9._-]+|/home/[a-z_][a-z0-9._-]*"),
    ("ID máy", rb"(?i)(?<![A-Za-z])ID(?![A-Za-z])[^\n\d]{0,20}(?<!\d)(?!123456789)\d{9,10}(?!\d)"),
    ("token", rb"glpat-[A-Za-z0-9_-]{20}|gh[pousr]_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{40}|AKIA[0-9A-Z]{16}"
              rb"|xox[abprs]-[A-Za-z0-9-]{10,}|sk-[A-Za-z0-9_-]{32,}|AIza[A-Za-z0-9_-]{35}"
              rb"|(?<!\d)\d{8,10}:AA[A-Za-z0-9_-]{33}"),
]
KHOA_PEM = rb"-----BEGIN [A-Z ]*PRIVATE KEY(?: BLOCK)?-----(?:\\n|\s)*([A-Za-z0-9+/]{16,}={0,2})"
GOI_DUNG = r"\.(apk|deb|dmg|exe|ipa|msi)$|-truoc\.txt$"  # sản phẩm và tệp trạng thái, không phải mã nguồn
TEN_CAM = r"(^|/)(\.env(\.(?!mau$)[^/]*)?|key\.properties|bien-build\.env|id_(rsa|ed25519))$|\.(jks|keystore|p12|pfx)$"

LOI = []


def bao(muc, ds):
    print(f"{'ĐẠT ' if not ds else 'HỎNG'}  {muc}" + (f" ({len(ds)})" if ds else ""))
    for d in ds[:30]:
        print(f"        {d}")
    if len(ds) > 30:
        print(f"        ... còn {len(ds) - 30}")
    LOI.extend(ds)


def git(*lenh, **kw):
    return subprocess.run(["git", *lenh], capture_output=True, timeout=60, **kw).stdout


def danh_sach_cong_khai():
    with tempfile.TemporaryDirectory() as tam:
        subprocess.run(["git", "init", "-q", "--bare", tam], check=True, timeout=30)
        r = subprocess.run(["git", f"--git-dir={tam}", f"--work-tree={GOC_KHO}", "-c", f"core.excludesFile={os.devnull}",
                            "ls-files", "-z", "-o", "--exclude-standard"],
                           cwd=GOC_KHO, check=True, capture_output=True, timeout=60)
    return sorted(x for x in r.stdout.decode("utf-8").split("\0") if x)


def nguon_goc():
    """Trả (đường dẫn trong kho, nội dung) của từng tệp bản gốc."""
    for ten, tien_to in (("rd.tgz", "app/"), ("hbb.tgz", "app/libs/hbb_common/")):
        with tarfile.open(LAM_VIEC / "goc" / ten, "r|gz") as t:
            for m in t:
                if m.isfile():
                    yield tien_to + m.name.split("/", 1)[1], t.extractfile(m).read()


def gia_tri_that():
    """(nhãn, bytes) của giá trị thật. Nhãn an toàn để in, giá trị thì không."""
    ra, thieu = [], []
    bien = Path(os.environ.get("VIETDESK_BIEN") or LAM_VIEC / "khoa" / "bien-build.env")
    for tep in (GOC_KHO / "may-chu" / ".env", bien):
        if not tep.is_file():
            thieu.append(f"không có {tep.name}: chưa kiểm được giá trị thật")
            continue
        for dong in tep.read_text(encoding="utf-8-sig").splitlines():
            m = re.match(r"\s*(?:export\s+)?(\w+)\s*=\s*([^#]*)", dong)
            if not m or m[1] == "NGUOI":
                continue
            v = m[2].strip().strip("\"'")
            cac = {v}
            if m[1] == "VIETDESK_MAY_CHU":
                cac.add(v.rsplit(":", 1)[0])
            ra += [(f"{tep.name}:{m[1]}", x.encode()) for x in cac if len(x) >= 6]
    if not ra:
        thieu.append("không đọc được giá trị thật nào")
    return ra, ([] if KHONG_BI_MAT else thieu)


def ten_noi_bo():
    ten = {os.environ.get("USERNAME", ""), os.environ.get("USER", ""), socket.gethostname()}
    ten.add(git("config", "--global", "user.email").decode(errors="replace").strip().split("@")[0])
    cong_khai = {"github.com", "ssh.github.com", "gitlab.com", "localhost"}
    cau_hinh = Path.home() / ".ssh" / "config"
    if cau_hinh.is_file():
        for dong in cau_hinh.read_text(encoding="utf-8", errors="replace").splitlines():
            tu = dong.replace("=", " ").split()
            if len(tu) < 2 or tu[0].lower() not in ("host", "hostname"):
                continue
            for x in tu[1:]:
                # Bí danh toàn chữ trùng từ thường trong mã, chỉ lấy tên có dấu phân biệt.
                if re.search(r"[-.\d]", x) and not re.search(r"[*?!%]", x) and not x.startswith("127.") \
                        and x.lower() not in cong_khai:
                    ten.add(x)
    ten |= set(os.environ.get("VIETDESK_TEN_NOI_BO", "").split(","))
    chung = {"", "root", "user", "admin", "runner", "ubuntu", "vagrant", "localhost"}
    return sorted(t.strip() for t in ten if len(t.strip()) >= 4 and t.strip().lower() not in chung)


def dong_chua(du_lieu, vi_tri):
    a = du_lieu.rfind(b"\n", 0, vi_tri) + 1
    z = du_lieu.find(b"\n", vi_tri)
    return du_lieu[a: len(du_lieu) if z < 0 else z].strip()


def main():
    tep = danh_sach_cong_khai()
    tap = set(tep)
    print(f"Sẽ công khai: {len(tep)} tệp từ {GOC_KHO}")

    thieu = [f for f in ("README.md", "LICENCE", "NOTICE.md") if f not in tap]
    for f in ("LICENCE", "NOTICE.md"):
        a, b = GOC_KHO / f, GOC_KHO / "app" / f
        if a.is_file() and b.is_file() and a.read_bytes().replace(b"\r\n", b"\n") != b.read_bytes().replace(b"\r\n", b"\n"):
            thieu.append(f"{f} ở gốc khác app/{f}")
    bao("giấy phép và README ở gốc kho", thieu)

    bao("tệp bí mật trong danh sách", [f for f in tep if re.search(TEN_CAM, f)])
    bao("tệp cố ý không công khai", [f for f in tep if f.startswith(LOAI) or re.search(GOI_DUNG, f)])
    bao("tệp lớn hơn 5 MB", [f for f in tep if (GOC_KHO / f).stat().st_size > TRAN])

    du_lieu = {f: (GOC_KHO / f).read_bytes() for f in tep}

    that, thieu_bi_mat = gia_tri_that()
    nghi = []  # (tệp, loại, dòng dùng để đối chiếu bản gốc, số dòng)
    for f, b in du_lieu.items():
        for nhan, v in that:
            loai = f"giá trị thật {nhan}"
            if v.decode() in f:
                nghi.append((f, loai, None, 0))
            for dang in (v, v.decode().encode("utf-16-le")):
                for k in re.finditer(re.escape(dang), b):
                    nghi.append((f, loai, dong_chua(b, k.start()), b.count(b"\n", 0, k.start()) + 1))
    bao("đọc được giá trị thật để dò", thieu_bi_mat)

    ten = ten_noi_bo()
    mau = list(MAU)
    if ten:
        mau.append(("tên máy hoặc người dùng", rb"(?i)(?<![A-Za-z0-9])(?:" +
                    b"|".join(re.escape(t.encode()) for t in ten) + rb")(?![A-Za-z0-9])"))
    for f, b in du_lieu.items():
        sach = re.sub(LIEN_KET, b"", b)
        for loai, m in mau:
            for k in re.finditer(m, sach):
                if loai == "địa chỉ IP nội bộ" and k[0] in IP_VI_DU:
                    continue
                nghi.append((f, loai, dong_chua(sach, k.start()), sach.count(b"\n", 0, k.start()) + 1))
        for k in re.finditer(KHOA_PEM, sach):
            # Đối chiếu dòng thân khoá, không phải dòng tiêu đề (tiêu đề nào cũng giống nhau).
            nghi.append((f, "khoá riêng", dong_chua(sach, k.start(1)), sach.count(b"\n", 0, k.start()) + 1))

    # Một lượt đọc bản gốc: dòng nghi ngờ nào có sẵn, tệp nhị phân nào y nguyên, tệp nào bị bỏ sót.
    can = {d for _, _, d, _ in nghi if d is not None}
    co_san, bam_goc, bo_sot, loi_goc = set(), set(), [], []
    try:
        for duong, b in nguon_goc():
            bam_goc.add(hashlib.sha256(b).digest())
            if can:
                co_san.update(can.intersection(x.strip() for x in b.split(b"\n")))
            if duong not in tap and not duong.startswith(LOAI) and (GOC_KHO / duong).is_file():
                bo_sot.append(f"{duong}: có trong bản gốc nhưng .gitignore loại mất")
    except (OSError, tarfile.TarError) as e:
        loi_goc.append(f"không đọc được nguồn gốc: {e}")
    for thu_muc in ("build", "cai-ubuntu", "may-chu"):
        for p in (GOC_KHO / thu_muc).rglob("*"):
            r = p.relative_to(GOC_KHO).as_posix()
            if p.is_file() and r not in tap and "__pycache__" not in r and r != "may-chu/.env" \
                    and not r.startswith("may-chu/data/") and not re.search(GOI_DUNG, r):
                bo_sot.append(f"{r}: tệp của VietDesk bị .gitignore loại mất")
    bao("đủ tệp để build", bo_sot + loi_goc)

    y_nguyen = {f for f, b in du_lieu.items() if b"\0" in b and hashlib.sha256(b).digest() in bam_goc}
    ket = {}
    for f, loai, dong, so in nghi:
        if dong not in co_san and f not in y_nguyen:
            ket.setdefault(loai, set()).add(f"{f}:{so}")
    print(f"Tên máy/người dùng đem dò: {len(ten)} (không in)")
    for loai in [f"giá trị thật {n}" for n in dict.fromkeys(n for n, _ in that)] + [x for x, _ in mau] + ["khoá riêng"]:
        bao(loai, sorted(ket.get(loai, ())))

    print(f"{'HỎNG' if LOI else 'ĐẠT'}: {len(LOI)} lỗi")
    return 1 if LOI else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
