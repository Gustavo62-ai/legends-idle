#!/usr/bin/env python3
"""Scanner de originalidade do Legends Idle.

Barra arquivos e nomes herdados do Tibia (CipSoft) em tudo o que o jogo carrega.
Uso: python3 tools/originality/scan.py [--all]
  sem --all: varre só as pastas de conteúdo nosso (content/, client-ui/, art/, infra/)
  --all:     varre também engine/ e mostra o que ainda falta substituir (débito conhecido)
Sai com código 1 se encontrar algo fora da lista de débito aceito (debt.txt).
"""
import fnmatch
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
HERE = os.path.dirname(os.path.abspath(__file__))

OUR_DIRS = ["content", "client-ui", "art", "infra"]

# Arquivos que só existem quando alguém copiou dados do cliente oficial.
FORBIDDEN_FILES = [
    "*.spr", "Tibia.dat", "Tibia.pic", "*.cwm", "appearances-*.dat",
    "catalog-content.json", "sprites-*.bmp.lzma", "key.pem",
]
# Arquivos gerados pelo nosso pipeline podem ter esses nomes dentro de art/build.
ALLOWED_GENERATED = ["art/build/*"]

TEXT_EXT = {".lua", ".xml", ".json", ".otui", ".otmod", ".otml", ".md", ".txt",
            ".yaml", ".yml", ".py", ".sql", ".html", ".cfg", ".ini"}


def load_list(name):
    path = os.path.join(HERE, name)
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return [l.strip() for l in f if l.strip() and not l.startswith("#")]


def build_word_regex():
    words = load_list("blocklist.txt")
    return re.compile(r"(?<![A-Za-z])(" + "|".join(re.escape(w) for w in words) + r")(?![A-Za-z])", re.I)


def iter_files(dirs):
    for d in dirs:
        base = os.path.join(ROOT, d)
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames[:] = [x for x in dirnames if x not in (".git", "build", "node_modules", "vcpkg_installed")]
            for fn in filenames:
                full = os.path.join(dirpath, fn)
                yield os.path.relpath(full, ROOT).replace(os.sep, "/")


def is_debt(rel, debt):
    return any(fnmatch.fnmatch(rel, pat) for pat in debt)


def scan(dirs, word_re, debt):
    problems = []
    for rel in iter_files(dirs):
        if rel.startswith("tools/originality/"):
            continue
        name = os.path.basename(rel)
        if any(fnmatch.fnmatch(name, p) for p in FORBIDDEN_FILES) and not any(fnmatch.fnmatch(rel, a) for a in ALLOWED_GENERATED):
            problems.append((rel, 0, "arquivo proibido", name))
            continue
        if os.path.splitext(name)[1].lower() not in TEXT_EXT:
            continue
        try:
            with open(os.path.join(ROOT, rel), encoding="utf-8", errors="ignore") as f:
                for i, line in enumerate(f, 1):
                    m = word_re.search(line)
                    if m:
                        problems.append((rel, i, "nome bloqueado", m.group(1)))
        except OSError:
            pass
    fresh = [p for p in problems if not is_debt(p[0], debt)]
    owed = [p for p in problems if is_debt(p[0], debt)]
    return fresh, owed


def main():
    scan_all = "--all" in sys.argv
    dirs = OUR_DIRS + (["engine"] if scan_all else [])
    dirs = [d for d in dirs if os.path.isdir(os.path.join(ROOT, d))]
    fresh, owed = scan(dirs, build_word_regex(), load_list("debt.txt"))
    for rel, line, kind, what in fresh:
        print(f"ERRO  {rel}:{line}  {kind}: {what}")
    if scan_all:
        files = sorted({p[0] for p in owed})
        print(f"\nDébito conhecido (aceito por enquanto, ver debt.txt): {len(owed)} ocorrências em {len(files)} arquivos")
    print(f"\n{len(fresh)} problema(s) novos em {', '.join(dirs)}")
    return 1 if fresh else 0


if __name__ == "__main__":
    sys.exit(main())
