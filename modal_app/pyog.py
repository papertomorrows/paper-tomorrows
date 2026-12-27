"""Play Your Own Game - calm Korean spiritual long-form pipeline.

Run: modal run modal_app/pyog.py --spec specs/pyog_ep001.json

The spec points to a Markdown script (pyog/*.md). Sections start with
<!-- section: name | visuals: kw1, kw2, ... -->. Every sentence is voiced on its own
(MiniMax Speech 2.8 HD via fal), so captions are timed exactly. Visuals are free
Pixabay stock videos found by the section keywords (AI image only as a fallback).
"""

import hashlib
import base64
import json
import math
import pathlib
import random
import re

import modal

app = modal.App("pyog-longform")
image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("ffmpeg", "fonts-noto-cjk")
    .pip_install("fal-client", "requests")
)
KEYS = modal.Secret.from_name("paper-tomorrows-keys")
CACHE = modal.Volume.from_name("paper-tomorrows-cache", create_if_missing=True)
W, H, FPS = 1920, 1080, 30
CLIP = 7.0
BLOCK_TAGS = ("cigarette", "smoking", "smoker", "tobacco", "cigar", "vape", "beer", "wine", "alcohol", "whisky",
              "drunk", "gun", "weapon", "pistol", "rifle", "blood", "knife", "drug", "syringe", "pills")   # seconds each stock clip stays on screen


def key(t: str) -> str:
    return hashlib.sha1(t.encode()).hexdigest()[:12]


@app.function(image=image, timeout=600, secrets=[KEYS], max_containers=8)
def tts(text: str, voice_id: str, speed: float, lang: str = "Korean", voice_modify: dict | None = None) -> bytes:
    import fal_client
    import requests

    args = {"prompt": text, "language_boost": lang, "output_format": "url",
            "voice_setting": {"voice_id": voice_id, "speed": speed, "vol": 1, "pitch": 0}}
    if voice_modify:
        args["voice_modify"] = voice_modify  # e.g. {"intensity": 50}: firmer, crisper sentence endings
    res = fal_client.subscribe("fal-ai/minimax/speech-2.8-hd", arguments=args)
    return requests.get(res["audio"]["url"], timeout=120).content


@app.function(image=image, timeout=600, secrets=[KEYS], max_containers=8)
def transcribe(audio: bytes, lang: str = "ko") -> str:
    """Speech-to-text of one narration clip with word times (JSON), to check what the voice actually said."""
    import fal_client
    url = fal_client.upload(audio, "audio/mpeg")
    last = None
    for model, extra in (("fal-ai/whisper", {"chunk_level": "word"}), ("fal-ai/whisper", {}), ("fal-ai/wizper", {})):
        try:
            res = fal_client.subscribe(model, arguments={"audio_url": url, "task": "transcribe", "language": lang, **extra})
            words = [(c.get("timestamp") or [None, None], c.get("text", "")) for c in (res.get("chunks") or [])]
            return json.dumps({"text": (res.get("text") or "").strip(), "words": words}, ensure_ascii=False)
        except Exception as exc:
            last = exc
    return f"ASR_FAILED {str(last)[:200]}"


def voice_check_report(chunks, sec_names, transcripts, silences_fn):
    """Compare what was said with what was written; list mismatches and long pauses inside sentences."""
    import difflib
    norm = lambda t: re.sub(r"[^0-9A-Za-z가-힣]", "", re.sub(r"<#[\d.]+#>", "", t))
    out, flagged = [], 0
    for i, (c, got) in enumerate(zip(chunks, transcripts)):
        exp = norm(c["say"]); g = norm(got)
        ratio = difflib.SequenceMatcher(None, exp, g).ratio() if exp else 1.0
        diffs = []
        sm = difflib.SequenceMatcher(None, exp, g)
        for op, a0, a1, b0, b1 in sm.get_opcodes():
            if op != "equal":
                diffs.append(f"{op}: [{exp[max(0,a0-4):a0]}|{exp[a0:a1]}|{exp[a1:a1+4]}] -> [{g[b0:b1]}]")
        # pauses: long silences; which words sit on each side (from word times), and is there punctuation there
        bad_p = []
        words = c.get("_words") or []
        for x, y in silences_fn(c["file"], 0.42):
            if x < 0.3 or y > c["d"] - 0.3:
                continue
            before = [w for (t, w) in words if t and t[1] is not None and t[1] <= x + 0.15]
            after = [w for (t, w) in words if t and t[0] is not None and t[0] >= y - 0.15]
            b_w = before[-1].strip() if before else ""; a_w = after[0].strip() if after else ""
            bw = re.sub(r"[^0-9A-Za-z가-힣]", "", b_w)
            ok_p = bool(re.search(r"[,.?!…]$", b_w))
            if not ok_p and bw:
                # punctuation in the written line right after that word?
                m = re.search(re.escape(bw[-2:]) + r"[^0-9A-Za-z가-힣\s]*[,.?!…]", c["say"])
                ok_p = bool(m)
            if not ok_p or y - x > 0.9:
                bad_p.append(f"{y - x:.2f}s between [{b_w}] and [{a_w}]")
        flag = ratio < 0.97 or bad_p
        flagged += bool(flag)
        out.append(f"{'!!' if flag else 'ok'} [{sec_names[i]}] match={ratio:.3f}\n  SAY: {c['say']}\n  HEARD: {got}"
                   + "".join(f"\n  DIFF {d}" for d in diffs[:12]) + "".join(f"\n  PAUSE {b}" for b in bad_p))
    return f"voice check: {flagged}/{len(chunks)} clips flagged\n\n" + "\n\n".join(out)


@app.function(image=image, timeout=600, secrets=[KEYS], max_containers=4)
def tts_eleven(text: str, voice_id: str, settings: dict) -> bytes:
    import os
    import requests

    r = requests.post(f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}",
                      headers={"xi-api-key": os.environ["XI_KEY"], "Content-Type": "application/json"},
                      params={"output_format": "mp3_44100_128"},
                      json={"text": text, "model_id": "eleven_multilingual_v2", "voice_settings": settings},
                      timeout=300)
    if not r.ok:
        raise RuntimeError(f"ElevenLabs {r.status_code}: {r.text[:300]}")
    return r.content


@app.function(image=image, timeout=1500, secrets=[KEYS], max_containers=6)
def animate(img: bytes, motion: str) -> bytes:
    """Hailuo 2.3 Fast image-to-video (768p, 6 s, about $0.19)."""
    import fal_client
    import requests

    import base64
    # fal storage upload started failing ("Invalid storage type"); send the image inline instead
    url = "data:image/jpeg;base64," + base64.b64encode(img).decode()
    res = fal_client.subscribe("fal-ai/minimax/hailuo-2.3-fast/standard/image-to-video",
                               arguments={"image_url": url, "prompt": motion, "duration": "6",
                                          "prompt_optimizer": False})
    return requests.get(res["video"]["url"], timeout=300).content


@app.function(image=image, timeout=600, secrets=[KEYS])
def fallback_image(prompt: str, seed: int, ref: bytes | None = None) -> bytes:
    import fal_client
    import requests

    if ref:  # same character in every scene: FLUX.2 [pro] edit with the character sheet as reference
        url = "data:image/jpeg;base64," + base64.b64encode(ref).decode()
        res = fal_client.subscribe("fal-ai/flux-2-pro/edit", arguments={
            "prompt": prompt, "seed": seed, "output_format": "jpeg", "image_urls": [url],
            "image_size": {"width": W, "height": H}})
        return requests.get(res["images"][0]["url"], timeout=120).content
    res = fal_client.subscribe("fal-ai/flux-2-pro", arguments={
        "prompt": prompt, "seed": seed, "output_format": "jpeg", "image_size": {"width": W, "height": H}})
    return requests.get(res["images"][0]["url"], timeout=120).content


