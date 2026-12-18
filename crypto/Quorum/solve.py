# Quorum: 2 custodians' shares over many hours. Key byte s is the same every hour, a,b are random NONZERO.
# For each byte, any candidate s that forces a==0 or b==0 in some hour is impossible.
import csv,itertools,sys
sys.path.insert(0,'work/z')
def gmul(a,b):
    r=0
    while b:
        if b&1: r^=a
        a<<=1
        if a&0x100: a^=0x11B
        b>>=1
    return r
def ginv(a):
    r=1
    for _ in range(254): r=gmul(r,a)
    return r
def load(fn):
    return {int(r['hour']):bytes.fromhex(r['share']) for r in csv.DictReader(open(fn))}
M=load('work/z/shares_meera.csv');K=load('work/z/shares_kabir.csv')
hours=sorted(set(M)&set(K))
print(len(M),len(K),'hours common',len(hours),'share lens',{len(v) for v in M.values()}|{len(v) for v in K.values()})
# y2 = s ^ 2a ^ 4b ; y5 = s ^ 5a ^ 0x11 b   (x=2: x^2=4 ; x=5: x^2=0x11)
x1,x2=2,5
q1,q2=gmul(x1,x1),gmul(x2,x2)
det=gmul(x1,q2)^gmul(x2,q1); idet=ginv(det)
def solve_ab(d1,d2):   # d_i = y_i ^ s
    a=gmul(idet, gmul(d1,q2)^gmul(d2,q1))
    b=gmul(idet, gmul(x1,d2)^gmul(x2,d1))
    return a,b
cands=[]
for pos in range(32):
    ok=[]
    for s in range(256):
        good=True
        for h in hours:
            if len(M[h])<=pos or len(K[h])<=pos: continue
            a,b=solve_ab(M[h][pos]^s,K[h][pos]^s)
            if a==0 or b==0: good=False;break
        if good: ok.append(s)
    cands.append(ok)
print([len(c) for c in cands])
print(cands)
from Cryptodome.Cipher import AES
blob=open('work/z/vault.enc','rb').read()
def try_key(key):
    try:
        c=AES.new(key,AES.MODE_GCM,nonce=blob[:12]);return c.decrypt_and_verify(blob[28:],blob[12:28])
    except ValueError: return None
n=1
for c in cands: n*=len(c)
print('combos',n)
if n<=5_000_000:
    for combo in itertools.product(*cands):
        r=try_key(bytes(combo))
        if r: print('KEY',bytes(combo).hex());print(r.decode());break
