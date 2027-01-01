"""Lecture des registres SH-2 dans une sauvegarde d'état Mednafen (.mc0) pour le débogage :
affiche PC, R0-R15, GBR/VBR/SR et MACH/MACL/PR du maître et de l'esclave, avec les symboles
correspondants du fichier .map de l'édition de liens.

Usage : python mednafen_state.py <fichier.mc0> [fichier.map]
"""
import bisect
import gzip
import re
import struct
import sys


def find_section(d, name):
    """Les sections sont précédées d'un nom de 32 octets et d'une taille (u32 LE)."""
    key = name.encode("ascii") + b"\0"
    i = d.find(key)
    while i >= 0:
        if d[i:i + 32].split(b"\0")[0] == name.encode("ascii"):
            size = struct.unpack_from("<I", d, i + 32)[0]
            return d[i + 36:i + 36 + size]
        i = d.find(key, i + 1)
    return None


def variables(sec):
    p = 0
    while p < len(sec):
        n = sec[p]
        name = sec[p + 1:p + 1 + n].decode("ascii", "replace")
        size = struct.unpack_from("<I", sec, p + 1 + n)[0]
        yield name, sec[p + 5 + n:p + 5 + n + size]
        p += 5 + n + size


def load_map(path):
    syms = []
    for line in open(path, encoding="utf-8", errors="replace"):
        m = re.match(r"\s+0x([0-9a-f]{8,16})\s+([A-Za-z_]\w*)\s*$", line)
        if m:
            syms.append((int(m.group(1), 16), m.group(2)))
    syms.sort()
    return syms


def lookup(syms, addr):
    i = bisect.bisect_right([s[0] for s in syms], addr) - 1
    if i < 0 or addr < 0x06004000:
        return "(BIOS/hors programme)"
    return "%s+0x%x" % (syms[i][1], addr - syms[i][0])


def read_mem(d, addr, length):
    """Lit la WRAM (basse ou haute) ; Mednafen stocke des mots 16 bits petit-boutistes."""
    main = dict(variables(find_section(d, "MAIN")))
    addr &= 0x0FFFFFFF
    if 0x06000000 <= addr < 0x08000000:
        ram, off = main["WorkRAMH"], addr & 0xFFFFF
    elif 0x00200000 <= addr < 0x00300000:
        ram, off = main["WorkRAML"], addr & 0xFFFFF
    else:
        return None
    out = bytearray()
    for a in range(off & ~1, off + length + 1, 2):
        w = struct.unpack_from("<H", ram, a)[0]
        out += bytes([w >> 8, w & 0xFF])
    s = off & 1
    return bytes(out[s:s + length])


def main():
    d = gzip.decompress(open(sys.argv[1], "rb").read())
    syms = load_map(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].endswith(".map") else []
    if "--dump" in sys.argv:
        i = sys.argv.index("--dump")
        addr, length, out = int(sys.argv[i + 1], 16), int(sys.argv[i + 2], 0), sys.argv[i + 3]
        open(out, "wb").write(read_mem(d, addr, length))
        print("écrit %s (%d octets depuis %08x)" % (out, length, addr))
        return
    for cpu in ("SH2-M", "SH2-S"):
        sec = find_section(d, cpu)
        if sec is None:
            continue
        regs = dict(variables(sec))
        u32 = lambda b: struct.unpack("<%dI" % (len(b) // 4), b)
        pc = u32(regs["PC"])[0]
        r = u32(regs["R"])
        sr, gbr, vbr = u32(regs["CtrlRegs"])[:3]
        mach, macl, pr = u32(regs["SysRegs"])[:3]
        print("== %s  PC=%08x %s" % (cpu, pc, lookup(syms, pc)))
        print("   PR=%08x %s" % (pr, lookup(syms, pr)))
        print("   SR=%08x GBR=%08x VBR=%08x" % (sr, gbr, vbr))
        print("   R:", " ".join("%08x" % x for x in r))
        stack = read_mem(d, r[15], 64)
        if stack:
            words = struct.unpack(">16I", stack)
            print("   pile:", " ".join("%08x" % x for x in words))
            for x in words:
                if 0x06004000 <= x < 0x06100000 and syms:
                    print("     %08x %s" % (x, lookup(syms, x)))


if __name__ == "__main__":
    main()
