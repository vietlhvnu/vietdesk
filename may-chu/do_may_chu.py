#!/usr/bin/env python3
"""Đo máy chủ riêng bằng đúng giao thức RustDesk, không cần cài gì thêm.

  do_may_chu.py <địa chỉ> <khoá công khai> [--id ID] [--tre-toi-da MS]

Thoát 0 khi: hbbs trả lời TCP + UDP, hbbr chuyển tiếp với khoá đúng, từ chối khoá sai,
độ trễ qua hbbr trong ngưỡng, và (nếu có --id) thiết bị đó đang trực tuyến.
"""
import argparse, os, socket, statistics, sys, threading, time, uuid


def varint(n):
    ra = b""
    while n > 0x7F:
        ra += bytes([n & 0x7F | 0x80]); n >>= 7
    return ra + bytes([n])


def truong(so, du_lieu):
    return varint(so << 3 | 2) + varint(len(du_lieu)) + du_lieu


def goi(du_lieu):
    n = len(du_lieu)
    if n <= 0x3F:
        return bytes([n << 2]) + du_lieu
    return (n << 2 | 1).to_bytes(2, "little") + du_lieu


def doc_du(s, n):
    ra = b""
    while len(ra) < n:
        m = s.recv(n - len(ra))
        if not m:
            raise ConnectionError("máy chủ đóng kết nối")
        ra += m
    return ra


def doc_goi(s):
    dau = doc_du(s, 1)
    dai = (dau[0] & 3) + 1
    return doc_du(s, int.from_bytes(dau + doc_du(s, dai - 1), "little") >> 2)


def noi(may, cong):
    s = socket.create_connection((may, cong), 5)
    s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    s.settimeout(5)
    return s


def hbbs_tcp(may):
    with noi(may, 21115) as s:
        s.sendall(goi(truong(20, b"")))
        return doc_goi(s)[:2] == varint(21 << 3 | 2)


def hbbs_udp(may):
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.settimeout(2)
        for _ in range(3):
            s.sendto(truong(6, truong(1, b"kiemtramaychu")), (may, 21116))
            try:
                return s.recvfrom(2048)[0][:1] == varint(7 << 3 | 2)
            except socket.timeout:
                pass
    return False


def truc_tuyen(may, ma):
    with noi(may, 21115) as s:
        s.sendall(goi(truong(23, truong(1, b"kiemtramaychu") + truong(2, ma.encode()))))
        tra = doc_goi(s)
    return tra.endswith(b"\x0a\x01\x80")


def ghep(may, khoa):
    """Hai đầu cùng uuid vào hbbr; trả về cặp socket đã nối."""
    u = str(uuid.uuid4()).encode()
    cap = []
    for _ in range(2):
        s = noi(may, 21117)
        s.sendall(goi(truong(18, truong(2, u) + truong(6, khoa.encode()))))
        cap.append(s)
        time.sleep(0.4)
    return cap


def tu_choi_khoa_sai(may):
    a, b = ghep(may, "khoa-sai")
    with a, b:
        try:
            a.sendall(b"x")
            b.settimeout(2)
            return b.recv(1) == b""
        except socket.timeout:
            return False
        except OSError:
            return True


def do_relay(may, khoa):
    a, b = ghep(may, khoa)
    with a, b:
        tre = []
        for _ in range(60):
            t = time.perf_counter()
            a.sendall(b"p" * 64); doc_du(b, 64)
            b.sendall(b"q" * 64); doc_du(a, 64)
            tre.append((time.perf_counter() - t) * 1000)
        khoi, tong = os.urandom(1 << 16), 128
        gui = threading.Thread(target=lambda: [a.sendall(khoi) for _ in range(tong)], daemon=True)
        b.settimeout(20); a.settimeout(20)
        t = time.perf_counter(); gui.start(); doc_du(b, tong << 16)
        return statistics.median(tre), sorted(tre)[56], (tong << 16) * 8 / 1e6 / (time.perf_counter() - t)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("may"); p.add_argument("khoa"); p.add_argument("--id")
    p.add_argument("--tre-toi-da", type=float, default=50)
    a = p.parse_args()
    hong = 0

    def xet(ten, ham):
        nonlocal hong
        try:
            dat = ham()
        except OSError as loi:
            ten, dat = f"{ten}: {loi}", False
        print(f"  {'ĐẠT ' if dat else 'HỎNG'}  {ten}"); hong |= not dat

    xet("hbbs trả lời TCP 21115", lambda: hbbs_tcp(a.may))
    xet("hbbs trả lời UDP 21116", lambda: hbbs_udp(a.may))
    xet("hbbr từ chối khoá sai", lambda: tu_choi_khoa_sai(a.may))
    so = []
    xet("hbbr chuyển tiếp với khoá đúng", lambda: bool(so.extend(do_relay(a.may, a.khoa)) or so))
    if so:
        print(f"        trễ khứ hồi giữa {so[0]:.1f} ms, p95 {so[1]:.1f} ms, thông lượng {so[2]:.0f} Mbit/s")
        xet(f"trễ dưới {a.tre_toi_da:.0f} ms", lambda: so[0] < a.tre_toi_da)
    if a.id is not None:
        xet("thiết bị đang trực tuyến trên máy chủ riêng", lambda: truc_tuyen(a.may, a.id))
    return hong


if __name__ == "__main__":
    sys.exit(main())
