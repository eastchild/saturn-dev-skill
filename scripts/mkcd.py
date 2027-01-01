"""Construction d'une image CD Saturn bootable (CUE/BIN multipiste, style Redump).

- Piste 1 : données MODE1/2352 (synchro + en-tête + EDC/ECC), ISO9660 dont la
  zone système (secteurs 0-15) contient l'IP.BIN.
- Pistes 2..n : CD-DA (WAV 44,1 kHz 16 bits stéréo), avec un prégap de 2 s
  stocké dans le fichier de la piste (INDEX 00 / INDEX 01 00:02:00).

Le BIOS charge le premier fichier du répertoire racine (d'où le nom 0.BIN)
à l'adresse « 1st read address » de l'IP.BIN.

Le format est compatible avec Mednafen, Ymir, Kronos, SSF et SAROO
(copier le dossier dans SAROO/ISO/).
"""
import datetime
import os
import struct
import wave

import numpy as np

SECTOR = 2048
RAW = 2352


# ---------------------------------------------------------------- IP.BIN

def make_ipbin(template, title, product="T-00000", version="V1.000", date=None,
               areas="JTUE", peripherals="JAM", maker="SEGA TP ABD3D",
               first_read=0x06004000):
    ip = bytearray(template)

    def put(off, length, text):
        ip[off:off + length] = text.encode("ascii")[:length].ljust(length, b" ")

    date = date or datetime.date.today().strftime("%Y%m%d")
    put(0x00, 16, "SEGA SEGASATURN")
    put(0x10, 16, maker)
    put(0x20, 10, product)
    put(0x2A, 6, version)
    put(0x30, 8, date)
    put(0x38, 8, "CD-1/1")
    put(0x40, 16, areas)
    put(0x50, 16, peripherals)
    put(0x60, 112, title)
    struct.pack_into(">I", ip, 0xF0, first_read)
    if len(ip) > 16 * SECTOR:
        raise ValueError("IP.BIN trop grand")
    return bytes(ip).ljust(16 * SECTOR, b"\0")


# ---------------------------------------------------------------- ISO9660

def _both16(v):
    return struct.pack("<H", v) + struct.pack(">H", v)


def _both32(v):
    return struct.pack("<I", v) + struct.pack(">I", v)


def _dirdate(dt):
    return bytes([dt.year - 1900, dt.month, dt.day, dt.hour, dt.minute, dt.second, 0])


def _voldate(dt):
    return dt.strftime("%Y%m%d%H%M%S00").encode("ascii") + b"\0"


def _iso_name(name):
    base, ext = os.path.splitext(name)
    n = base.upper() + ("." + ext[1:].upper() if ext else ".")
    for c in n:
        if not (c.isdigit() or ("A" <= c <= "Z") or c in "_."):
            raise ValueError("nom ISO9660 invalide : %r" % name)
    return n


class _Node:
    def __init__(self, name, path=None):
        self.name = name          # nom ISO (sans ;1 pour les dossiers)
        self.path = path          # chemin local (fichiers)
        self.children = []
        self.lba = 0
        self.size = 0
        self.parent = None
        self.number = 0           # numéro dans la table des chemins

    @property
    def is_dir(self):
        return self.path is None


def _scan(local_dir, boot_file):
    root = _Node("\0")

    def walk(node, d):
        entries = sorted(os.listdir(d))
        for e in entries:
            p = os.path.join(d, e)
            if os.path.isdir(p):
                child = _Node(e.upper())
                walk(child, p)
            else:
                child = _Node(_iso_name(e), p)
                child.size = os.path.getsize(p)
            child.parent = node
            node.children.append(child)
        # le fichier de boot doit être le premier fichier de la racine
        node.children.sort(key=lambda c: (c.name != boot_file.upper(), c.name))

    walk(root, local_dir)
    return root


def _dir_record(node, ident, dt, lba, size, is_dir):
    ident_b = ident if isinstance(ident, bytes) else (ident + ("" if is_dir else ";1")).encode("ascii")
    ln = 33 + len(ident_b)
    ln += ln & 1
    rec = bytearray(ln)
    rec[0] = ln
    rec[2:10] = _both32(lba)
    rec[10:18] = _both32(size)
    rec[18:25] = _dirdate(dt)
    rec[25] = 2 if is_dir else 0
    rec[28:32] = _both16(1)
    rec[32] = len(ident_b)
    rec[33:33 + len(ident_b)] = ident_b
    return bytes(rec)


