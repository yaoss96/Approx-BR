"""Report TeX macros defined in both generated number files, or twice in one."""
import re
import sys

pat = re.compile(r"\\newcommand\{\\([A-Za-z]+)\}")
a = pat.findall(open(sys.argv[1], encoding="utf-8").read())
b = pat.findall(open(sys.argv[2], encoding="utf-8").read())
print("defined in both:", sorted(set(a) & set(b)))
print("repeated in second:", sorted({x for x in b if b.count(x) > 1}))
