"""Voice check for shorts: speech-to-text of each narration line, compared with what was written,
plus long pauses inside a line. usage: modal run modal_app/asr_check.py --spec specs/asr_xxx.json
spec: {"id": "asr_xxx", "shorts": ["specs/pyog_sh128_x.json", ...]}"""
import json, pathlib, re, subprocess, difflib
import modal

app = modal.App("asr-check")
image = modal.Image.debian_slim(python_version="3.11").apt_install("ffmpeg").pip_install("fal-client", "requests")
KEYS = modal.Secret.from_name("paper-tomorrows-keys")


@app.function(image=image, timeout=600, secrets=[KEYS], max_containers=8)
def check(audio: bytes, text: str) -> dict:
    import fal_client, tempfile, os
    url = fal_client.upload(audio, "audio/mpeg")
    heard = ""
    words = []
    for model, extra in (("fal-ai/whisper", {"chunk_level": "word"}), ("fal-ai/whisper", {}), ("fal-ai/wizper", {})):
        try:
            res = fal_client.subscribe(model, arguments={"audio_url": url, "task": "transcribe", "language": "ko", **extra})
            heard = (res.get("text") or "").strip()
            words = [(c.get("timestamp") or [None, None], c.get("text", "")) for c in (res.get("chunks") or [])]
            break
        except Exception as exc:
            heard = f"ASR_FAILED {str(exc)[:150]}"
    f = tempfile.NamedTemporaryFile(suffix=".mp3", delete=False); f.write(audio); f.close()
    r = subprocess.run(["ffmpeg", "-v", "info", "-i", f.name, "-af", "silencedetect=noise=-40dB:d=0.42", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f.name],
                             capture_output=True, text=True).stdout)
    st = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r)]
    en = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r)]
    os.unlink(f.name)
    pauses = []
    for a, b in zip(st, en):
        if a <= 0.3 or b >= d - 0.3:
            continue
        before = [w for (t, w) in words if t and t[1] is not None and t[1] <= a + 0.15]
        after = [w for (t, w) in words if t and t[0] is not None and t[0] >= b - 0.15]
        pauses.append((a, b, before[-1].strip() if before else "", after[0].strip() if after else ""))
    return {"heard": heard, "dur": d, "pauses": pauses}


@app.local_entrypoint()
def main(spec: str):
    s = json.loads(pathlib.Path(spec).read_text())
    norm = lambda t: re.sub(r"[^0-9A-Za-z가-힣]", "", re.sub(r"<#[\d.]+#>", "", t))
    jobs = []
    for sp in s["shorts"]:
        sh = json.loads(pathlib.Path(sp).read_text())
        for v in sh["assets"]["voices"]:
            f = pathlib.Path("outputs/shorts") / sh["id"] / f"voice_{v['name']}.mp3"
            jobs.append((sh["id"], v["name"], v["text"], f.read_bytes()))
    res = list(check.starmap([(a, t) for _, _, t, a in jobs]))
    out, flagged = [], 0
    for (sid, name, text, _), r in zip(jobs, res):
        exp, got = norm(text), norm(r["heard"])
        ratio = difflib.SequenceMatcher(None, exp, got).ratio()
        diffs = [f"{op}: [{exp[max(0,a0-4):a0]}|{exp[a0:a1]}|{exp[a1:a1+4]}] -> [{got[b0:b1]}]"
                 for op, a0, a1, b0, b1 in difflib.SequenceMatcher(None, exp, got).get_opcodes() if op != "equal"]
        tagged = "<#" in text
        pauses = []
        for a, b, bw, aw in r["pauses"]:
            w = re.sub(r"[^0-9A-Za-z가-힣]", "", bw)
            ok = bool(re.search(r"[,.?!…]$", bw)) or (w and re.search(re.escape(w[-2:]) + r"[^0-9A-Za-z가-힣\s]*([,.?!…]|<#)", text))
            if not ok or b - a > 0.9:
                pauses.append(f"{b - a:.2f}s between [{bw}] and [{aw}]")
        flag = ratio < 0.97 or pauses
        flagged += bool(flag)
        out.append(f"{'!!' if flag else 'ok'} {sid} {name} match={ratio:.3f}\n  SAY: {text}\n  HEARD: {r['heard']}"
                   + "".join(f"\n  DIFF {d}" for d in diffs[:10]) + "".join(f"\n  PAUSE {p}" for p in pauses))
    o = pathlib.Path("outputs/shorts") / s["id"]
    o.mkdir(parents=True, exist_ok=True)
    rep = f"voice check: {flagged}/{len(jobs)} lines flagged\n\n" + "\n\n".join(out)
    (o / "voice_check.txt").write_text(rep)
    print(f"SHORT OK id={s['id']} " + rep.split(chr(10))[0])
