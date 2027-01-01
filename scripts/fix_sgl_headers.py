"""Copie les en-têtes SGL/SBL utiles de Jo Engine dans un dossier du projet en corrigeant
les commentaires imbriqués (« /* » à l'intérieur d'un commentaire) introduits par
la traduction des commentaires japonais, qui cassent la compilation avec GCC.

Usage : python fix_sgl_headers.py <Compiler/COMMON/SGL_302j/INC> <dossier de sortie>

Ces en-têtes appartiennent à Sega : ne pas publier les copies, les recréer avec ce script."""
import os
import sys

SRC, DST = sys.argv[1], sys.argv[2]
HEADERS = ["SEGA_SYS.H", "SEGA_INT.H", "SEGA_CDC.H", "SEGA_GFS.H", "SEGA_BUP.H", "SEGA_SND.H", "MACHINE.H"]


def fix(text):
    out = []
    i, n = 0, len(text)
    in_comment = in_string = False
    depth = 0
    while i < n:
        two = text[i:i + 2]
        c = text[i]
        if in_comment:
            if two == "*/":
                if depth > 0:
                    depth -= 1
                    out.append("* /")
                else:
                    in_comment = False
                    out.append(two)
                i += 2
                continue
            if two == "/*":
                depth += 1
                out.append("/ *")
                i += 2
                continue
            out.append(c)
            i += 1
        elif in_string:
            out.append(c)
            if c == "\\":
                out.append(text[i + 1])
                i += 2
                continue
            if c == '"':
                in_string = False
            i += 1
        else:
            if two == "/*":
                in_comment = True
                out.append(two)
                i += 2
                continue
            if c == '"':
                in_string = True
            out.append(c)
            i += 1
    return "".join(out)


for h in HEADERS:
    raw = open(os.path.join(SRC, h), "rb").read()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        text = raw.decode("cp932", errors="replace")
    text = fix(text.replace("\r\n", "\n"))
    open(os.path.join(DST, h.lower()), "w", encoding="utf-8", newline="").write(text)
    print("corrigé :", h.lower())
