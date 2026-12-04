"""List words with double final consonants (겹받침) that Korean TTS often misreads (e.g. 기슭에서 -> 깃에서).
usage: check_gyeop.py file_or_text..."""
import sys, re, json, pathlib
DOUBLE = {3: "ㄳ", 5: "ㄵ", 6: "ㄶ", 9: "ㄺ", 10: "ㄻ", 11: "ㄼ", 12: "ㄽ", 13: "ㄾ", 14: "ㄿ", 15: "ㅀ", 18: "ㅄ"}
# common verb/adjective forms the TTS reads fine (checked by ear in earlier episodes) are not flagged
SAFE = ("않", "많", "없", "앉", "괜찮", "싫", "끊", "잃", "옳")
def scan(text):
    out = []
    for w in re.findall(r"[가-힣]+", text):
        for ch in w:
            c = ord(ch) - 0xAC00
            if 0 <= c < 11172 and c % 28 in DOUBLE and not any(w.startswith(s) or s in w for s in SAFE):
                out.append(w); break
    return out
for a in sys.argv[1:]:
    p = pathlib.Path(a)
    t = p.read_text() if p.exists() else a
    if p.suffix == ".json":
        t = " ".join(v["text"] for v in json.loads(t)["assets"]["voices"])
    found = sorted(set(scan(t)))
    print(a, "->", ", ".join(found) if found else "none")