TAGMAP = {}


def parse_script(md: str):
    sections = []
    for block in re.split(r"<!--\s*section:", md)[1:]:
        head, body = block.split("-->", 1)
        fields = {}
        for part in head.split("|")[1:]:
            k, _, v = part.partition(":")
            fields[k.strip()] = v.strip()
        name = head.split("|")[0]
        vis = fields.get("visuals", "")
        paras = [p.strip() for p in body.strip().split("\n\n") if p.strip()]
        sents = []
        for pi, p in enumerate(paras):
            p = p.replace("...", "…")
            parts = [s.strip() for s in re.split(r"(?<=[.?!…])\s+", p) if s.strip()]
            for si, s in enumerate(parts):
                # {pause:N} = hold N seconds of silence after the preceding sentence (guided breathing etc.)
                holds = [float(x) for x in re.findall(r"\{pause:([\d.]+)\}", s)]
                lead = re.match(r"^\s*\{pause:([\d.]+)\}", s)
                s = re.sub(r"\s*\{pause:[\d.]+\}\s*", " ", s).strip()
                raw = s  # may hold MiniMax in-sentence pause marks <#0.3#>: spoken only, never captioned
                s = re.sub(r"\s*<#[\d.]+#>\s*", " ", s).strip()
                if lead and sents:
                    sents[-1]["hold"] = sents[-1].get("hold", 0) + float(lead.group(1)); holds = holds[1:]
                if not s:
                    if sents and holds: sents[-1]["hold"] = sents[-1].get("hold", 0) + sum(holds)
                    if sents and si == len(parts) - 1: sents[-1]["para_end"] = True
                    continue
                sents.append({"text": s, "raw": raw, "para_end": si == len(parts) - 1, "hold": sum(holds)})
        sections.append({"name": name.strip(), "visuals": [v.strip() for v in vis.split(",") if v.strip()],
                         "title": fields.get("title", ""),
                         "ai": [x.strip() for x in fields.get("ai", "").split(";") if x.strip()],
                         "paint": [x.strip() for x in fields.get("paint", "").split(";") if x.strip()],
                         "stock": fields.get("stock", "yes").lower() != "no",
                         "clip": float(fields["clip"]) if fields.get("clip") else None,
                         "sentences": sents})
    return sections


def wrap(text: str, width: int = 22) -> str:
    words, lines, cur = text.split(" "), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > width and cur:
            lines.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    lines.append(cur)
    return "\\N".join(lines)


def ass_time(t: float) -> str:
    cs = int(round(t * 100))
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


