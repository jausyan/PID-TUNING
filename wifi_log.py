#!/usr/bin/env python3
"""Record BalanceBot telemetry over WiFi (robot AP) into a .txt file. No internet needed.

Usage:
  python3 wifi_log.py                       # auto-probe 192.168.4.1 on common TCP ports, record 15 s
  python3 wifi_log.py -d 20 -o run1.txt     # 20 s, custom file
  python3 wifi_log.py -p 81                 # force TCP port
  python3 wifi_log.py --url http://192.168.4.1/log   # HTTP streaming endpoint instead of raw TCP

Press Ctrl+C any time to stop early; the file is still saved.
Output: header line + raw telemetry lines (t_ms,error,sp_geser,laju,P,I,D,pwm,dt_ms), each prefixed
by nothing - exactly what the robot sent, so the file can be pasted/analysed as-is.
"""
import argparse, socket, sys, time, urllib.request

HEADER = "t_ms,error,sp_geser,laju,P,I,D,pwm,dt_ms"
PORTS = [23, 81, 80, 8080, 8888, 5000, 3333, 7000, 1234, 4210]

ap = argparse.ArgumentParser()
ap.add_argument("-H", "--host", default="192.168.4.1")
ap.add_argument("-p", "--port", type=int)
ap.add_argument("--url")
ap.add_argument("-d", "--duration", type=float, default=15)
ap.add_argument("-o", "--out", default=time.strftime("run_%Y%m%d_%H%M%S.txt"))
a = ap.parse_args()


def looks_like_data(b: bytes) -> bool:
    t = b.decode(errors="replace")
    return t.count(",") >= 8 or len(t.split()) >= 9 or "t_ms" in t


def probe():
    ports = [a.port] if a.port else PORTS
    for p in ports:
        try:
            s = socket.create_connection((a.host, p), timeout=2)
        except OSError:
            print(f"port {p}: closed")
            continue
        s.settimeout(3)
        try:
            d = s.recv(512)
        except socket.timeout:
            d = b""
        if d and looks_like_data(d):
            print(f"port {p}: telemetry found")
            return s, d
        print(f"port {p}: open, but no telemetry ({'http?' if d[:4]==b'HTTP' else 'silent'})")
        s.close()
    return None, b""


def record_tcp(s, first, f):
    buf, t0, n = first, time.time(), 0
    s.settimeout(2)
    while time.time() - t0 < a.duration:
        try:
            d = s.recv(2048)
        except socket.timeout:
            buf_flush = False
            continue
        if not d:
            print("closed by robot"); break
        buf += d
        *lines, buf = buf.split(b"\n")
        for ln in lines:
            ln = ln.decode(errors="replace").strip()
            if ln:
                f.write(ln + "\n"); n += 1
        f.flush()
    return n


def record_http(f):
    r = urllib.request.urlopen(a.url, timeout=5)
    t0, n = time.time(), 0
    while time.time() - t0 < a.duration:
        ln = r.readline()
        if not ln:
            print("stream ended"); break
        ln = ln.decode(errors="replace").strip()
        if ln.startswith("data:"):
            ln = ln[5:].strip()
        if ln:
            f.write(ln + "\n"); n += 1
    return n


with open(a.out, "w") as f:
    f.write("# " + HEADER + "\n")
    n = 0
    try:
        if a.url:
            n = record_http(f)
        else:
            s, first = probe()
            if not s:
                sys.exit("No telemetry port found. Is this PC on the robot's WiFi? Tell me the port/URL "
                         "(or the firmware serial-over-WiFi code) and rerun with -p / --url.")
            print(f"recording {a.duration:.0f}s -> {a.out}")
            n = record_tcp(s, first, f)
    except KeyboardInterrupt:
        pass
    except OSError as e:
        print("error:", e)
print(f"saved {n} lines to {a.out}")
