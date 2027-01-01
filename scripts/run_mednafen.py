"""Test automatique sous Mednafen : lance une image CD, prend des captures d'écran (F9) à intervalles
réguliers, envoie éventuellement des touches, puis quitte (F12). Les captures vont dans build/test/<nom>/.

Usage : python run_mednafen.py <fichier.cue> [secondes] [--every S] [--keys "t:TOUCHE,t:TOUCHE"]
  --every S : intervalle entre captures (défaut 2 s)
  --keys    : appuis clavier (mapping Mednafen par défaut de la manette Saturn), ex. "4:RETURN"
  --hold "t0-t1:TOUCHE" : touche maintenue entre t0 et t1 (secondes)
  --state   : sauvegarde d'état (F5) juste avant de quitter, copiée avec les captures
              (à décoder avec mednafen_state.py)
  --wav F   : enregistre la sortie audio émulée dans le fichier WAV F (lecture muette)
  --opt "O" : options passées telles quelles à Mednafen, ex. "-nothrottle 1 -ss.dbg_cem full"

Variables d'environnement : MEDNAFEN_EXE, SATURN_BIOS_US, SATURN_BIOS_JP, SATURN_WORK (les résultats
vont dans SATURN_WORK/build/test) et MEDNAFEN_HOME_DIR (un dossier par instance pour en lancer
plusieurs à la fois).
"""
import ctypes
import ctypes.wintypes as wt
import glob
import os
import shutil
import subprocess
import sys
import time

# Chemins configurables par variables d'environnement
PORT = os.environ.get("SATURN_WORK", os.getcwd())
MEDNAFEN = os.environ.get("MEDNAFEN_EXE", "mednafen.exe")
HOME = os.environ.get("MEDNAFEN_HOME_DIR", os.path.join(PORT, "build", "mednafen_home"))
BIOS_US_EU = os.environ.get("SATURN_BIOS_US", "mpr-17933.bin")
BIOS_JP = os.environ.get("SATURN_BIOS_JP", "sega_101.bin")

user32 = ctypes.windll.user32
WM_KEYDOWN, WM_KEYUP = 0x100, 0x101
VK = {"F12": (0x7B, 0x58), "F9": (0x78, 0x43), "F5": (0x74, 0x3F), "RETURN": (0x0D, 0x1C), "UP": (0x26, 0x48),
      "DOWN": (0x28, 0x50), "LEFT": (0x25, 0x4B), "RIGHT": (0x27, 0x4D), "SPACE": (0x20, 0x39),
      "TAB": (0x09, 0x0F), "BACKSPACE": (0x08, 0x0E)}
for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789":
    VK[c] = (ord(c), user32.MapVirtualKeyW(ord(c), 0))
# pavé numérique : boutons A B C X Y Z de la manette Saturn (configuration Mednafen par défaut ;
# croix = W A S D, START = RETURN)
for n, scan in zip(range(1, 7), (0x4F, 0x50, 0x51, 0x4B, 0x4C, 0x4D)):
    VK["KP%d" % n] = (0x60 + n, scan)


def find_window(pid):
    found = []

    @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def cb(hwnd, _):
        p = wt.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(p))
        if p.value == pid and user32.IsWindowVisible(hwnd):
            found.append(hwnd)
        return True

    user32.EnumWindows(cb, 0)
    return found[0] if found else None


def key(hwnd, k, down):
    vk, sc = VK[k]
    if down:
        user32.PostMessageW(hwnd, WM_KEYDOWN, vk, 1 | (sc << 16))
    else:
        user32.PostMessageW(hwnd, WM_KEYUP, vk, 1 | (sc << 16) | (0xC0 << 24))


def main():
    args = sys.argv[1:]
    cue = os.path.abspath(args[0])
    secs = float(args[1]) if len(args) > 1 and not args[1].startswith("--") else 8.0
    every = float(args[args.index("--every") + 1]) if "--every" in args else 2.0
    events = []  # (temps, touche, appui?)
    if "--keys" in args:
        for item in args[args.index("--keys") + 1].split(","):
            t, k = item.split(":")
            events += [(float(t), k.strip().upper(), True), (float(t) + 0.15, k.strip().upper(), False)]
    if "--hold" in args:
        for item in args[args.index("--hold") + 1].split(","):
            span, k = item.split(":")
            t0, t1 = (float(x) for x in span.split("-"))
            events += [(t0, k.strip().upper(), True), (t1, k.strip().upper(), False)]
    t = every
    while t < secs:
        events += [(t, "F9", True), (t + 0.1, "F9", False)]
        t += every
    events.sort()
    name = os.path.splitext(os.path.basename(cue))[0].replace(" ", "_")
    out = os.path.join(PORT, "build", "test", name)
    if os.path.isdir(out):
        shutil.rmtree(out)
    os.makedirs(out)
    snaps = os.path.join(HOME, "snaps")
    if os.path.isdir(snaps):
        shutil.rmtree(snaps)
    os.makedirs(HOME, exist_ok=True)
    for st in glob.glob(os.path.join(HOME, "mcs", "*.mc*")):
        os.remove(st)     # sinon on recopie un état d'une exécution précédente
    env = dict(os.environ, MEDNAFEN_HOME=HOME)
    sound = ["-sound", "0"]
    if "--wav" in args:
        # enregistrement de la sortie audio émulée ; volume de lecture nul pour ne rien entendre
        wav = os.path.abspath(args[args.index("--wav") + 1])
        if os.path.exists(wav):
            os.remove(wav)       # Mednafen ne démarre pas si le fichier existe déjà
        sound = ["-sound", "1", "-sound.volume", "0", "-soundrecord", wav]
    extra = args[args.index("--opt") + 1].split() if "--opt" in args else []
    cmd = [MEDNAFEN, "-ss.bios_na_eu", BIOS_US_EU, "-ss.bios_jp", BIOS_JP] + sound + extra + [
           "-video.fs", "0", "-ss.region_default", "na", cue]
    proc = subprocess.Popen(cmd, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    t0 = time.time()
    hwnd = None
    while time.time() - t0 < 60 and hwnd is None:
        time.sleep(0.2)
        hwnd = find_window(proc.pid)
    if hwnd is None:
        proc.kill()
        raise SystemExit("fenêtre Mednafen introuvable")
    t0 = time.time()
    for t, k, down in events:
        while time.time() - t0 < t:
            time.sleep(0.02)
        key(hwnd, k, down)
    while time.time() - t0 < secs:
        time.sleep(0.1)
    if "--state" in args:
        key(hwnd, "F5", True)
        time.sleep(0.1)
        key(hwnd, "F5", False)
        time.sleep(1.0)
    key(hwnd, "F12", True)
    time.sleep(0.1)
    key(hwnd, "F12", False)
    try:
        proc.wait(15)
    except subprocess.TimeoutExpired:
        proc.kill()
    stdout = os.path.join(os.path.dirname(MEDNAFEN), "stdout.txt")
    if os.path.exists(stdout):
        shutil.copyfile(stdout, os.path.join(out, "mednafen.log"))
    for st in glob.glob(os.path.join(HOME, "mcs", "*.mc*")):
        shutil.copyfile(st, os.path.join(out, os.path.basename(st)))
    files = sorted(glob.glob(os.path.join(snaps, "*.png")), key=os.path.getmtime)
    for i, f in enumerate(files):
        shutil.copyfile(f, os.path.join(out, "snap_%02d_%04.1fs.png" % (i, every * (i + 1))))
    print("%d captures dans %s" % (len(files), out))


if __name__ == "__main__":
    main()
