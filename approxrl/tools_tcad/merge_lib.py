"""Merge Liberty files into one (header of the first file, the cell groups of
all files), as ORFS's mergeLib.pl does, dropping the cells that ORFS marks
dont_use for ASAP7 (fractional drive strengths, scan and clock-gating cells).
Runs in WSL:

    python3 merge_lib.py out.lib in1.lib[.gz] in2.lib[.gz] ...
"""
import fnmatch
import gzip
import re
import sys

DONT_USE = ("*x1p*_ASAP7*", "*xp*_ASAP7*", "SDF*", "ICG*")


def read(path):
    op = gzip.open if path.endswith(".gz") else open
    with op(path, "rt", errors="replace") as f:
        return f.read()


def cells(txt):
    """(name, text) of every top-level cell group of a library"""
    out = []
    for m in re.finditer(r"^\s*cell\s*\(\s*\"?([\w]+)\"?\s*\)\s*\{", txt, re.M):
        i, depth = m.end(), 1
        while depth:
            c = txt[i]
            depth += (c == "{") - (c == "}")
            i += 1
        out.append((m.group(1), txt[m.start():i]))
    return out


def main():
    out, srcs = sys.argv[1], sys.argv[2:]
    first = read(srcs[0])
    head = first[:re.search(r"^\s*cell\s*\(", first, re.M).start()]
    head = re.sub(r"library\s*\(\s*\"?[\w]+\"?\s*\)",
                  "library (asap7sc7p5t_merged)", head, count=1)
    seen, body = set(), []
    for p in srcs:
        for name, txt in cells(read(p)):
            if name in seen or any(fnmatch.fnmatch(name, d) for d in DONT_USE):
                continue
            seen.add(name)
            body.append(txt)
    with open(out, "w") as f:
        f.write(head + "\n".join(body) + "\n}\n")
    print(len(seen), "cells")


if __name__ == "__main__":
    main()
