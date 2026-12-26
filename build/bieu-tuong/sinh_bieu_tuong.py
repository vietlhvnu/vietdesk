"""Sinh toàn bộ biểu tượng VietDesk từ một bộ toạ độ duy nhất (cần Pillow, không tải gì từ mạng).

    python sinh_bieu_tuong.py [thư mục app]

Mặc định ghi vào ../../app. Nguồn SVG và ảnh xem thử nằm cạnh script.
Hình tự vẽ mới: nền bo góc xanh đậm, màn hình máy tính trắng, chữ V.
"""
import base64
import io
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
APP = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE.parent.parent / "app"

NEN = "#0B5D4E"
TRANG = "#FFFFFF"
KHUNG = 1024

# Toạ độ trên khung 1024x1024. "nho" là bản chỉnh nét cho cỡ <= 32 px.
HINH = {
    "thuong": {
        "man": (152, 200, 872, 712, 56),
        "co": (452, 700, 572, 800, 0),
        "de": (332, 786, 692, 852, 28),
        "v": [(300, 286), (416, 286), (512, 506), (608, 286), (724, 286), (572, 626), (452, 626)],
    },
    "nho": {
        "man": (96, 128, 928, 768, 64),
        "co": (416, 760, 608, 860, 0),
        "de": (256, 832, 768, 928, 32),
        "v": [(222, 224), (416, 224), (512, 468), (608, 224), (802, 224), (610, 672), (414, 672)],
    },
}


def bien(p, ti_le):
    """Co giãn quanh tâm khung."""
    return 512 + (p - 512) * ti_le


def ve(cỡ, nen="bo", mau_hinh=TRANG, mau_v=NEN, ti_le=1.0, mau_nen=NEN):
    """nen: 'bo' (vuông bo góc), 'tron', 'vuong' hoặc None (trong suốt)."""
    n = 4096
    k = n / KHUNG
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if nen == "bo":
        d.rounded_rectangle((0, 0, n - 1, n - 1), radius=200 * k, fill=mau_nen)
    elif nen == "tron":
        d.ellipse((0, 0, n - 1, n - 1), fill=mau_nen)
    elif nen == "vuong":
        d.rectangle((0, 0, n - 1, n - 1), fill=mau_nen)
    h = HINH["nho" if cỡ <= 32 else "thuong"]
    for ten in ("man", "co", "de"):
        x0, y0, x1, y1, r = h[ten]
        d.rounded_rectangle(
            [bien(x0, ti_le) * k, bien(y0, ti_le) * k, bien(x1, ti_le) * k, bien(y1, ti_le) * k],
            radius=r * ti_le * k, fill=mau_hinh)
    d.polygon([(bien(x, ti_le) * k, bien(y, ti_le) * k) for x, y in h["v"]],
              fill=mau_v if mau_v else (0, 0, 0, 0))
    return im.resize((cỡ, cỡ), Image.LANCZOS)


def duong_bo(x0, y0, x1, y1, r):
    if not r:
        return f"M{x0},{y0}H{x1}V{y1}H{x0}Z"
    return (f"M{x0 + r},{y0}H{x1 - r}A{r},{r} 0 0 1 {x1},{y0 + r}V{y1 - r}"
            f"A{r},{r} 0 0 1 {x1 - r},{y1}H{x0 + r}A{r},{r} 0 0 1 {x0},{y1 - r}"
            f"V{y0 + r}A{r},{r} 0 0 1 {x0 + r},{y0}Z")


def cac_duong(nen="bo"):
    h = HINH["thuong"]
    ds = []
    if nen == "bo":
        ds.append((duong_bo(0, 0, KHUNG, KHUNG, 200), NEN))
    elif nen == "tron":
        ds.append(("M512,0A512,512 0 1 1 512,1024A512,512 0 1 1 512,0Z", NEN))
    for ten in ("man", "co", "de"):
        ds.append((duong_bo(*h[ten]), TRANG))
    ds.append(("M" + "L".join(f"{x},{y}" for x, y in h["v"]) + "Z", NEN))
    return ds


def svg(nen="bo"):
    than = "".join(f'<path fill="{m}" d="{d}"/>' for d, m in cac_duong(nen))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {KHUNG} {KHUNG}" '
            f'width="{KHUNG}" height="{KHUNG}">{than}</svg>\n')


def svg_tieu_de():
    than = "".join(f'<path fill="{m}" d="{d}"/>' for d, m in cac_duong("bo"))
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 4096 1024" width="640" height="160">'
            f'{than}<text x="1200" y="710" font-family="Segoe UI, Ubuntu, Roboto, sans-serif" '
            f'font-size="580" font-weight="700" fill="{NEN}">VietDesk</text></svg>\n')


def vector_android():
    duong = "\n".join(
        f'    <path android:fillColor="{m}" android:pathData="{d}"/>' for d, m in cac_duong("tron"))
    return ('<vector xmlns:android="http://schemas.android.com/apk/res/android"\n'
            '    android:width="320dp" android:height="320dp"\n'
            f'    android:viewportWidth="{KHUNG}" android:viewportHeight="{KHUNG}">\n'
            f'{duong}\n</vector>\n')


def ghi(duong, noi_dung):
    p = APP / duong
    if isinstance(noi_dung, Image.Image):
        noi_dung.save(p, format="PNG", optimize=True)
    else:
        p.write_text(noi_dung, encoding="utf-8", newline="\n")


def ghi_ico(duong, cac_co, **kw):
    anh = [ve(c, **kw) for c in sorted(cac_co, reverse=True)]
    anh[0].save(APP / duong, format="ICO", sizes=[a.size for a in anh], append_images=anh[1:])


