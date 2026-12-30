"""Kiểm thử các hàm Bash với cây nguồn giả, không chạy build."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


LINUX = Path(__file__).resolve().parents[1] / "linux"
BASH = r"C:\Program Files\Git\bin\bash.exe" if os.name == "nt" else "bash"
SERVER = "fixture.invalid"
KEY = "fixture-key=="
STALE = "fixture-inherited"


class BuildTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="vietdesk test ")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        shutil.copyfile(LINUX / "chung.sh", self.root / "chung.sh")
        (self.root / "src").mkdir()
        (self.root / "libs/hbb_common/src").mkdir(parents=True)
        self.config = self.root / "libs/hbb_common/src/config.rs"
        self.config.write_text('option_env!("VIETDESK_MAY_CHU")', encoding="utf-8")
        self.variables = self.root / "build.env"

    def bash(self, *args):
        # Không kế thừa BASH_ENV, cấu hình build hay thông tin đăng nhập.
        env = {k: os.environ[k] for k in ("PATH", "SystemRoot") if k in os.environ}
        return subprocess.run(
            [BASH, "--noprofile", "--norc", *args], cwd=self.root, env=env,
            capture_output=True, timeout=15,
        )

    def run_script(self, script, expected=0):
        result = self.bash("-c", """
            set -euo pipefail
            export HOME="$PWD" TC="$PWD/tc" WORKROOT="$PWD/work"
            source ./chung.sh
        """ + script, "test", SERVER, KEY, STALE)
        for value in (SERVER, KEY, STALE):
            if value.encode() in result.stdout + result.stderr:
                self.fail("Script in giá trị biến build ra stdout hoặc stderr")
        self.assertEqual(result.returncode, expected)
        return result

    def load(self, check="", *, public=False, expected=0):
        return self.run_script(f"""
            export VIETDESK_MAY_CHU="$3" VIETDESK_KHOA="$3"
            export VIETDESK_BIEN=build.env VIETDESK_CONG_KHAI={int(public)}
            nap_bien .
            {check}
        """, expected)

    def test_syntax(self):
        for path in sorted(LINUX.glob("*.sh")):
            with self.subTest(script=path.name):
                result = self.bash("-n", path.as_posix())
                self.assertEqual(result.returncode, 0)

    def test_public_clears_inherited_variables(self):
        self.variables.write_bytes(f"VIETDESK_MAY_CHU={SERVER}\nVIETDESK_KHOA={KEY}\n".encode())
        self.load("[[ ! -v VIETDESK_MAY_CHU && ! -v VIETDESK_KHOA ]]", public=True)

    def test_without_marker_clears_inherited_variables(self):
        self.config.unlink()
        self.load("[[ ! -v VIETDESK_MAY_CHU && ! -v VIETDESK_KHOA ]]")

    def test_private_requires_file(self):
        result = self.load(expected=1)
        self.assertIn("thiếu tệp biến build".encode(), result.stderr)

    def test_private_requires_both_variables(self):
        for name, value in (("VIETDESK_MAY_CHU", SERVER), ("VIETDESK_KHOA", KEY)):
            with self.subTest(present=name):
                self.variables.write_bytes(f"{name}={value}\n".encode())
                result = self.load(expected=1)
                self.assertIn(b"VIETDESK_MAY_CHU", result.stderr)
                self.assertIn(b"VIETDESK_KHOA", result.stderr)

    def test_private_exports_crlf_values(self):
        # sed của Git Bash tự bỏ CR trước LF. Thử thêm CR cuối tệp để kiểm tra
        # chính script có loại CR cả khi công cụ hệ thống không làm thay.
        server = f"VIETDESK_MAY_CHU={SERVER}"
        key = f"VIETDESK_KHOA={KEY}"
        for first, last, end in ((server, key, "\r\n"), (server, key, "\r"), (key, server, "\r")):
            with self.subTest(end=end, key_first=first == key):
                self.variables.write_bytes(f"{first}\r\n{last}{end}".encode())
                # Kiểm tra trong tiến trình con để phát hiện cả trường hợp quên export.
                self.load("""
                    bash -c '[[ $VIETDESK_MAY_CHU == "$1" && $VIETDESK_KHOA == "$2" ]]' test "$1" "$2"
                """)

    def test_version_uses_package_before_dependencies(self):
        (self.root / "Cargo.toml").write_bytes(
            b'[package]\nversion = "1.2.3"\n[dependencies.example]\nversion = "4.5.6"\n'
        )
        result = self.run_script("phien_ban .")
        self.assertEqual(result.stdout, b"1.2.3\n")


if __name__ == "__main__":
    unittest.main(verbosity=2)