def build_iso(local_dir, ipbin, volume_id="AB3D", boot_file="0.BIN"):
    dt = datetime.datetime(2026, 10, 20, 12, 0, 0)
    root = _scan(local_dir, boot_file)
    root.parent = root

    dirs = []

    def collect(n):          # ordre en largeur pour la table des chemins
        queue = [n]
        while queue:
            x = queue.pop(0)
            dirs.append(x)
            queue.extend(c for c in x.children if c.is_dir)

    collect(root)
    for i, d in enumerate(dirs):
        d.number = i + 1

    # tailles des répertoires
    def dir_size(d):
        size = 34 + 34
        sector_used = 68
        for c in d.children:
            ln = 33 + len(c.name) + (0 if c.is_dir else 2)
            ln += ln & 1
            if sector_used + ln > SECTOR:
                size = (size + SECTOR - 1) // SECTOR * SECTOR
                sector_used = 0
            size += ln
            sector_used += ln
        return (size + SECTOR - 1) // SECTOR * SECTOR

    # table des chemins
    def path_table(big):
        out = bytearray()
        for d in dirs:
            ident = b"\0" if d is root else d.name.encode("ascii")
            out.append(len(ident))
            out.append(0)
            out += struct.pack(">I" if big else "<I", d.lba)
            out += struct.pack(">H" if big else "<H", d.parent.number)
            out += ident
            if len(ident) & 1:
                out.append(0)
        return bytes(out)

    pt_size = len(path_table(False))
    pt_sectors = (pt_size + SECTOR - 1) // SECTOR
    lba = 18
    lpt_lba = lba
    lba += pt_sectors
    mpt_lba = lba
    lba += pt_sectors
    for d in dirs:
        d.size = dir_size(d)
        d.lba = lba
        lba += d.size // SECTOR
    files = []

    def collect_files(d):
        for c in d.children:
            if c.is_dir:
                collect_files(c)
            else:
                files.append(c)

    collect_files(root)
    for f in files:
        f.lba = lba
        lba += max(1, (f.size + SECTOR - 1) // SECTOR)
    total = max(lba, 300)  # une piste dure au moins 4 secondes

    img = bytearray(total * SECTOR)
    img[0:16 * SECTOR] = ipbin
    # PVD
    pvd = bytearray(SECTOR)
    pvd[0] = 1
    pvd[1:6] = b"CD001"
    pvd[6] = 1
    pvd[8:40] = b"SEGA SEGASATURN".ljust(32)
    pvd[40:72] = volume_id.encode("ascii").ljust(32)
    pvd[80:88] = _both32(total)
    pvd[120:124] = _both16(1)
    pvd[124:128] = _both16(1)
    pvd[128:132] = _both16(SECTOR)
    pvd[132:140] = _both32(pt_size)
    pvd[140:144] = struct.pack("<I", lpt_lba)
    pvd[148:152] = struct.pack(">I", mpt_lba)
    pvd[156:190] = _dir_record(root, b"\0", dt, root.lba, root.size, True)
    pvd[190:318] = volume_id.encode("ascii").ljust(128)
    pvd[318:446] = b"SEGA ENTERPRISES, LTD.".ljust(128)
    pvd[446:574] = b"SEGA ENTERPRISES, LTD.".ljust(128)
    pvd[574:702] = volume_id.encode("ascii").ljust(128)
    pvd[702:739] = b"".ljust(37)
    pvd[739:776] = b"".ljust(37)
    pvd[776:813] = b"".ljust(37)
    pvd[813:830] = _voldate(dt)
    pvd[830:847] = _voldate(dt)
    pvd[847:864] = b"0000000000000000\0"
    pvd[864:881] = b"0000000000000000\0"
    pvd[881] = 1
    img[16 * SECTOR:17 * SECTOR] = pvd
    term = bytearray(SECTOR)
    term[0] = 255
    term[1:6] = b"CD001"
    term[6] = 1
    img[17 * SECTOR:18 * SECTOR] = term
    lpt, mpt = path_table(False), path_table(True)
    img[lpt_lba * SECTOR:lpt_lba * SECTOR + len(lpt)] = lpt
    img[mpt_lba * SECTOR:mpt_lba * SECTOR + len(mpt)] = mpt
    for d in dirs:
        recs = [_dir_record(d, b"\0", dt, d.lba, d.size, True),
                _dir_record(d.parent, b"\1", dt, d.parent.lba, d.parent.size, True)]
        for c in d.children:
            recs.append(_dir_record(c, c.name, dt, c.lba, c.size, c.is_dir))
        p = d.lba * SECTOR
        used = 0
        for r in recs:
            if used + len(r) > SECTOR:
                p += SECTOR - used
                used = 0
            img[p:p + len(r)] = r
            p += len(r)
            used += len(r)
    for f in files:
        data = open(f.path, "rb").read()
        img[f.lba * SECTOR:f.lba * SECTOR + len(data)] = data
    return bytes(img), {f.name: (f.lba, f.size) for f in files}


# ---------------------------------------------------------------- Mode 1 / 2352

def _luts():
    f = np.zeros(256, np.uint8)
    b = np.zeros(256, np.uint8)
    edc = np.zeros(256, np.uint32)
    for i in range(256):
        j = ((i << 1) ^ (0x11D if i & 0x80 else 0)) & 0xFF
        f[i] = j
        b[i ^ j] = i
        e = i
        for _ in range(8):
            e = (e >> 1) ^ (0xD8018001 if e & 1 else 0)
        edc[i] = e
    return f, b, edc


ECC_F, ECC_B, EDC_LUT = _luts()


def _ecc_block(sec, major_count, minor_count, major_mult, minor_inc, dest_off):
    """Calcul Reed-Solomon P ou Q, vectorisé sur tous les secteurs (sec : N x 2352)."""
    src = sec[:, 0xC:]
    size = major_count * minor_count
    for major in range(major_count):
        index = (major >> 1) * major_mult + (major & 1)
        a = np.zeros(sec.shape[0], np.uint8)
        bb = np.zeros(sec.shape[0], np.uint8)
        for _ in range(minor_count):
            t = src[:, index]
            index += minor_inc
            if index >= size:
                index -= size
            a ^= t
            bb ^= t
            a = ECC_F[a]
        a = ECC_B[ECC_F[a] ^ bb]
        sec[:, dest_off + major] = a
        sec[:, dest_off + major + major_count] = a ^ bb


def _bcd(v):
    return (v // 10) * 16 + v % 10


def mode1_encode(iso, start_lba=0):
    n = len(iso) // SECTOR
    sec = np.zeros((n, RAW), np.uint8)
    sec[:, 1:11] = 0xFF
    for i in range(n):
        fad = start_lba + i + 150
        m, s, f = fad // 4500, (fad // 75) % 60, fad % 75
        sec[i, 12:16] = (_bcd(m), _bcd(s), _bcd(f), 1)
    sec[:, 16:16 + SECTOR] = np.frombuffer(iso, np.uint8).reshape(n, SECTOR)
    edc = np.zeros(n, np.uint32)
    for k in range(0x810):
        edc = (edc >> 8) ^ EDC_LUT[(edc ^ sec[:, k]) & 0xFF]
    sec[:, 0x810:0x814] = edc.astype("<u4").view(np.uint8).reshape(n, 4)
    _ecc_block(sec, 86, 24, 2, 86, 0x81C)
    _ecc_block(sec, 52, 43, 86, 88, 0x81C + 0xAC)
    return sec.tobytes()


# ---------------------------------------------------------------- pistes audio

def wav_to_cdda(path):
    with wave.open(path, "rb") as w:
        if (w.getnchannels(), w.getsampwidth(), w.getframerate()) != (2, 2, 44100):
            raise ValueError("%s : il faut du PCM 44,1 kHz 16 bits stéréo" % path)
        data = w.readframes(w.getnframes())
    pad = (-len(data)) % RAW
    return data + b"\0" * pad


def build_disc(out_dir, base_name, cd_dir, ipbin, audio_wavs=(), volume_id="AB3D"):
    os.makedirs(out_dir, exist_ok=True)
    iso, layout = build_iso(cd_dir, ipbin, volume_id)
    t1 = "%s (Track 01).bin" % base_name
    open(os.path.join(out_dir, t1), "wb").write(mode1_encode(iso))
    cue = ['FILE "%s" BINARY' % t1, "  TRACK 01 MODE1/2352", "    INDEX 01 00:00:00"]
    pregap = b"\0" * (150 * RAW)
    for i, wav in enumerate(audio_wavs, start=2):
        name = "%s (Track %02d).bin" % (base_name, i)
        cached = os.path.join(out_dir, name)
        # les pistes audio ne changent pas : on ne les réécrit que si nécessaire
        if not os.path.exists(cached) or os.path.getmtime(cached) < os.path.getmtime(wav):
            open(cached, "wb").write(pregap + wav_to_cdda(wav))
        cue += ['FILE "%s" BINARY' % name, "  TRACK %02d AUDIO" % i,
                "    INDEX 00 00:00:00", "    INDEX 01 00:02:00"]
    open(os.path.join(out_dir, base_name + ".cue"), "w", newline="\r\n").write("\n".join(cue) + "\n")
    return layout