def data_uri(im):
    b = io.BytesIO()
    im.save(b, format="PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()


def anh_xem_thu():
    nen_sang, nen_toi = "#F3F4F6", "#1F2329"
    out = Image.new("RGBA", (1200, 900), nen_sang)
    d = ImageDraw.Draw(out)
    d.rectangle((0, 450, 1200, 900), fill=nen_toi)
    chu = ImageFont.load_default()
    for hang, mau_chu in ((0, "#000000"), (450, "#FFFFFF")):
        x = 20
        for c in (16, 20, 24, 32, 48, 64, 128, 256):
            out.alpha_composite(ve(c), (x, hang + 30))
            d.text((x, hang + 12), str(c), font=chu, fill=mau_chu)
            x += c + 30
        # Cỡ nhỏ phóng to 8 lần để soi nét.
        x = 20
        for c in (16, 32):
            out.alpha_composite(ve(c).resize((128 if c == 16 else 128, 128), Image.NEAREST), (x, hang + 300))
            d.text((x, hang + 432), f"{c} px phong to", font=chu, fill=mau_chu)
            x += 150
        out.alpha_composite(ve(128, nen="tron", ti_le=0.82), (x, hang + 300))
        d.text((x, hang + 432), "android tron", font=chu, fill=mau_chu)
        x += 150
        out.alpha_composite(ve(128, nen="vuong", ti_le=0.62), (x, hang + 300))
        d.text((x, hang + 432), "adaptive (truoc mat na)", font=chu, fill=mau_chu)
        x += 170
        o = Image.new("RGBA", (128, 128), "#444444")
        o.alpha_composite(ve(96, nen=None, mau_v=None, ti_le=1.1), (16, 16))
        out.alpha_composite(o, (x, hang + 300))
        d.text((x, hang + 432), "thong bao", font=chu, fill=mau_chu)
        x += 150
        out.alpha_composite(ve(60, nen=None, mau_hinh="#000000" if hang == 0 else TRANG,
                               mau_v=None, ti_le=1.1), (x, hang + 334))
        d.text((x, hang + 432), "khay mac", font=chu, fill=mau_chu)
    out.convert("RGB").save(HERE / "xem-thu.png")


def main():
    if not (APP / "Cargo.toml").is_file():
        sys.exit(f"Không thấy cây nguồn: {APP}")
    for ten, nen in (("vietdesk.svg", "bo"), ("vietdesk-tron.svg", "tron")):
        (HERE / ten).write_text(svg(nen), encoding="utf-8", newline="\n")

    for duong, c in (("res/32x32.png", 32), ("res/64x64.png", 64), ("res/128x128.png", 128),
                     ("res/128x128@2x.png", 256), ("res/icon.png", 1024)):
        ghi(duong, ve(c))
    # macOS chừa lề quanh biểu tượng.
    mac = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    mac.alpha_composite(ve(824), (100, 100))
    ghi("res/mac-icon.png", mac)
    ghi("res/mac-tray-dark-x2.png", ve(60, nen=None, mau_hinh="#000000", mau_v=None, ti_le=1.1))
    ghi("res/mac-tray-light-x2.png", ve(48, nen=None, mau_hinh=TRANG, mau_v=None, ti_le=1.1))

    co_ico = (16, 20, 24, 32, 40, 48, 64, 96, 128, 256)
    ghi_ico("res/icon.ico", co_ico)
    ghi_ico("flutter/windows/runner/resources/app_icon.ico", co_ico)
    ghi_ico("res/tray-icon.ico", (32,))

    for duong in ("res/logo.svg", "res/scalable.svg", "res/design.svg", "flutter/assets/icon.svg"):
        ghi(duong, svg("bo"))
    ghi("res/logo-header.svg", svg_tieu_de())

    res = "flutter/android/app/src/main/res"
    for ten, he_so in (("mdpi", 1), ("hdpi", 1.5), ("xhdpi", 2), ("xxhdpi", 3), ("xxxhdpi", 4)):
        thu = f"{res}/mipmap-{ten}"
        ghi(f"{thu}/ic_launcher.png", ve(int(48 * he_so), ti_le=0.92))
        ghi(f"{thu}/ic_launcher_round.png", ve(int(48 * he_so), nen="tron", ti_le=0.82))
        # Nền của biểu tượng thích ứng lấy từ màu ic_launcher_background; hình nằm trong vùng an toàn.
        # Lớp này cũng dùng làm monochrome nên chữ V phải là lỗ trong suốt.
        ghi(f"{thu}/ic_launcher_foreground.png", ve(int(108 * he_so), nen=None, mau_v=None, ti_le=0.62))
        ghi(f"{thu}/ic_stat_logo.png", ve(int(24 * he_so), nen=None, mau_v=None, ti_le=1.1))
    ghi(f"{res}/drawable/floating_window.xml", vector_android())
    ghi(f"{res}/values/ic_launcher_background.xml",
        '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n'
        f'    <color name="ic_launcher_background">{NEN}</color>\n</resources>\n')

    # Logo nhúng dạng base64 (giao diện Sciter cũ).
    p = APP / "src/ui.rs"
    s = p.read_text(encoding="utf-8")
    moi = data_uri(ve(128))
    s, n = re.subn(r'"data:image/png;base64,iVBOR[A-Za-z0-9+/=]+"', f'"{moi}"', s)
    if n != 2:
        sys.exit(f"src/ui.rs: cần 2 logo nhúng, thấy {n}")
    p.write_text(s, encoding="utf-8", newline="")

    anh_xem_thu()
    print("xong:", APP)


if __name__ == "__main__":
    main()
