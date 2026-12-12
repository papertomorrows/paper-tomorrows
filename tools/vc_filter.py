"""Filter a voice_check.txt: keep only real problems (words heard differently, pauses not at punctuation)."""
import re, sys
txt = open(sys.argv[1]).read()
blocks = txt.split("\n\n")[1:]
norm = lambda t: re.sub(r"[^0-9A-Za-z가-힣]", "", t)
for b in blocks:
    m = re.search(r"SAY: (.*)", b); say = m.group(1) if m else ""
    heard = (re.search(r"HEARD: (.*)", b) or [None, ""])[1] if re.search(r"HEARD: (.*)", b) else ""
    ratio = float(re.search(r"match=([\d.]+)", b).group(1))
    # punctuation positions in normalized text
    punct, n = set(), 0
    for ch in say:
        if re.match(r"[0-9A-Za-z가-힣]", ch): n += 1
        elif ch in ",.?!…": punct.add(n)
    bad = []
    for pm in re.finditer(r"PAUSE ([\d.]+)s (?:pause near|at) \[(.*?)\|(.*?)\]", b):
        dur, left = float(pm.group(1)), pm.group(2)
        pos = norm(say).find(left + pm.group(3)[:2]) + len(left) if left else -1
        near = any(abs(pos - p) <= 2 for p in punct)
        if not near or dur > 0.9:
            bad.append(pm.group(0))
    diffs = re.findall(r"DIFF (.*)", b)
    if ratio < 0.97 or bad:
        print(b.split("\n")[0]); print("  SAY:", say); print("  HEARD:", heard)
        for d in diffs: print("  DIFF", d)
        for x in bad: print("  ", x)
        print()
