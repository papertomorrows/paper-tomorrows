"""Compose a vertical spiritual Short from assets made by the pipeline's assets mode.

Usage: python3 tools/build_spiritual_short.py specs/pyog_sh01_xxx.json OUT.mp4 [music.mp3]
Assets expected in outputs/shorts/<id>/: l00.mp3.. (voice per line), img_00..03.jpg, anim_00.mp4 (optional).
"""
import json, pathlib, re, subprocess, sys, textwrap

W, H, FPS = 1080, 1920, 30
FONT_DIR = "/usr/share/fonts/opentype/noto"


def run(cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def dur(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                                capture_output=True, text=True).stdout)


def at(x):
    return f"{int(x // 3600)}:{int(x % 3600 // 60):02d}:{x % 60:05.2f}"


def wrap_ko(t, w=13):
    words, lines, cur = t.split(" "), [], ""
    for wd in words:
        if len(cur) + len(wd) + 1 > w and cur:
            lines.append(cur)
            cur = wd
        else:
            cur = (cur + " " + wd).strip()
    lines.append(cur)
    return "\\N".join(lines)


def main(spec_path, out, music=None):
    spec = json.loads(pathlib.Path(spec_path).read_text())
    src = pathlib.Path("outputs/shorts") / spec["id"]
    vis = pathlib.Path("outputs/shorts") / spec.get("reuse_images_from", spec["id"])  # paintings may come from another short
    en = spec.get("lang") == "English"
    wrap = (lambda t, w=13: "\\N".join(textwrap.wrap(t, 24 if w == 13 else 20))) if en else wrap_ko
    work = pathlib.Path("/tmp/spshort") / spec["id"]
    work.mkdir(parents=True, exist_ok=True)
    voices = spec["assets"]["voices"]
    # --- narration: lines back to back with a short breath between them
    gap, t, events, parts = spec.get("gap", 0.25), 0.3, [], []

    def speech_rate(f, txt):
        r = subprocess.run(["ffmpeg", "-v", "info", "-i", str(f), "-af", "silencedetect=noise=-40dB:d=0.25",
                            "-f", "null", "-"], capture_output=True, text=True).stderr
        st = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r)]
        en = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r)]
        d = dur(f)
        # speaking pace between real pauses (>= 0.25 s); tiny dips between syllables are not pauses
        sil = sum(y - x for x, y in zip(st, en))
        n = len(re.sub(r"\s|<#[\d.]+#>", "", txt))
        return n / max(0.5, d - sil), n

    cap = spec.get("cap_pause")  # shorten long mid-line pauses (TTS sometimes stops ~0.9 s after a word)
    if cap:
        capped = {}
        for v in voices:
            f0 = src / f"voice_{v['name']}.mp3"
            r = subprocess.run(["ffmpeg", "-i", str(f0), "-af", "silencedetect=noise=-38dB:d=%.2f" % (cap + 0.08), "-f", "null", "-"],
                               capture_output=True, text=True).stderr
            st = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r)]
            en = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r)]
            d0, keep, cur = dur(f0), [], 0.0
            for a0, a1 in zip(st, en):
                if a0 < 0.05 or a1 > d0 - 0.05:
                    continue
                keep.append((cur, a0 + cap / 2)); cur = a1 - cap / 2
            keep.append((cur, d0))
            fo = work / f"voice_{v['name']}.wav"
            fc_ = "".join(f"[0:a]atrim={x:.3f}:{y:.3f},asetpts=N/SR/TB[s{k}];" for k, (x, y) in enumerate(keep))
            run(["ffmpeg", "-y", "-i", str(f0), "-filter_complex", fc_ + "".join(f"[s{k}]" for k in range(len(keep))) +
                 f"concat=n={len(keep)}:v=0:a=1[o]", "-map", "[o]", str(fo)])
            capped[v["name"]] = fo
    vf = lambda v: capped[v["name"]] if cap else src / f"voice_{v['name']}.mp3"
    # even pace: lines that came out noticeably faster or slower than the rest are nudged to the median
    rates = [speech_rate(vf(v), v["text"]) for v in voices]
    rs = sorted(r for r, n in rates if n >= 8)
    med = rs[len(rs) // 2] if rs else 0
    for v, f_ in zip(voices, [vf(v) for v in voices]):
        r, n = rates[voices.index(v)]
        tp = 1.0
        if spec.get("even_pace", True) and med and n >= 5:
            if r > med * 1.06:
                tp = max(spec.get("min_tempo", 0.86), med / r)
            elif spec.get("pace_speedup", False) and r < med * 0.88:
                tp = min(1.06, med / r)
        d = dur(f_) / tp
        text = v.get("caption") or re.sub(r"<#[\d.]+#>", "", v["text"]).replace("  ", " ").strip()
        # caption starts when the voice really starts (skip the clip's quiet lead-in), a hair early
        r_ = subprocess.run(["ffmpeg", "-i", str(f_), "-af", "silencedetect=noise=-40dB:d=0.05", "-f", "null", "-"],
                            capture_output=True, text=True).stderr
        m_ = re.search(r"silence_start: (-?[\d.]+)[\s\S]*?silence_end: ([\d.]+)", r_)
        on = float(m_.group(2)) if m_ and float(m_.group(1)) < 0.02 and float(m_.group(2)) < 1.0 else 0.0
        events.append((max(0.0, t + on / tp - spec.get("cap_lead", 0.1)), t + d, text))
        parts.append((f_, t, round(tp, 3)))
        t += d + gap
    print("pace median %.2f chars/s, tempos %s" % (med, [p_[2] for p_ in parts]))
    total = t + 0.6
    args, fc = [], []
    for i, (f, st, tp) in enumerate(parts):
        args += ["-i", str(f)]
        fc.append(f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo," + (f"atempo={tp}," if tp != 1.0 else "") +
                  f"adelay={int(st*1000)}|{int(st*1000)}[a{i}]")
    run(["ffmpeg", "-y", *args, "-filter_complex",
         ";".join(fc) + ";" + "".join(f"[a{i}]" for i in range(len(parts))) +
         f"amix=inputs={len(parts)}:normalize=0,apad,atrim=0:{total:.2f}[m]", "-map", "[m]", str(work / "nar.wav")])
    # --- visuals: motion clip first, then paintings with alternating slow push / pull
    imgs = sorted(vis.glob("img_*.jpg"))
    anim = vis / "anim_00.mp4"
    clips = []
    if anim.exists():
        clips.append(("video", anim))
        imgs = imgs[1:]
    vis_list = ([("video", anim)] if anim.exists() else []) + [("image", p) for p in imgs]
    if spec.get("visuals"):  # explicit order; .mp4 entries are hand-drawn graphics played at normal speed
        vis_list = [("gfx" if f.endswith(".mp4") else "image", vis / f) for f in spec["visuals"]]
    lv = spec.get("line_vis")  # optional: which visual each spoken line shows, so pictures match the words
    if lv and len(lv) == len(events):
        bounds = [0.0] + [events[i][0] - gap / 2 for i in range(1, len(events))] + [total]
        groups = []
        for i, v in enumerate(lv):
            if isinstance(v, list):  # one line, several pictures in turn
                a0, a1 = bounds[i], bounds[i + 1]
                for j, vv in enumerate(v):
                    groups.append([vv, a0 + (a1 - a0) * j / len(v), a0 + (a1 - a0) * (j + 1) / len(v)])
                continue
            if groups and groups[-1][0] == v:
                groups[-1][2] = bounds[i + 1]
            else:
                groups.append([v, bounds[i], bounds[i + 1]])
        clips, durs = [], []
        for v, a0, a1 in groups:
            kind, f = vis_list[v]
            d = a1 - a0
            if kind == "image" and d > 6:
                clips += [("image", f), ("image2", f)]; durs += [d / 2, d / 2]
            else:
                clips.append((kind, f)); durs.append(d)
    else:
        for p in imgs:  # two different moves per painting so the picture changes every ~4 s
            clips += [("image", p), ("image2", p)]
        durs = [total / len(clips)] * len(clips)
    segs = []
    for k, (kind, f) in enumerate(clips):
        each = durs[k]
        fr = int(round(each * FPS))
        o = work / f"c{k}.mp4"
        fade = f"fade=t=in:st=0:d=0.15,fade=t=out:st={each-0.15:.2f}:d=0.15"
        if kind == "gfx":
            run(["ffmpeg", "-y", "-i", str(f), "-an", "-vf",
                 f"tpad=stop_mode=clone:stop_duration=30,fps={FPS},scale={W}:{H},setsar=1,{fade},format=yuv420p",
                 "-frames:v", str(fr), "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", str(o)])
        elif kind == "video":
            run(["ffmpeg", "-y", "-i", str(f), "-an", "-vf",
                 f"setpts={max(1.0, each / 5.8):.3f}*PTS,tpad=stop_mode=clone:stop_duration=20,fps={FPS},"
                 f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,{fade},format=yuv420p",
                 "-frames:v", str(fr), "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", str(o)])
        else:
            if kind == "image":  # quick push in to the centre
                zp = f"z='1+0.18*on/{fr}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
            else:  # tight framing drifting from top to bottom
                zp = f"z='1.35':x='iw/2-(iw/zoom/2)':y='(ih-ih/zoom)*on/{fr}'"
            run(["ffmpeg", "-y", "-loop", "1", "-i", str(f), "-vf",
                 f"scale={W*2}:{H*2},zoompan={zp}:d={fr}:s={W}x{H}:fps={FPS},"
                 f"{fade},format=yuv420p", "-frames:v", str(fr), "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                 str(o)])
        segs.append(o)
    (work / "list.txt").write_text("".join(f"file '{s}'\n" for s in segs))
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(work / "list.txt"), "-c", "copy", str(work / "v.mp4")])
    # --- text: hook at the top all the way through, big captions in the lower middle
    hook = spec.get("hook", "")
    ass = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "WrapStyle: 2", "", "[V4+ Styles]",
           "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
           "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, "
           "MarginR, MarginV, Encoding",
           "Style: Hook,Noto Sans CJK KR,92,&H0040D0FF,&H0040D0FF,&H00000000,&HA0000000,1,0,0,0,100,100,0,0,1,6,4,8,60,60,230,1",
           "Style: Hook2,Noto Sans CJK KR Black,124,&H00FFFFFF,&H00FFFFFF,&H00000000,&HC0000000,1,0,0,0,100,100,-2,0,1,9,6,8,40,40,170,1",
           "Style: Cap,Noto Sans CJK KR,74,&H00FFFFFF,&H00FFFFFF,&H00000000,&HA0000000,1,0,0,0,100,100,0,0,1,5,3,8,70,70,1180,1",
           "Style: Brand,Noto Sans CJK KR,40,&H90FFFFFF,&H90FFFFFF,&H90000000,&H00000000,1,0,0,0,100,100,2,0,1,2,0,2,60,60,110,1",
           "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    if "|" in hook:  # punchy 2-3 line hook: heavy font, white lines + yellow punch line
        hl = hook.split("|")
        hi = int(spec.get("hook_hi", len(hl) - 1))
        body = "\\N".join(("{\\c&H0000D6FF&}" if i == hi else "{\\c&H00FFFFFF&}") + t for i, t in enumerate(hl))
        fs = int(spec.get("hook_size", 150))
        ass.append(f"Dialogue: 2,{at(0)},{at(total)},Hook2,,0,0,0,,{{\\fad(0,200)\\fs{fs}}}{body}")
    else:
        ass.append(f"Dialogue: 2,{at(0)},{at(total)},Hook,,0,0,0,,{{\\fad(0,300)}}{wrap(hook, 12)}")
    ass.append(f"Dialogue: 1,{at(0)},{at(total)},Brand,,0,0,0,,{spec.get('brand', '당신만의 게임')}")
    for i_, (st, en, tx) in enumerate(events):
        b_ = en + 0.1
        if i_ + 1 < len(events):
            b_ = min(b_, events[i_ + 1][0] - 0.02)  # one caption at a time
        ass.append(f"Dialogue: 0,{at(st)},{at(b_)},Cap,,0,0,0,,{{\\fad(40,80)}}{wrap(tx)}")
    (work / "t.ass").write_text("\n".join(ass))
    music = music or "outputs/shorts/pyog_test1/music.mp3"
    run(["ffmpeg", "-y", "-i", str(work / "v.mp4"), "-i", str(work / "nar.wav"), "-stream_loop", "-1", "-i", music,
         "-filter_complex",
         f"[0:v]subtitles={work / 't.ass'}:fontsdir={FONT_DIR},vignette=PI/5[v];"
         f"[2:a]atrim=0:{total:.2f},volume=0.22,afade=t=out:st={total-1:.2f}:d=1[mu];"
         f"[1:a][mu]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5[a]",
         "-map", "[v]", "-map", "[a]", "-t", f"{total:.2f}", "-c:v", "libx264", "-preset", "medium", "-crf", "21",
         "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", out])
    print(f"ok {out} {total:.1f}s")


if __name__ == "__main__":
    main(*sys.argv[1:])
