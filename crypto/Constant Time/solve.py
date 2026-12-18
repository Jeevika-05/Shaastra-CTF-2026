#!/usr/bin/env python3
# ctaes.py's S-box is affine (no GF inversion) => whole cipher is affine over GF(2):
#   E_K(P) = M*P xor c(K), with M independent of K.
# So with a known-plaintext pair (memo) we get delta = c(K) xor c(0) and can decrypt with the zero key.
# Usage: python3 -I solve.py work/ct
import sys, os
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(sys.argv[1]))   # directory holding a copy of ctaes.py
import ctaes
d = sys.argv[1]
memo = open(os.path.join(d, "memo.txt"), "rb").read()
memo_enc = open(os.path.join(d, "memo.txt.enc"), "rb").read()
vault_enc = open(os.path.join(d, "vault.txt.enc"), "rb").read()
rk0 = ctaes.expand_key(bytes(16))
padded = memo + bytes([16 - len(memo) % 16]) * (16 - len(memo) % 16)
blocks = lambda b: [b[i:i+16] for i in range(0, len(b), 16)]
xor = lambda a, b: bytes(x ^ y for x, y in zip(a, b))
deltas = {xor(c, ctaes.encrypt_block(p, rk0)) for p, c in zip(blocks(padded), blocks(memo_enc))}
print("distinct deltas over all memo blocks (must be 1):", len(deltas))
delta = deltas.pop()
print("delta =", delta.hex())
pt = b"".join(ctaes.decrypt_block(xor(c, delta), rk0) for c in blocks(vault_enc))
print(pt)
print(pt[:-pt[-1]].decode(errors="replace"))
