import sys,random,math
W,H=80,25
def load(src):
    g=[[32]*W for _ in range(H)]
    for y,l in enumerate(src.split('\n')[:H]):
        for x,c in enumerate(l[:W]): g[y][x]=ord(c)
    return g
def run(src,inp,trace=None,maxsteps=10**7):
    g=load(src);st=[];x=y=0;dx,dy=1,0;sm=False;inp=list(inp.encode());out=[]
    pop=lambda: st.pop() if st else 0
    writes=[]
    for n in range(maxsteps):
        c=g[y][x]
        if trace is not None: trace.append((x,y,c,list(st[-6:])))
        if sm:
            if c==34: sm=False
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
            elif ch in '><^v?':
                dx,dy={'>':(1,0),'<':(-1,0),'^':(0,-1),'v':(0,1),'?':(1,0)}[ch]
            elif ch=='_': dx,dy=((1,0) if pop()==0 else (-1,0))
            elif ch=='|': dx,dy=((0,1) if pop()==0 else (0,-1))
            elif ch=='"': sm=True
            elif ch==':': v=pop(); st+=[v,v]
            elif ch=='\\': b,a=pop(),pop(); st+=[b,a]
            elif ch=='$': pop()
            elif ch=='.': out.append(str(pop())+' ')
            elif ch==',': out.append(chr(pop()%0x110000))
            elif ch=='#': x,y=(x+dx)%W,(y+dy)%H
            elif ch=='g':
                yy,xx=pop(),pop(); st.append(g[yy][xx] if 0<=xx<W and 0<=yy<H else 0)
            elif ch=='p':
                yy,xx,v=pop(),pop(),pop()
                if 0<=xx<W and 0<=yy<H: g[yy][xx]=v; writes.append((n,xx,yy,v))
            elif ch=='&': st.append(-1)
            elif ch=='~': st.append(inp.pop(0) if inp else -1)
            elif ch=='@': return ''.join(out),g,writes,n
        x,y=(x+dx)%W,(y+dy)%H
    raise RuntimeError('step limit')
if __name__=='__main__':
    src=open(sys.argv[1]).read(); inp=sys.argv[2]
    t=[]
    o,g,w,n=run(src,inp,t)
    print(repr(o),n,'steps')
    open('trace.txt','w').write('\n'.join('%d,%d %s %s'%(x,y,chr(c) if 32<=c<127 else c,s) for x,y,c,s in t))
    # write summary
    from collections import Counter
    print(Counter((a,b) for a,b,_,_ in t).most_common(5))
    print('last writes',w[-10:])
