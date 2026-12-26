"""Sinh biểu tượng macOS (.icns) và iOS (AppIcon) VietDesk từ hình ở ../bieu-tuong (cần Pillow).

    python sinh_bieu_tuong_apple.py [thư mục app]
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
APP = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE.parent.parent / "app"
sys.path.insert(0, str(HERE.parent / "bieu-tuong"))
sys.argv = sys.argv[:1]
sys.dont_write_bytecode = True
from PIL import Image  # noqa: E402
from sinh_bieu_tuong import ve  # noqa: E402


def mac(cỡ):
    # macOS chừa lề quanh biểu tượng, cùng tỉ lệ với res/mac-icon.png (824/1024).
    nen = Image.new("RGBA", (cỡ, cỡ), (0, 0, 0, 0))
    trong = round(cỡ * 824 / 1024)
    le = (cỡ - trong) // 2
    nen.alpha_composite(ve(trong), (le, le))
    return nen


def main():
    cac_co = (16, 32, 64, 128, 256, 512, 1024)
    mac(1024).save(APP / "flutter/macos/Runner/AppIcon.icns", format="ICNS",
                   append_images=[mac(c) for c in cac_co[:-1]])
    thu = APP / "flutter/ios/Runner/Assets.xcassets/AppIcon.appiconset"
    for a in json.loads((thu / "Contents.json").read_text(encoding="utf-8"))["images"]:
        cỡ = round(float(a["size"].split("x")[0]) * int(a["scale"].rstrip("x")))
        # iOS tự bo góc và không nhận kênh alpha.
        ve(cỡ, nen="vuong").convert("RGB").save(thu / a["filename"], format="PNG", optimize=True)
    print("xong")


if __name__ == "__main__":
    main()
