#!/usr/bin/env python3
"""Log tab-separated telemetry from BalanceBot-K4 over RFCOMM (no root needed).
Usage: python3 bt_log.py [seconds] [out.csv]   (seconds=0 -> until Ctrl+C)
"""
import socket, sys, time, csv

MAC, CH = "F4:65:0B:56:F9:1E", 1
COLS = ["t_pc","t_ms","error","sp_geser","laju","P","I","D","pwm","dt_ms"]
dur = float(sys.argv[1]) if len(sys.argv) > 1 else 0
out = sys.argv[2] if len(sys.argv) > 2 else time.strftime("log_%Y%m%d_%H%M%S.csv")

s = socket.socket(socket.AF_BLUETOOTH, socket.SOCK_STREAM, socket.BTPROTO_RFCOMM)
s.settimeout(5)
s.connect((MAC, CH))
print("connected, logging to", out)
t0 = time.time(); buf = b""; n = 0
with open(out, "w", newline="") as f:
    w = csv.writer(f); w.writerow(COLS)
    try:
        while not dur or time.time() - t0 < dur:
            try:
                d = s.recv(1024)
            except socket.timeout:
                continue
            if not d:
                print("closed by robot"); break
            buf += d
            *lines, buf = buf.split(b"\n")
            for ln in lines:
                p = ln.decode(errors="replace").replace(",", " ").split()
                if len(p) == 9:
                    try:
                        w.writerow([round(time.time() - t0, 3)] + [float(x) for x in p]); n += 1
                    except ValueError:
                        pass
            f.flush()
    except KeyboardInterrupt:
        pass
print(n, "rows in", round(time.time() - t0, 1), "s")
