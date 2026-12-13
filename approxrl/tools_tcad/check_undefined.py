"""List CamelCase macros used in the TCAD sources but defined nowhere."""
import glob
import re
import sys

root = sys.argv[1]
srcs = ([f"{root}/approx-rl-tcad.tex"] + glob.glob(f"{root}/tcad/*.tex")
        + glob.glob(f"{root}/tcad/data/tab_*.tex"))
defs = set()
for p in [f"{root}/data/numbers.tex", f"{root}/tcad/data/numbers_tcad.tex",
          f"{root}/approx-rl-tcad.tex"]:
    t = open(p, encoding="utf-8").read()
    defs |= set(re.findall(r"\\(?:re)?newcommand\{?\\([A-Za-z]+)", t))
    defs |= set(re.findall(r"\\def\\([A-Za-z]+)", t))
    defs |= set(re.findall(r"\\DeclareMathOperator\*?\{\\([A-Za-z]+)", t))
use = {}
for p in srcs:
    for i, line in enumerate(open(p, encoding="utf-8"), 1):
        if line.lstrip().startswith("%"):
            continue
        for m in re.findall(r"\\([A-Z][A-Za-z]+)", line):
            use.setdefault(m, []).append(f"{p.replace(chr(92), '/').split('/')[-1]}:{i}")
skip = {"IEEEPARstart", "IEEEkeywords", "IEEEauthorblockN", "IEEEauthorblockA",
        "LaTeX", "TeX", "Large", "Huge", "LARGE", "Delta", "Omega", "Theta",
        "Pi", "Sigma", "Lambda", "Phi", "Psi", "Gamma", "STATE", "FOR",
        "ENDFOR", "IF", "ENDIF", "ELSE", "REQUIRE", "ENSURE", "RETURN",
        "WHILE", "ENDWHILE", "Comment", "Require", "Ensure", "State", "For",
        "EndFor", "If", "EndIf", "Return"}
for m in sorted(use):
    if m not in defs and m not in skip:
        print(f"{m:24s} {', '.join(use[m][:4])}")
