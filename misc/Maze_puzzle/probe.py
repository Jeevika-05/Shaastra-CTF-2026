import socket,time,sys
H,P="34.14.161.157",5002
class M:
    def __init__(s):
        s.s=socket.create_connection((H,P),timeout=15); s.s.settimeout(4); s.buf=b''
        s.first=s.read()
    def read(s):
        out=b''
        while True:
            try:
                c=s.s.recv(4096)
            except socket.timeout: break
            if not c: out+=b'<EOF>';break
            out+=c
            if out.rstrip().endswith(b'Move>') : break
        return out.decode(errors='replace')
    def mv(s,c):
        s.s.sendall(c.encode()+b'\n'); return s.read()
if __name__=="__main__":
    m=M(); print(repr(m.first))
    for c in sys.argv[1]:
        r=m.mv(c); print(c,repr(r))
        if 'EOF' in r: break
