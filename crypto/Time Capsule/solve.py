#!/usr/bin/env python3
# Brute-force the capsule key: sha256(str(ms_epoch))[:16]. Note gives 28 Nov 2026 11:47 PM Chennai (IST, UTC+5:30).
import hashlib, sys, datetime as dt
from Cryptodome.Cipher import AES
data = open(sys.argv[1], "rb").read()
iv, ct = data[:16], data[16:]
tz = dt.timezone(dt.timedelta(hours=5, minutes=30))
def try_range(start_s, span_s=60):
    for ms in range(start_s*1000, (start_s+span_s)*1000):
        key = hashlib.sha256(str(ms).encode()).digest()[:16]
        pt = AES.new(key, AES.MODE_CBC, iv).decrypt(ct)
        n = pt[-1]
        if 1 <= n <= 16 and pt.endswith(bytes([n])*n):
            try: txt = pt[:-n].decode()
            except UnicodeDecodeError: continue
            if txt.isprintable() or "Shaastra" in txt:
                return ms, txt
base = int(dt.datetime(2026,11,28,23,47,0,tzinfo=tz).timestamp())
r = try_range(base)
print(r)
