import sys
from elftools.elf.elffile import ELFFile
from capstone import *

fn = sys.argv[1]
f = open(fn, 'rb')
elf = ELFFile(f)

symtab = elf.get_section_by_name('.symtab')
funcs = {}
for sym in symtab.iter_symbols():
    if sym['st_info']['type'] == 'STT_FUNC' and sym['st_size'] > 0:
        funcs[sym.name] = (sym['st_value'], sym['st_size'])

text = elf.get_section_by_name('.text')
text_data = text.data()
text_addr = text['sh_addr']

md = Cs(CS_ARCH_X86, CS_MODE_64)
md.detail = True

for name, (addr, size) in sorted(funcs.items(), key=lambda x: x[1][0]):
    if name in ('main', 'login', 'check_access', 'auth', 'vuln', 'check', 'admin') or 'flag' in name.lower() or 'auth' in name.lower() or 'login' in name.lower() or 'check' in name.lower() or 'access' in name.lower() or name=='main':
        off = addr - text_addr
        code = text_data[off:off+size]
        print(f"\n=== {name} @ {hex(addr)} size={size} ===")
        for ins in md.disasm(code, addr):
            print(f"0x{ins.address:x}:\t{ins.mnemonic}\t{ins.op_str}")
