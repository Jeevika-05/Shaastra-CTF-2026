#!/usr/bin/env python3
# Solve for Bananino license key using constraints recovered from disassembly.
# Usage: python3 -I solve.py work/bananino
import sys, string
d = open(sys.argv[1], "rb").read()
# .rodata is mapped 1:1 with file offsets here (vaddr 0x2020 / 0x2040 == file offset)
T = d[0x2020:0x2020 + 11]   # target for (3*k[i] + k[i+1]) & 0xff, i=0..10
R = d[0x2040:0x2040 + 32]   # reward bytes
print("T =", T.hex(), " R =", R.hex())
alnum = set(string.ascii_letters.encode() + string.digits.encode())
inv3 = pow(3, -1, 256)
sols = []
for k11 in alnum:
    k = [0] * 12
    k[11] = k11
    for i in range(10, -1, -1):
        k[i] = ((T[i] - k[i + 1]) * inv3) & 0xff
    if not all(c in alnum for c in k):
        continue
    x = 0
    for c in k: x ^= c
    if x != 9:
        continue
    out = bytes(((R[i] ^ k[i % 12]) ^ ((7 * i) & 0xff)) & 0xff for i in range(32))
    sols.append((bytes(k).decode(), out))
for key, out in sols:
    print(key, out)