@app.function(image=image, timeout=6000, secrets=[KEYS], volumes={"/cache": CACHE}, cpu=4, memory=8192)
def produce(spec: dict, script_md: str, music: bytes) -> dict:
    import os
    import time as _t
    _T0 = _t.time()
    import builtins
    _print = builtins.print
    def print(*a, **k):  # timestamp every log line so slow steps show up
        _print(f"[{_t.time() - _T0:5.0f}s]", *a, **k, flush=True)
    import subprocess

    import requests

    def run(cmd, timeout=900):
        # a broken input (e.g. a corrupt still with -loop 1) can make ffmpeg spin forever: cap each call
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=timeout)

    def bad_image(p):
        """True if a cached still is missing, tiny or can't be decoded (then it is regenerated)."""
        if not p.exists():
            return True
        if p.stat().st_size < 20000:
            return True
        r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-frames:v", "1", "-f", "null", "-"],
                           capture_output=True, text=True, timeout=60)
        return r.returncode != 0 or bool(r.stderr.strip())

    def dur(p):
        return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                                     "csv=p=0", str(p)], capture_output=True, text=True).stdout)

    cache = pathlib.Path("/cache/pyog")
    (cache / "tts").mkdir(parents=True, exist_ok=True)
    (cache / "stock").mkdir(parents=True, exist_ok=True)
    work = pathlib.Path("/tmp/pyog")
    work.mkdir(parents=True, exist_ok=True)
    voice, speed = spec.get("voice_id", "Korean_CalmGentleman"), float(spec.get("speed", 0.92))
    lang = spec.get("lang", "Korean")
    provider = spec.get("voice_provider", "minimax")
    clip_s = float(spec.get("clip_seconds", CLIP))
    wrap_w = 42 if lang == "English" else 22
    cap_size = 62 if lang == "English" else 70
    sections = parse_script(script_md)

    # ---- voice (cached). tts_unit "para": one clip per paragraph so the reading flows like one
    # person speaking (no intonation reset every sentence); captions are split back per sentence.
    unit = spec.get("tts_unit", "sentence")
    say_map = spec.get("say", {})  # spoken-only replacements; captions keep original text
    vmod = spec.get("voice_modify")
    tag = voice + str(speed) + (json.dumps(spec.get("voice_settings", {}), sort_keys=True) if provider == "eleven" else "") \
        + (json.dumps(vmod, sort_keys=True) if vmod else "")
    chunks = []
    for sec in sections:
        sec["chunks"], cur = [], []
        for s in sec["sentences"]:
            sp = s.get("raw", s["text"])
            if spec.get("spoken_clean"):  # quotes make the voice stop before/after the quoted word: speak without them
                sp = re.sub(r"[\"“”‘’]", "", sp).replace("…", ".").replace("  ", " ")
            for a_, b_ in sorted(say_map.items(), key=lambda kv: -len(kv[0])):  # longest first
                # never touch a number inside a bigger number ("2년" must not hit "2012년")
                pat = (r"(?<![0-9])" if a_[:1].isdigit() else "") + re.escape(a_)
                sp = re.sub(pat, lambda m_: b_, sp)
            s["say"] = sp
            cur.append(s)
            if unit == "sentence" or s["para_end"] or s.get("hold") or s is sec["sentences"][-1]:
                say = " ".join(x["say"] for x in cur)
                ch = {"sents": cur, "say": say, "file": cache / "tts" / f"{key(say + tag)}.mp3"}
                sec["chunks"].append(ch); chunks.append(ch); cur = []
    todo = [c for c in chunks if not c["file"].exists()]
    if provider == "eleven":
        vs = spec.get("voice_settings", {"stability": 0.35, "similarity_boost": 0.8, "style": 0.4,
                                         "use_speaker_boost": True, "speed": 0.94})
        audios = tts_eleven.starmap([(c["say"], voice, vs) for c in todo])
    else:
        audios = tts.starmap([(c["say"], voice, speed, lang, vmod) for c in todo], return_exceptions=True)
    failed = []
    for c, audio in zip(todo, audios):
        if isinstance(audio, Exception):
            failed.append((c["say"], str(audio)[:160]))
            continue
        c["file"].write_bytes(audio)
    CACHE.commit()
    if failed:
        for txt, err in failed:
            print(f"TTS_FAILED: {txt} :: {err}")
        if any(("balance" in e.lower() or "locked" in e.lower()) for _, e in failed):
            raise RuntimeError("FAL_BALANCE_EXHAUSTED: top up fal.ai and re-run (TTS)")
        raise RuntimeError(f"{len(failed)} chunk(s) failed TTS (saved the rest to cache); rephrase them: " +
                           " | ".join(t[:60] for t, _ in failed))
    print(f"STEP voice: {len(todo)} new clips ({unit}), {len(chunks) - len(todo)} cached")

    def silences(f, mind=0.15):
        r = subprocess.run(["ffmpeg", "-v", "info", "-i", str(f), "-af", f"silencedetect=noise=-40dB:d={mind}",
                            "-f", "null", "-"], capture_output=True, text=True, timeout=120).stderr
        st = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r)]
        en = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r)]
        return list(zip(st, en))

    # measure each clip's speaking pace (characters per second of speech between real pauses)
    for c in chunks:
        c["d"] = dur(c["file"])
        c["sil"] = silences(c["file"])
        real = silences(c["file"], 0.25)  # real pauses only; tiny dips between syllables are not pauses
        speech = max(0.5, c["d"] - sum(y - x for x, y in real))
        c["chars"] = len(re.sub(r"\s|<#[\d.]+#>", "", c["say"]))
        c["rate"] = c["chars"] / speech
    rates = sorted(c["rate"] for c in chunks if c["chars"] >= 12)
    med = rates[len(rates) // 2] if rates else 0
    for c in chunks:  # nudge clips that came out noticeably faster/slower than the rest back to the median
        a_ = 1.0
        if spec.get("even_pace", True) and med and c["chars"] >= 6:
            if c["rate"] > med * 1.06:
                a_ = max(0.86, med / c["rate"])
            elif spec.get("pace_speedup", False) and c["rate"] < med * 0.88:  # slow, calm lines are left alone
                a_ = min(1.06, med / c["rate"])
        c["tempo"] = round(a_ * float(spec.get("tempo", 0.93)), 3)  # longform reads a little slower overall
    voice_lines = [f"median {med:.2f} chars/s"] + [f"{c['rate']:.2f}\t{c['tempo']}\t{c['say'][:50]}" for c in chunks]
    print(f"STEP pace: median {med:.2f} chars/s, adjusted {sum(1 for c in chunks if c['tempo'] != 1.0)}/{len(chunks)}")
    vcheck = ""
    if spec.get("voice_check"):
        (cache / "asr2").mkdir(parents=True, exist_ok=True)
        need = [c for c in chunks if not (cache / "asr2" / (c["file"].stem + ".txt")).exists()]
        for c, txt in zip(need, transcribe.map([c["file"].read_bytes() for c in need])):
            if not txt.startswith("ASR_FAILED"):
                (cache / "asr2" / (c["file"].stem + ".txt")).write_text(txt)
            else:
                c["_asr"] = txt
        CACHE.commit()
        trs = []
        for c in chunks:
            raw = c.get("_asr") or (cache / "asr2" / (c["file"].stem + ".txt")).read_text()
            try:
                j = json.loads(raw); c["_words"] = j.get("words") or []; trs.append(j.get("text", ""))
            except Exception:
                trs.append(raw)
        names = [sec["name"] for sec in sections for _ in sec["chunks"]]
        vcheck = voice_check_report(chunks, names, trs, silences)
        print("STEP " + vcheck.split("\n")[0])
        if spec.get("voice_only"):
            vcheck += "\n\nDURATIONS (section chunk_seconds)\n" + "\n".join(
                f"{sec['name']} " + " ".join(f"{c['d']:.2f}" for c in sec["chunks"]) for sec in sections)
            return {"voicecheck": vcheck}

    def split_times(c, flags=None):
        """(start, end) of each sentence inside a clip, in the clip's own (un-stretched) time.
        If a list is passed as flags, it gets True for each boundary that sits on a real pause."""
        n, d = len(c["sents"]), c["d"]
        if n == 1:
            return [(0.0, d)]
        w = [len(re.sub(r"\s|<#[\d.]+#>", "", x["say"])) + 3 for x in c["sents"]]
        tot, cum, bounds = sum(w), 0, []
        mids = [((x + y) / 2, x, y) for x, y in c["sil"] if 0.2 < x and y < d - 0.2]
        last = 0.0
        # word times from the speech check tell where the next sentence really starts (no guessing by letters)
        wt = []
        for (ts_, wd) in (c.get("_words") or []):
            if ts_ and ts_[0] is not None:
                wt.append((float(ts_[0]), len(re.sub(r"\W", "", wd))))
        wcum = [0]
        for _, l_ in wt:
            wcum.append(wcum[-1] + l_)
        scum = 0
        for k in range(n - 1):
            cum += w[k]
            est = d * cum / tot
            win = 1.6
            scum += len(re.sub(r"\W|<#[\d.]+#>", "", c["sents"][k]["say"]))
            if wt and wcum[-1] > 0:
                target = scum * wcum[-1] / max(1, sum(len(re.sub(r"\W|<#[\d.]+#>", "", x["say"])) for x in c["sents"]))
                j = min(range(len(wt)), key=lambda i: abs(wcum[i] - target))
                if j < len(wt):
                    est, win = wt[j][0], 0.6  # start of the first word of the next sentence
            cands = [m for m in mids if m[0] > last + 0.3 and abs(m[0] - est) < win]
            if cands:
                m = min(cands, key=lambda m: abs(m[0] - est))
                bounds.append((m[1], m[2])); last = m[0]
                if flags is not None: flags.append(True)
            else:
                bounds.append((est, est)); last = est
                if flags is not None: flags.append(False)
        out, s0 = [], 0.0
        for k in range(n):
            e0 = bounds[k][0] if k < n - 1 else d
            out.append((s0, e0))
            if k < n - 1:
                s0 = bounds[k][1]
        return out

    # ---- timeline with calm pauses
    t, events, inputs = 1.0, [], []
    for si, sec in enumerate(sections):
        sec["start"] = t
        for c in sec["chunks"]:
            tp = c["tempo"]
            # sentence_pause: inside a paragraph clip, cut at the middle of each real pause between
            # sentences and add a little extra breath there, like a person finishing a sentence
            extra, flags = float(spec.get("sentence_pause", 0)), []
            spans = split_times(c, flags)
            ps, off = 0.0, t
            for k, (s, (x, y)) in enumerate(zip(c["sents"], spans)):
                events.append((off + (x - ps) / tp, off + (y - ps) / tp, s["text"]))
                if extra and k < len(spans) - 1 and flags[k]:
                    cut = (y + spans[k + 1][0]) / 2
                    inputs.append((c["file"], off, tp, ps, cut))
                    off += (cut - ps) / tp + extra
                    ps = cut
            inputs.append((c["file"], off, tp, ps, None))
            ls = c["sents"][-1]
            t = off + (c["d"] - ps) / tp + (float(spec.get("para_gap", 0.9)) if ls["para_end"] else float(spec.get("sentence_gap", 0.35))) + float(ls.get("hold", 0))
        # section_gap only before a titled section when the script is split into untitled sub-sections
        if not (spec.get("section_gap_titled_only") and si + 1 < len(sections) and not sections[si + 1].get("title")):
            t += float(spec.get("section_gap", 0.8))
        sec["end"] = t
    total = t + 2.0

    # ---- narration track
    nar = work / "narration.wav"
    # mix in chunks to keep the filter graph small
    chunk_files = []
    for c in range(0, len(inputs), 40):
        sub_args, sub_fc, sub_lab = [], [], []
        for j, (f, st, tp, a0, a1) in enumerate(inputs[c:c + 40]):
            sub_args += ["-i", str(f)]
            trim = "" if (not a0 and a1 is None) else (f"atrim=start={a0:.3f}" + (f":end={a1:.3f}" if a1 is not None else "") + ",asetpts=PTS-STARTPTS,")
            sub_fc.append(f"[{j}:a]{trim}aresample=48000,aformat=channel_layouts=stereo," +
                          (f"atempo={tp}," if tp != 1.0 else "") +
                          f"adelay={int(st * 1000)}|{int(st * 1000)}[a{j}]")
            sub_lab.append(f"[a{j}]")
        cf = work / f"nar_{c}.wav"
        run(["ffmpeg", "-y", *sub_args, "-filter_complex",
             ";".join(sub_fc) + ";" + "".join(sub_lab) + f"amix=inputs={len(sub_lab)}:normalize=0:duration=longest,"
             f"apad,atrim=0:{total:.2f}[m]", "-map", "[m]", str(cf)])
        chunk_files.append(cf)
    if len(chunk_files) == 1:
        chunk_files[0].rename(nar)
    else:
        run(["ffmpeg", "-y", *sum([["-i", str(c)] for c in chunk_files], []), "-filter_complex",
             "".join(f"[{i}:a]" for i in range(len(chunk_files))) +
             f"amix=inputs={len(chunk_files)}:normalize=0:duration=longest[m]", "-map", "[m]", str(nar)])

    # ---- stock clips per section (Pixabay): most relevant first, skip near-black clips
    pkey = os.environ.get("PIXABAY_API_KEY", "")
    used, clip_files, fallbacks, dark = set(), [], 0, 0
    picked_all = set()  # every clip actually shown (for the near-duplicate check)
    own_new, credits = [], {}
    reused_total = [0]
    anims_new = [0]
    min_luma = float(spec.get("min_luma", 55))

    def luma(f):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", "2", "-i", str(f), "-frames:v", "1", "-vf",
                              "scale=64:36,format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout
        return sum(raw) / max(len(raw), 1)

    def greenscreen(f):
        # reject chroma-key footage: a large share of strongly green pixels in two sample frames
        for t in ("1", "4"):
            raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", t, "-i", str(f), "-frames:v", "1", "-vf",
                                  "scale=64:36", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"],
                                 capture_output=True).stdout
            px = [raw[i:i + 3] for i in range(0, len(raw) - 2, 3)]
            green = sum(1 for r, g, b in px if g > 120 and g > r + 50 and g > b + 50)
            if px and green / len(px) > 0.20:
                return True
        return False

    board = []  # storyboard: which pictures play under which words (checked before the final render)
    # ---- character sheets: one reference image per recurring person; every scene that names
    # "@name" is drawn from that sheet so the person looks the same everywhere
    refs, ref_new = {}, [0]
    for cname, cprompt in spec.get("chars", {}).items():
        if cname in spec.get("_char_images", {}):  # an existing picture (e.g. from this episode's short) is the sheet
            f = cache / "stock" / f"refimg_{cname}_{spec['id']}.jpg"
            f.write_bytes(base64.b64decode(spec["_char_images"][cname]))
            refs[cname] = f
            continue
        full = f"{cprompt}, character reference sheet, full figure, plain soft background, {spec.get('ai_style', 'painterly, cinematic')}"
        f = cache / "stock" / f"ref_{key(full)}.jpg"
        if f.exists() and bad_image(f):
            f.unlink()
        if not f.exists():
            try:
                f.write_bytes(fallback_image.remote(full, 4242))
                ref_new[0] += 1
                CACHE.commit()
            except Exception as exc:
                if "balance" in str(exc).lower() or "locked" in str(exc).lower():
                    raise RuntimeError("FAL_BALANCE_EXHAUSTED: top up fal.ai and re-run")
                raise
        refs[cname] = f
    print(f"STEP chars: {len(refs)} sheets ({ref_new[0]} new)")
    def make_own(prompt, full, k):
        f = cache / "stock" / f"own_{key(full)}.jpg"
        if f.exists() and bad_image(f):
            print(f"OWN IMAGE CORRUPT, regenerating '{prompt[:60]}'")
            f.unlink()
        if not f.exists():
            img = None
            for attempt, seed in enumerate((500 + k, 900 + k)):
                try:
                    img = draw(full if attempt == 0 else f"{prompt}, cinematic painting, no text", seed)
                    break
                except Exception as exc:
                    print(f"OWN IMAGE FAILED (try {attempt + 1}) '{prompt[:80]}': {str(exc)[:1500]}")
                    if "balance" in str(exc).lower() or "locked" in str(exc).lower():
                        raise RuntimeError("FAL_BALANCE_EXHAUSTED: top up fal.ai and re-run")
            if img is None:
                return None
            f.write_bytes(img)
            if bad_image(f):
                print(f"OWN IMAGE UNREADABLE, skipped '{prompt[:60]}'")
                f.unlink()
                return None
            own_new.append(prompt)
            CACHE.commit()
        return f
    char_scenes = []


    def draw(prompt, seed):
        """Generate a scene; '@name' in the prompt = draw that character from its sheet."""
        m = re.search(r"@(\w+)", prompt)
        if m and m.group(1) in refs:
            clean = (prompt.replace("@" + m.group(1), "").strip(" ,") +
                     ", keep exactly the same faces, ages, hair and clothes as the people in the reference image")
            return fallback_image.remote(clean, seed, refs[m.group(1)].read_bytes())
        return fallback_image.remote(prompt, seed)
    for sec in sections:
        reuse = [("vshort", pathlib.Path("/cache") / c) for c in spec.get("short_clips", {}).get(sec["name"], [])
                 if (pathlib.Path("/cache") / c).exists()]
        for n_, (fname, b64) in enumerate(spec.get("_short_media", {}).get(sec["name"], [])):
            # images/clips already made for this episode's shorts: reuse them here instead of paying again
            sf = work / f"sm_{sec['name']}_{n_}_{fname}"
            sf.write_bytes(base64.b64decode(b64))
            if sf.suffix == ".mp4":
                reuse.append(("vshort", sf))
            elif not bad_image(sf):
                reuse.append(("vimage", sf))
        sec_clip = sec.get("clip") or (clip_s if sec.get("stock", True) else float(spec.get("paint_clip_seconds", 6)))
        need = max(1, math.ceil((sec["end"] - sec["start"]) / sec_clip) - len(sec["ai"]) - len(reuse))
        reused_total[0] += len(reuse)
        lists = []
        for kw in (sec["visuals"] or ["calm nature"]) if sec.get("stock", True) else []:
            hits = []
            try:
                # editors' choice clips first (hand-picked, better looking), then the rest
                seen_ids, all_hits = set(), []
                for ec in (["true", "false"] if spec.get("editors_first", True) else ["false"]):
                    r = requests.get("https://pixabay.com/api/videos/", timeout=30, params={
                        "key": pkey, "q": kw, "per_page": 30, "safesearch": "true", "video_type": "film",
                        "editors_choice": ec, "order": "popular"}).json()
                    for h in r.get("hits", []):
                        if h["id"] not in seen_ids:
                            seen_ids.add(h["id"]); all_hits.append(h)
                for h in all_hits:
                    v = h["videos"].get("large") or h["videos"].get("medium")
                    tags = (h.get("tags") or "").lower()
                    if any(w in tags for w in BLOCK_TAGS):  # never show smoking, drinking, weapons etc.
                        continue
                    if spec.get("strict_topic"):  # off-topic subjects unless the keyword asks for them
                        kl = kw.lower()
                        offt = ["cat", "kitten", "dog", "puppy", "elephant", "cow", "cattle", "horse", "pet", "animal",
                                "christmas", "santa", "xmas", "guitar", "turntable", "piano", "violin", "underwater",
                                "swimming", "pool", "shower", "bathroom", "coffee", "food", "kitchen", "lipstick",
                                "makeup", "keyboard", "laptop", "computer", "phone", "car", "traffic", "wedding",
                                "drum", "drummer", "concert", "band", "musician", "goose", "geese", "duck", "chicken",
                                "cross", "church", "jesus", "business", "meeting", "office",
                                "mask", "masks", "carnival", "halloween", "bikini", "swimsuit", "incubator", "newborn",
                                "laboratory", "pharmacy", "scientist", "network", "internet", "technology", "digital",
                                "caterpillar", "snake", "insect", "worm", "spider", "bug", "larva", "reptile",
                                "plug", "socket", "outlet", "electric", "electricity", "power", "origami", "airplane", "plane",
                                "carpentry", "carpenter", "woodwork", "woodworking", "lava", "ruler", "measure", "measuring", "tool", "tools",
                                "dinosaur", "dino", "jurassic", "prehistoric", "trex", "monster", "dragon", "cartoon", "animation",
                                "illustration", "clipart", "vector", "infographic", "skeleton", "toy", "toys", "robot", "lingerie", "underwear", "bra", "animated",
                                "moose", "elk", "antler", "bearing", "gasket", "lens", "3d", "render", "rendering", "skyscraper", "petronas", "malaysia", "kuala", "clock", "alarm",
                                "deer", "stag", "buck", "reindeer", "caribou", "wildlife", "mammal", "fauna", "bison", "bull",
                                "jewelry", "jewellery", "ring", "rings", "diamond", "diamonds", "gem", "gems", "gemstone", "gemstones", "tiara", "crown", "cartier", "luxury", "product", "advertising", "advertisement", "commercial", "hospital", "clinic", "medical", "icu", "ecg", "nurse", "covid", "mask", "carousel", "fair", "amusement", "rooster", "hen", "chicken", "poultry", "easter island", "moai", "toothbrush", "chick", "dancer", "disco", "club", "soccer", "football", "venice", "castle", "palace", "classroom", "school", "students", "maid", "cleaner", "fishing", "carp", "model", "easter", "surfer", "surfing", "surfboard", "ferris", "museum", "cave", "market", "hanfu", "teapot", "poetry", "laundry", "bicycles", "mosque", "islam", "islamic", "trash", "garbage", "wildfire", "vertical video", "sewing", "sailboat", "investment", "attorney", "swamp", "crying", "solar", "prayer", "pray", "romantic", "2023", "2024", "emoji", "camera", "creator", "aquarium", "kindergarten", "tulip", "photosession", "posing", "magazine", "meat", "steak", "grill", "grilling", "grilled", "bbq", "barbecue", "burger", "hamburger", "butcher", "sausage", "bacon", "pork", "beef", "fast food", "chef"]
                        if any(re.search(r"\b" + w + r"s?\b", tags) and w not in kl for w in offt):
                            continue
                        if re.search(r"\b(woman|man|people|person|girl|silhouette|dancer|crowd|family|monk)\b", kl):
                            if not re.search(r"\b(woman|women|man|men|people|person|girl|boy|silhouette|dancer|dancing|dance|human|crowd|family|monk|lady|female|male|adult)\b", tags):
                                continue
                    need_tags = int(spec.get("tag_match", 0))  # relevance: keyword words must appear in the clip's tags
                    if need_tags:
                        words = [w[:4] for w in re.findall(r"[a-z]+", kw.lower()) if len(w) >= 4]
                        hit = sum(1 for w in words if w in tags)
                        if hit < min(need_tags, len(words)):
                            continue
                    if v and v.get("url") and h["duration"] >= clip_s + 2 and v.get("width", 1920) >= 1280:
                        hits.append((h["id"], v["url"], kw))
                        credits[h["id"]] = h.get("pageURL", f"https://pixabay.com/videos/id-{h['id']}/")
                        TAGMAP[h["id"]] = tags
            except Exception as exc:
                print(f"PIXABAY FAILED '{kw}': {str(exc)[:200]}")
            lists.append(hits)
        picked, picked_ids = [], []
        depth = 0
        while len(picked) < need and any(depth < len(l) for l in lists):
            for l in lists:  # round-robin over keywords, best-ranked first
                if depth < len(l) and len(picked) < need:
                    cid, url, kw = l[depth]
                    if cid in used or cid in set(spec.get("ban_ids", [])):
                        continue
                    if spec.get("near_dupe", 0) and any(abs(cid - u) <= int(spec["near_dupe"]) for u in picked_all):
                        continue  # ids uploaded together are usually the same shoot: looks repetitive
                    f = cache / "stock" / f"px_{cid}.mp4"
                    fb = float(spec.get("fresh_before", 0))  # only clips never used in earlier videos
                    if fb and f.exists() and f.stat().st_mtime < fb:
                        used.add(cid)
                        continue
                    if not f.exists():
                        try:
                            f.write_bytes(requests.get(url, timeout=300).content)
                        except Exception:
                            continue
                    used.add(cid)
                    if luma(f) < min_luma or greenscreen(f):
                        dark += 1
                        continue
                    picked.append(f)
                    picked_ids.append(cid)
                    picked_all.add(cid)
                    print(f"PICK {sec['name']} {cid} [{kw}] {TAGMAP.get(cid, '')[:80]}")
            depth += 1
        if spec.get("preview") and spec.get("preview_chars"):
            for k, item in enumerate(sec["ai"]):
                prompt = item.partition(">>")[0].strip()
                if "@" in prompt:
                    full = f"{prompt}, {spec.get('ai_style', 'cinematic, dreamy, soft volumetric light, deep blue and warm gold, no text, no watermark')}"
                    cf_ = make_own(prompt, full, k)
                    if cf_ is not None:
                        char_scenes.append((sec["name"], cf_))
        if spec.get("preview"):  # preview pass: stock picks only, no paid images
            sec["pv"] = [("short", f) for _, f in reuse] + [(cid, f) for cid, f in zip(picked_ids, picked)]
            n_paint = max(0, need - len(picked))
            if spec.get("paint_unique"):  # same rule as the real pass: one image per written prompt
                n_paint = min(n_paint, len(sec.get("paint") or [])) if (sec.get("paint") or not (picked or sec["ai"] or reuse)) else 0
                if not sec.get("paint") and not (picked or sec["ai"] or reuse):
                    n_paint = 1
            sec["n_new"] = len(sec["ai"]) + n_paint
            plan = ([f"SHORT:{f.name}" for _, f in reuse] + [f"AI:{x[:70]}" for x in sec["ai"]]
                    + [f"STOCK:{cid} {TAGMAP.get(cid, '')[:50]}" for cid in picked_ids]
                    + [f"PAINT:{(sec.get('paint') or sec['visuals'] or ['?'])[k % max(1, len(sec.get('paint') or sec['visuals'] or ['?']))][:70]}"
                       for k in range(n_paint)])
            span = sec["end"] - sec["start"]
            mh = float(spec.get("max_hold", 0))
            shots = max(len(plan), math.ceil(span / mh)) if mh else len(plan)
            board.append(f"[{sec['start']:7.1f}-{sec['end']:7.1f}s] {sec['name']}  ({len(plan)} pictures -> {shots} shots, ~{span / max(1, shots):.1f}s each)\n"
                         + "".join(f"    - {x}\n" for x in plan)
                         + "    TEXT: " + " ".join(x["text"] for x in sec["sentences"]) + "\n")
            continue
        own = []
        for k, item in enumerate(sec["ai"]):  # the channel's own images (always paid, a few per video)
            prompt, _, motion = (x.strip() for x in item.partition(">>"))
            full = f"{prompt}, {spec.get('ai_style', 'cinematic, dreamy, soft volumetric light, deep blue and warm gold, no text, no watermark')}"
            f = make_own(prompt, full, k)
            if f is None:
                continue
            if motion:
                mv = cache / "stock" / f"anim_{key(full + motion)}.mp4"
                if not mv.exists():
                    try:
                        mv.write_bytes(animate.remote(f.read_bytes(), motion))
                        anims_new[0] += 1
                        CACHE.commit()
                    except Exception as exc:
                        print(f"ANIMATE FAILED '{prompt[:80]}': {str(exc)[:600]}")
                if mv.exists():
                    own.append(("video", mv))
                    continue
            own.append(("image", f))
        stock = [("video", f) for f in picked]
        mixed = []
        for j in range(max(len(own), len(stock), len(reuse))):  # alternate reused shots, own images, stock
            for group in ((own, reuse, stock) if sec["name"] in spec.get("own_first", []) else (reuse, own, stock)):
                if j < len(group):
                    mixed.append(group[j])
        sec["clips"] = mixed
        sec["n_base"] = len(mixed)
        sec["special"] = (list(own) + list(reuse)) if sec["name"] in spec.get("own_first", []) else (list(reuse) + list(own))  # the episode's own pictures, in script order
        clip_files += sec["clips"]
        sec["stock_ids"] = picked_ids
        for k in range(need - len(picked)):  # not enough stock: calm AI image instead
            pool_p = sec.get("paint") or sec["visuals"] or ["calm cosmos"]
            if spec.get("paint_unique") and k >= len(pool_p) and (sec["clips"] or k > 0):
                break  # one image per written prompt; the section's pictures are held longer instead
            if spec.get("paint_unique") and not sec.get("paint") and sec["clips"]:
                break  # no painted prompt written for this section: never paint its search words
            prompt = (f"{pool_p[k % len(pool_p)]}, "
                      + spec.get("ai_style", "cinematic, dreamy, soft volumetric light, peaceful spiritual "
                                             "atmosphere, no text, no watermark"))
            f = cache / "stock" / f"ai_{key(prompt + ('' if k < len(pool_p) else str(k)))}.jpg"
            if f.exists() and bad_image(f):
                f.unlink()
            if not f.exists():
                if fallbacks >= int(spec.get("max_ai_fallbacks", 99)):
                    if spec.get("topic_lock", True):
                        # never borrow another section's picture: hold this section's own matching
                        # pictures longer; only a section with nothing at all gets a new on-topic image
                        if sec["clips"]:
                            continue
                    else:
                        pool = sec["clips"] or clip_files  # budget reached: reuse a clip instead of paying
                        if pool:
                            sec["clips"].append(pool[k % len(pool)])
                            clip_files.append(pool[k % len(pool)])
                            continue
                try:
                    f.write_bytes(draw(prompt, 100 + k))
                except Exception as exc:
                    print(f"FALLBACK IMAGE FAILED '{prompt[:80]}': {str(exc)[:1500]}")
                    if "balance" in str(exc).lower() or "locked" in str(exc).lower():
                        raise RuntimeError("FAL_BALANCE_EXHAUSTED: top up fal.ai and re-run")
                    continue
                fallbacks += 1
            clip_files.append(("image", f))
            sec["clips"].append(("image", f))
    if spec.get("preview"):
        pvdir = work / "pv"
        pvdir.mkdir(exist_ok=True)
        lines, n = [], 0
        for sec in sections:
            for cid, f in sec.get("pv", []):
                n += 1
                fr = pvdir / f"pv_{n:04d}.jpg"
                subprocess.run(["ffmpeg", "-v", "error", "-y"] + ([] if str(f).endswith(".jpg") else ["-ss", "1.5"])
                               + ["-i", str(f), "-frames:v", "1",
                                "-vf", "scale=320:180:force_original_aspect_ratio=increase,crop=320:180", str(fr)],
                               timeout=120)
                if not fr.exists():
                    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=gray:s=320x180",
                                    "-frames:v", "1", str(fr)], timeout=60)
                lines.append(f"{n}\t{sec['name']}\t{cid}\t{f.name if cid == 'short' else TAGMAP.get(cid, '')[:100]}")
        cols = 10
        rows = max(1, (n + cols - 1) // cols)
        sheet = work / "preview.jpg"
        frames = [pvdir / f"pv_{k:04d}.jpg" for k in range(1, n + 1)]
        blank = pvdir / "blank.jpg"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=black:s=320x180",
                        "-frames:v", "1", str(blank)], timeout=60)
        frames += [blank] * (rows * cols - n)
        row_files = []
        for r in range(rows):  # explicit hstack per row, then vstack (tile filter dropped frames on Modal)
            rf = pvdir / f"row_{r:02d}.jpg"
            ins = []
            for fr_ in frames[r * cols:(r + 1) * cols]:
                ins += ["-i", str(fr_)]
            subprocess.run(["ffmpeg", "-v", "error", "-y"] + ins + ["-filter_complex", f"hstack=inputs={cols}",
                            "-frames:v", "1", str(rf)], timeout=120)
            row_files.append(rf)
        ins = []
        for rf in row_files:
            ins += ["-i", str(rf)]
        subprocess.run(["ffmpeg", "-v", "error", "-y"] + ins + (["-filter_complex", f"vstack=inputs={rows}"]
                       if rows > 1 else []) + ["-frames:v", "1", "-q:v", "4", str(sheet)], timeout=300)
        CACHE.commit()
        nmp3 = work / "narration.mp3"
        run(["ffmpeg", "-y", "-i", str(nar), "-af", "loudnorm=I=-16:TP=-1.5", "-b:a", "96k", str(nmp3)])
        board.append(f"NEW IMAGES planned: {sum(s.get('n_new', 0) for s in sections)} scenes + {ref_new[0]} new character sheets")
        return {"preview": sheet.read_bytes() if sheet.exists() else b"", "picks": "\n".join(lines), "board": "\n".join(board),
                "refs": {n: f.read_bytes() for n, f in refs.items()},
                "char_scenes": [(f"{n}_{i:02d}", f.read_bytes()) for i, (n, f) in enumerate(char_scenes)],
                "narration": nmp3.read_bytes(), "pace": "\n".join(voice_lines),
                "srt": "\n".join(f"{st:.2f}\t{en:.2f}\t{tx}" for st, en, tx in events)}
    for sec in sections:  # spread extra painted scenes between the moving shots
        base, extra = sec["clips"][:sec.get("n_base", 0)], sec["clips"][sec.get("n_base", 0):]
        if base and extra:
            merged = []
            for j in range(max(len(base), len(extra))):
                if j < len(base):
                    merged.append(base[j])
                if j < len(extra):
                    merged.append(extra[j])
            sec["clips"] = merged
        sp = sec.get("special", [])
        if spec.get("spread_special") and sp:
            # spread the own pictures evenly through the section, in script order, so each lands
            # roughly where its line is spoken (instead of all at the start)
            rest = [c for c in sec["clips"] if c not in sp]
            n = len(rest) + len(sp)
            pos = {min(n - 1, round(k * n / len(sp))): k for k in range(len(sp))}
            out, ri = [], 0
            for i in range(n):
                if i in pos:
                    out.append(sp[pos[i]])
                elif ri < len(rest):
                    out.append(rest[ri]); ri += 1
            out += rest[ri:]
            sec["clips"] = out
    print(f"STEP visuals: skipped {dark} dark/green-screen clips")
    CACHE.commit()
    print(f"STEP visuals: {len(clip_files)} clips ({fallbacks} AI fallbacks)")

    def kb(n, fr, z):
        # vary the still-image motion: push in, pull out, drift left, drift right (+ diagonal / slow drifts)
        if spec.get("kb_variety"):
            mode = (n * 7 + 3) % 7
            z2 = z * (0.7 + 0.6 * ((n * 37) % 10) / 10)  # different strength per shot
            if mode == 4:
                return f"z='1+{z2}*on/{fr}':x='(iw-iw/zoom)*on/{fr}':y='(ih-ih/zoom)*on/{fr}'"
            if mode == 5:
                return f"z='{1 + z2}-{z2}*on/{fr}':x='(iw-iw/zoom)*(1-on/{fr})':y='(ih-ih/zoom)*0.5'"
            if mode == 6:
                return f"z='{1 + z2}':x='iw/2-(iw/zoom/2)':y='(ih-ih/zoom)*(1-on/{fr})'"
            z = z2
        else:
            mode = n % 4
        mode = mode % 4
        if mode == 0:
            return f"z='1+{z}*on/{fr}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
        if mode == 1:
            return f"z='{1 + z}-{z}*on/{fr}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
        if mode == 2:
            return f"z='{1 + z}':x='(iw-iw/zoom)*(1-on/{fr})':y='ih/2-(ih/zoom/2)'"
        return f"z='{1 + z}':x='(iw-iw/zoom)*on/{fr}':y='ih/2-(ih/zoom/2)'"

    # ---- render clips section by section so pictures stay with their words
    segs, i = [], 0
    for si, sec in enumerate(sections):
        a = 0.0 if si == 0 else sections[si - 1]["end"]
        b = total if si == len(sections) - 1 else sec["end"]
        clips = [(c[0], c[1], 0) for c in (sec["clips"] or clip_files[:1])]
        mh = float(spec.get("max_hold", 0))
        if mh and (b - a) / len(clips) > mh:
            # never hold one picture too long: show the same on-topic pictures again, re-framed
            n0, n_need = len(clips), math.ceil((b - a) / mh)
            clips = [(clips[j % n0][0], clips[j % n0][1], j // n0) for j in range(n_need)]
        d_each = (b - a) / len(clips)
        for kind, f, var in clips:
            D = round(d_each, 3)
            out = work / f"c{i:03d}.mp4"
            i += 1
            fade = f"fade=t=in:st=0:d=0.6,fade=t=out:st={D - 0.6:.3f}:d=0.6"
            base = (f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,fps={FPS},"
                    f"eq=contrast=1.03:saturation=1.05,{fade},format=yuv420p")
            fr = int(round(D * FPS))
            if kind == "vshort" and spec.get("short_fit", "crop") == "crop":  # fill the wide frame
                run(["ffmpeg", "-y", "-i", str(f), "-an", "-vf",
                     f"setpts=1.1*PTS,tpad=stop_mode=clone:stop_duration=10,fps={FPS},"
                     f"scale={W}:-2,crop={W}:{H}:0:(ih-{H})*{float(spec.get('short_crop_y', 0.45))},"
                     f"setsar=1,eq=contrast=1.04:saturation=1.06,{fade},format=yuv420p",
                     "-frames:v", str(fr), "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", str(out)])
            elif kind == "vshort":  # vertical clip from a short: sharp in the middle, blurred copy behind
                run(["ffmpeg", "-y", "-i", str(f), "-an", "-filter_complex",
                     f"[0:v]setpts=1.1*PTS,tpad=stop_mode=clone:stop_duration=10,fps={FPS},split[a][b];"
                     f"[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=40:4,"
                     f"eq=brightness=-0.12:saturation=0.9[bg];[b]scale=-2:{H}[fg];"
                     f"[bg][fg]overlay=(W-w)/2:0,setsar=1,eq=contrast=1.03:saturation=1.05,{fade},format=yuv420p[v]",
                     "-map", "[v]", "-frames:v", str(fr), "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                     str(out)])
            elif kind == "vimage" and f.name.startswith("sm_") and \
                    spec.get("short_focus", {}).get(":".join(f.name.split("_")[1:3]), {}).get("fit"):
                # vertical image shown larger than full height with a blurred copy behind, so face and
                # hands (what the narration talks about) are both in frame
                fo = spec["short_focus"][":".join(f.name.split("_")[1:3])]
                fh = int(H / float(fo["fit"])) // 2 * 2
                y0, y1 = fo.get("y", [0.5, 0.5])
                run(["ffmpeg", "-y", "-loop", "1", "-i", str(f), "-filter_complex",
                     f"[0:v]fps={FPS},split[a][b];"
                     f"[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=40:4,"
                     f"eq=brightness=-0.14:saturation=0.85[bg];"
                     f"[b]scale=-2:{fh},crop=iw:{H}:0:'(ih-{H})*({y0:.3f}+({y1 - y0:.3f})*t/{D})'[fg];"
                     f"[bg][fg]overlay=(W-w)/2:0,setsar=1,eq=contrast=1.03:saturation=1.05,{fade},format=yuv420p[v]",
                     "-map", "[v]", "-frames:v", str(fr), "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                     str(out)])
            elif kind == "vimage":  # vertical image from a short: full width, slow pan up or down
                c0, r0 = float(spec.get("short_crop_y", 0.45)), float(spec.get("short_pan", 0.5))
                y0, y1 = (c0 - r0 / 2, c0 + r0 / 2) if i % 2 else (c0 + r0 / 2, c0 - r0 / 2)
                fo = spec.get("short_focus", {}).get(":".join(f.name.split("_")[1:3])) if f.name.startswith("sm_") else None
                if fo and fo.get("y"):
                    y0, y1 = fo["y"]
                run(["ffmpeg", "-y", "-loop", "1", "-i", str(f), "-vf",
                     f"scale={W}:-2,setsar=1,fps={FPS},crop={W}:{H}:0:'(ih-{H})*({y0:.3f}+({y1 - y0:.3f})*t/{D})',"
                     f"eq=contrast=1.03:saturation=1.05,{fade},format=yuv420p",
                     "-frames:v", str(fr), "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", str(out)])
            elif kind == "video":
                ss = 1.0
                if var:  # a later part of the clip, slightly closer
                    try:
                        ss = (1.0 + 6.0 * var) % max(1.0, dur(f) - D / 1.15 - 0.5)
                    except Exception:
                        ss = 1.0
                vz = f"scale=iw*1.18:-2,crop=iw/1.18:ih/1.18," if var else ""
                run(["ffmpeg", "-y", "-ss", f"{ss:.2f}", "-i", str(f), "-an", "-vf",
                     f"setpts=1.15*PTS,tpad=stop_mode=clone:stop_duration=10,{vz}{base}", "-frames:v", str(fr),
                     "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", str(out)])
            else:
                # a re-framed copy looks at a different part of the picture (left, right, centre)
                rc = ["", "crop=iw*0.74:ih*0.74:0:ih*0.13,", "crop=iw*0.74:ih*0.74:iw*0.26:ih*0.13,",
                      "crop=iw*0.7:ih*0.7:iw*0.15:ih*0.15,"][var % 4]
                run(["ffmpeg", "-y", "-loop", "1", "-i", str(f), "-vf",
                     f"{rc}scale=3840:2160,zoompan={kb(i, fr, float(spec.get('ken_burns', 0.08)))}:d={fr}:s={W}x{H}:fps={FPS},"
                     f"{fade},format=yuv420p",
                     "-frames:v", str(fr), "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", str(out)])
            segs.append(out)
    (work / "list.txt").write_text("".join(f"file '{s}'\n" for s in segs))
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(work / "list.txt"), "-c", "copy",
         str(work / "joined.mp4")])

    # ---- captions
    ass = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "WrapStyle: 2", "",
           "[V4+ Styles]",
           "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, "
           "Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
           "Alignment, MarginL, MarginR, MarginV, Encoding",
           "Style: Cap,Noto Sans CJK KR," + str(cap_size) + ",&H00FFFFFF,&H00FFFFFF,&H00000000,&H90000000,1,0,0,0,100,100,0,0,1,"
           "3.5,2,2,140,140,80,1",
           "Style: Chap,Noto Sans CJK KR,92,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,1,0,0,0,100,100,2,0,1,"
           "3,3,5,160,160,0,1",
           "Style: Kick,Noto Sans CJK KR,30,&H003CC8FF,&H003CC8FF,&H00000000,&H64000000,1,0,0,0,100,100,8,0,1,"
           "1.5,1,5,160,160,150,1",
           "Style: KeyL,Noto Sans CJK KR,70,&H00FFFFFF,&H00FFFFFF,&H00141414,&H96000000,1,0,0,0,100,100,1,0,1,"
           "4,4,5,160,160,0,1",
           "Style: Mark,Noto Sans CJK KR,26,&HB4FFFFFF,&HB4FFFFFF,&HB4000000,&HFF000000,0,0,0,0,100,100,3,0,1,"
           "1,0,9,50,50,40,1", "", "[Events]",
           "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    lead = float(spec.get("cap_lead", 0.1))  # caption shows a hair before the voice, so it never feels late
    for i_, (st, en, tx) in enumerate(events):
        a_ = max(0.0, st - lead)
        b_ = en + 0.15
        if i_ + 1 < len(events):
            b_ = min(b_, max(a_ + 0.3, events[i_ + 1][0] - lead - 0.02))  # never two captions on screen at once
        ass.append(f"Dialogue: 0,{ass_time(a_)},{ass_time(b_)},Cap,,0,0,0,,{{\\fad(40,120)}}{wrap(tx, wrap_w)}")
    for kl in spec.get("key_lines", []):  # a key sentence shown big in the middle while it is spoken
        hit = [(st, en) for st, en, tx in events if kl["at"] in tx]
        if hit:
            st, en = hit[0]
            ass.append(f"Dialogue: 1,{ass_time(st)},{ass_time(en + float(kl.get('hold', 1.2)))},KeyL,,0,0,0,,"
                       f"{{\\pos({W // 2},{int(H * 0.42)})\\fad(400,500)}}{kl['text']}")
        else:
            print(f"KEY LINE NOT FOUND: {kl['at']}")
    for si, sec in enumerate(sections):
        if sec["title"]:
            a0 = 0.0 if si == 0 else sections[si - 1]["end"]
            t_end = a0 + 3.6 if not spec.get("title_in_section") else max(a0 + 1.4, min(a0 + 3.6, sec["end"] - 0.3))
            ass.append(f"Dialogue: 1,{ass_time(a0 + 0.2)},{ass_time(t_end)},Chap,,0,0,0,,"
                       f"{{\\pos({W // 2},{H // 2})\\fad(500,600)}}{sec['title']}")
            kick = spec.get("kicker_text", "PLAY YOUR OWN GAME" if spec.get("brand_mark", True) else "")
            if kick:
                ass.append(f"Dialogue: 1,{ass_time(a0 + 0.2)},{ass_time(t_end)},Kick,,0,0,0,,"
                           f"{{\\pos({W // 2},{H // 2 - 105})\\fad(500,600)}}{kick}")
    if spec.get("label"):
        ass.append(f"Dialogue: 2,{ass_time(0)},{ass_time(float(spec.get('label_seconds', 4)))},Mark,,0,0,0,,"
                   f"{{\\an7\\pos(50,40)\\fad(200,400)}}{spec['label']}")
    if spec.get("brand_mark", True):
        ass.append(f"Dialogue: 2,{ass_time(0)},{ass_time(total)},Mark,,0,0,0,,{spec.get('mark_text', 'Play Your Own Game')}")
    (work / "cap.ass").write_text("\n".join(ass))
    srt = []
    for i, (st, en, tx) in enumerate(events, 1):
        def ts(x):
            ms = int(x * 1000)
            return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"
        srt.append(f"{i}\n{ts(max(0.0, st - lead))} --> {ts(en)}\n{tx}\n")

    # ---- final mix
    (work / "music.mp3").write_bytes(music)
    final = work / "final.mp4"
    caps = f"subtitles={work / 'cap.ass'}:fontsdir=/usr/share/fonts/opentype/noto," if spec.get("captions", True) else ""
    run(["ffmpeg", "-y", "-i", str(work / "joined.mp4"), "-i", str(nar), "-i", str(work / "music.mp3"),
         "-filter_complex",
         f"[0:v]{spec.get('finish', '')}{caps}vignette=PI/6[v];"
         f"[1:a]asplit=2[vo][key];"
         f"[2:a]aloop=loop=-1:size=2e9,atrim=0:{total:.2f},volume=0.20,afade=t=in:d=3,"
         f"afade=t=out:st={total - 4:.2f}:d=4[mu];"
         f"[mu][key]sidechaincompress=threshold=0.02:ratio=4:attack=30:release=600[duck];"
         f"[vo][duck]amix=inputs=2:normalize=0,loudnorm=I=-16:TP=-1.5[a]",
         "-map", "[v]", "-map", "[a]", "-t", f"{total:.2f}", "-c:v", "libx264", "-preset", spec.get("final_preset", "medium"),
         "-crf", "23", "-maxrate", "4M", "-bufsize", "8M", "-c:a", "aac", "-b:a", "160k",
         "-movflags", "+faststart", str(final)], timeout=2700)
    credit_lines = [f"{sec['name']}: " + ", ".join(credits.get(c, str(c)) for c in sec.get("stock_ids", []))
                    for sec in sections]
    return {"video": final.read_bytes(), "srt": "\n".join(srt), "credits": "\n".join(credit_lines), "voicecheck": vcheck,
            "report": {"duration": round(total, 1), "sentences": len(events), "clips": len(clip_files),
                       "ai_fallbacks": fallbacks, "own_images_new": len(own_new), "short_clips_reused": reused_total[0], "anims_new": anims_new[0],
                       "chars": sum(len(e[2]) for e in events)}}


@app.local_entrypoint()
def main(spec: str):
    s = json.loads(pathlib.Path(spec).read_text())
    md = pathlib.Path(s["script"]).read_text()
    s["_short_media"] = {sec: [(pathlib.Path(p).parent.name + "_" + pathlib.Path(p).name,
                                base64.b64encode(pathlib.Path(p).read_bytes()).decode())
                               for p in paths if pathlib.Path(p).exists()]
                         for sec, paths in s.get("short_media", {}).items()}
    s["_char_images"] = {n: base64.b64encode(pathlib.Path(v["image"]).read_bytes()).decode()
                         for n, v in s.get("chars", {}).items() if isinstance(v, dict) and v.get("image")}
    music = pathlib.Path(s["music"]).read_bytes()
    r = produce.remote(s, md, music)
    out = pathlib.Path("outputs/longform") / s["id"]
    out.mkdir(parents=True, exist_ok=True)
    if "video" not in r and "voicecheck" in r:
        (out / "voice_check.txt").write_text(r["voicecheck"])
        print(f"SHORT OK id={s['id']} voicecheck " + r["voicecheck"].split(chr(10))[0])
        return
    if r.get("voicecheck"):
        (out / "voice_check.txt").write_text(r["voicecheck"])
    if "preview" in r:
        (out / "preview.jpg").write_bytes(r["preview"])
        (out / "picks.txt").write_text(r["picks"])
        for k_, fn in (("narration", "narration.mp3"), ):
            if r.get(k_): (out / fn).write_bytes(r[k_])
        for n_, b_ in (r.get("refs") or {}).items():
            (out / f"char_{n_}.jpg").write_bytes(b_)
        for n_, b_ in (r.get("char_scenes") or []):
            (out / f"scene_{n_}.jpg").write_bytes(b_)
        for k_, fn in (("pace", "pace.txt"), ("srt", "timing.txt"), ("board", "storyboard.txt")):
            if r.get(k_): (out / fn).write_text(r[k_])
        print(f"SHORT OK id={s['id']} preview picks={r['picks'].count(chr(10)) + 1}")
        return
    (out / f"{s['id']}.mp4").write_bytes(r["video"])
    (out / f"{s['id']}.srt").write_text(r["srt"])
    (out / "report.json").write_text(json.dumps(r["report"], indent=1))
    (out / "pixabay_credits.txt").write_text(r.get("credits", ""))
    print(f"SHORT OK id={s['id']} {r['report']} size={len(r['video']) // 1024}KB")
