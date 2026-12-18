# Torsion: closed-form model of the Befunge checker, forward + inverse (derived from the code, validated against the VM)
import sys;sys.path.insert(0,'.')
src=open('work/z/torsion.bf').read()
L=src.split('\n')
def code(x,y): return ord(L[y][x]) if y<len(L) and x<len(L[y]) else 32
TGT=[(ord(L[2][i])-65)*16+ord(L[3][i])-65 for i in range(1,33)]
M=251;C=63001
def A_seq():
    A=137;out=[]
    for k in range(128):
        j=k%32;r=k//32
        B=(A+3*j+r)%79
        row=(A%3)+(A%3)//2+6
        A=(7*A+code(B,row))%M
        out.append(A)
    return out
AS=A_seq()
def fwd(inp):
    b=list(inp);T=None
    for k in range(128):
        j=k%32
        if k==0: d,s=3,1
        else: d=1+T%9; s=1 if T%2==0 else -1
        v=(d*b[j]+s*b[(j-1)%32]*b[(j+1)%32]+AS[k]+C)%M
        b[j]=v;T=v
    return b
def inv(b):
    b=list(b)
    for k in range(127,-1,-1):
        j=k%32
        prev=b[(j-1)%32];nxt=b[(j+1)%32]
        if k==0: d,s=3,1
        else: d=1+prev%9; s=1 if prev%2==0 else -1
        old=((b[j]-s*prev*nxt-AS[k]-C)*pow(d,-1,M))%M
        b[j]=old
    return b
if __name__=='__main__':
    from solve import VM
    import random
    for _ in range(3):
        inp=[random.randint(32,126) for _ in range(32)]
        vm=VM(src,bytes(inp).decode());
        while not vm.done: vm.step()
        res=[vm.g[1][i] for i in range(1,33)]
        print('model matches VM:',res==fwd(inp),'inv roundtrip:',inv(fwd(inp))==inp)
    sol=inv(TGT);print(sol);print(bytes(sol))
