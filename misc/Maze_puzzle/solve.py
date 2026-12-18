import json,sys
sys.path.insert(0,'.')
from probe import M
D={'w':(0,-1),'s':(0,1),'a':(-1,0),'d':(1,0)}
OPP={'w':'s','s':'w','a':'d','d':'a'}
nodes={(0,0):{'exits':1}}   # pos -> info
walls={}                    # (pos,dir) -> result
events=[]                   # unusual responses
sys.setrecursionlimit(100000)
m=None
def fresh(path):
    global m
    m=M()
    for c in path:
        r=m.mv(c)
        if not r.startswith('Moved'): raise RuntimeError('replay failed %s %r'%(path,r))
def add(p,c): return (p[0]+D[c][0],p[1]+D[c][1])
def explore(pos,path):
    for c in 'dsaw':
        np_=add(pos,c)
        if (pos,c) in walls: continue
        if np_ in nodes:  # already known node: skip (assume geometric)
            continue
        try: r=m.mv(c)
        except Exception as e: r='<EOF>'
        if r.startswith('Moved'):
            ex=int(r.split('exits:')[1].split(')')[0])
            nodes[np_]={'exits':ex,'path':path+c,'raw':r}
            explore(np_,path+c)
            # backtrack
            r2=m.mv(OPP[c])
            if not r2.startswith('Moved'):
                events.append((path+c,'backtrack',r2)); fresh(path)
        elif r.startswith('Blocked'):
            walls[(pos,c)]=r
        else:
            events.append((path+c,c,r)); print('EVENT',path+c,repr(r),flush=True)
            walls[(pos,c)]=r
            fresh(path)
            if 'Shaastra' in r: json.dump(events,open('events.json','w'));
fresh('')
explore((0,0),'')
json.dump({'nodes':{str(k):v for k,v in nodes.items()},'events':events},open('maze.json','w'),indent=1)
print(len(nodes),'nodes',len(events),'events')
