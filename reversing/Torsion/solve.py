# Torsion solver: invert the self-modifying Befunge transform step by step using the VM itself.
import sys,math,copy
W,H=80,25
class VM:
    def __init__(s,src,inp=''):
        s.g=[[32]*W for _ in range(H)]
        for y,l in enumerate(src.split('\n')[:H]):
            for x,c in enumerate(l[:W]): s.g[y][x]=ord(c)
        s.st=[];s.x=s.y=0;s.dx,s.dy=1,0;s.sm=False;s.inp=list(inp.encode());s.out=[];s.done=False
    def snap(s): return ([r[:] for r in s.g],s.st[:],s.x,s.y,s.dx,s.dy,s.sm,s.inp[:])
    @staticmethod
    def restore(sn):
        v=VM.__new__(VM);v.g=[r[:] for r in sn[0]];v.st=sn[1][:];v.x,v.y,v.dx,v.dy,v.sm=sn[2:7];v.inp=sn[7][:];v.out=[];v.done=False
        return v
    def step(s):
        """execute one cell; returns (x,y,val) if a p wrote into row 1, else None"""
        g=s.g;st=s.st;c=g[s.y][s.x];w=None
        pop=lambda: st.pop() if st else 0
        if s.sm:
            if c==34: s.sm=False
            else: st.append(c)
        else:
            ch=chr(c) if 0<=c<0x110000 else ' '
            if ch.isdigit(): st.append(c-48)
            elif ch=='+': b,a=pop(),pop(); st.append(a+b)
            elif ch=='-': b,a=pop(),pop(); st.append(a-b)
            elif ch=='*': b,a=pop(),pop(); st.append(a*b)
            elif ch=='/': b,a=pop(),pop(); st.append(int(a/b) if b else 0)
            elif ch=='%': b,a=pop(),pop(); st.append(int(math.fmod(a,b)) if b else 0)
            elif ch=='!': st.append(int(pop()==0))
            elif ch=='`': b,a=pop(),pop(); st.append(int(a>b))
            elif ch in '><^v': s.dx,s.dy={'>':(1,0),'<':(-1,0),'^':(0,-1),'v':(0,1)}[ch]
            elif ch=='_': s.dx,s.dy=((1,0) if pop()==0 else (-1,0))
            elif ch=='|': s.dx,s.dy=((0,1) if pop()==0 else (0,-1))
            elif ch=='"': s.sm=True
            elif ch==':': v=pop(); st+=[v,v]
            elif ch=='\\': b,a=pop(),pop(); st+=[b,a]
            elif ch=='$': pop()
            elif ch=='.': s.out.append(str(pop())+' ')
            elif ch==',': s.out.append(chr(pop()%0x110000))
            elif ch=='#': s.x,s.y=(s.x+s.dx)%W,(s.y+s.dy)%H
            elif ch=='g':
                yy,xx=pop(),pop(); st.append(g[yy][xx] if 0<=xx<W and 0<=yy<H else 0)
            elif ch=='p':
                yy,xx,v=pop(),pop(),pop()
                if 0<=xx<W and 0<=yy<H:
                    g[yy][xx]=v
                    if yy==1: w=(xx,yy,v)
            elif ch=='~': st.append(s.inp.pop(0) if s.inp else -1)
            elif ch=='@': s.done=True
        s.x,s.y=(s.x+s.dx)%W,(s.y+s.dy)%H
        return w
    def run_to_row1_write(s,limit=5000):
        for _ in range(limit):
            w=s.step()
            if w: return w
            if s.done: return None
        return None
src=open('work/z/torsion.bf').read()
lines=src.split('\n')
TGT=[(ord(lines[2][i])-65)*16+ord(lines[3][i])-65 for i in range(1,33)]
def forward_snaps(inp):
    vm=VM(src,inp);snaps=[];ws=[]
    while not vm.done and len(snaps)<161:
        w=vm.step()
        if w: snaps.append(vm.snap());ws.append(w)
        if len(vm.out)>0 and vm.done: break
    return snaps,ws,vm
if __name__=='__main__':
    snaps,ws,_=forward_snaps('A'*32)
    print(len(snaps),'row1 writes; first',ws[:3],'step writes',ws[32:35])
    # check code-state independence of input
    snaps2,ws2,_=forward_snaps('Shaastra{'+'B'*23)
    diff=0
    for k in (31,50,100,159):
        a=snaps[k][0];b=snaps2[k][0]
        d=[(x,y) for y in range(H) for x in range(W) if y!=1 and a[y][x]!=b[y][x]]
        print('snap',k,'non-buf grid diffs',d[:10], 'stack equal?',snaps[k][1]==snaps2[k][1])
