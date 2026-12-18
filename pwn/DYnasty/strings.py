import re, sys
data = open(sys.argv[1], 'rb').read()
pat = re.compile(rb'[\x20-\x7e]{5,}')
for m in pat.finditer(data):
    print(m.start(), m.group().decode())
