# Paper Tomorrows - project status (handoff)

Last updated: 2026-10-27

## Channel
- English YouTube Shorts channel "Paper Tomorrows" (@papertomorrows), brand channel.
- Series: Never Built / Yesterday's Tomorrow / Abandoned Futures.
- Owner uploads manually (scheduled, 1 short per day, ~06:00 KST). Altered-content disclosure = YES.

## Production system
- Code: this repo. Pipeline: `modal_app/pipeline.py` (runs on Modal), triggered by GitHub Actions
  `.github/workflows/produce-short.yml` when a `specs/*.json` file changes AND its `status` starts with
  `ready`. Nothing is produced without a `ready` status (owner must confirm before spending).
- Keys (GitHub secrets): MODAL_TOKEN_ID, MODAL_TOKEN_SECRET, FAL_KEY, ELEVENLABS_API_KEY.
- Tools: FLUX.2 [pro] images, Kling v3 Pro image-to-video (5 s hook/climax, 3 s others),
  ElevenLabs voice "Brian" (rhythm delivery), Stable Audio 2.5 music/ambience/SFX (shared cache).
- Generated assets are cached in Modal volume `paper-tomorrows-cache`, keyed by prompt.
- Fact checks are recorded in `specs/FACTCHECK_*.md`. Every narration line must be sourced.

## Approved format ("retention" template) - owner loved it
1. Hook-first opening line (most shocking fact), not a date.
2. Open loop early ("Wait until you see...", "It ended... with dynamite").
3. Big number callouts on screen (`callout` field).
4. Every shot moving (no stills), big camera moves + living elements; per-line `ambience` sound;
   vivid grade; quiet softened transition whoosh; NO punch-in zoom on cuts (owner disliked);
   short shake only on the "never built" impact.
5. Loop ending that leads back into the first line.
6. HOOK RULES (lesson from data, 2026-10-27): 001 "One mile." + looking up a cloud-piercing tower = 65%
   viewed-vs-swiped; 006 long first sentence ("A sphere as big as the one in Las Vegas... drawn in 1784.")
   + plain stone ball = 37%. So: first line 2-4 words, the payoff word first; first shot must show scale /
   shock instantly (tiny people, something filling the frame, looking up/down); no knowledge needed to get it.
- Visual style C (cinematic matte painting). Label "AI CONCEPT VISUALIZATION" first 3 s.
- Cost ~US$7.5 per new short (mostly motion clips).

## Done
- 001 mile-high skyscraper: uploaded 2026-10-26 (old format). Early stats: 100+ views, 10+ likes,
  65.2% viewed (vs swiped).
- 002-006 (Never Built) in the new format: delivered to owner's Downloads/PaperTomorrows with
  `PaperTomorrows_upload_guide.txt` (titles, descriptions, tags, first comments).
  Planned upload order: 006, 002, 004, 003, 005 (one per day).

## HOUSE STYLE (owner approved 007 v7 on 2026-10-27: "make every video like this")
Reference: `specs/007_hindenburg_host.json` (v7) + `outputs/shorts/007_hindenburg_host/`.
1. First frame = the most shocking moment (flash-forward to the climax) + impact sound; first line 3-5
   words with the key word first ("This ship burns tonight.").
2. A real STORY, not a list of facts: recurring host character (same face: curly hair, round glasses,
   green rain jacket; keep as-is, not "super handsome") who has a goal, tries, fails, escalates, acts.
   History facts stay true and sourced; the host's actions are labelled as dramatization in the description.
3. Escalation all the way: countdown callouts that speed up (3:00:00 ... 0:00:05), rising heartbeat bed
   (`heartbeat_lines`), riser before the climax.
4. Pace: a new picture every ~1-1.5 s in the second half; no shot over ~2.5 s unless it is the climax.
5. End right after the climax (no epilogue, no "where next?" in the video; ask it in the pinned comment).
   The cut back to the first frame makes the loop.
6. Shots: any shot where a person DOES something -> Kling v3 Pro (3 s). Cheap model (Hailuo 2.3 Fast) only
   for camera/smoke/light/landscape moves. No odd isolated close-ups (e.g. just a cigar). Host's
   expression must match the line (never looks like joking in a serious beat).
7. Never reuse the same image or clip twice in one short. Narration speed max 1.10 (1.15 = robotic).
8. ~34-40 s total, ~20 shots. Expected cost ~US$5-6 per short once the script is right.
9. Workflow: script -> cheap still preview (~$0.5-1) -> owner OK -> full production. Quote cost and get
   permission before every paid run.

## Lessons from 008 (Titanic, Time Travel #2)
- Host voice is now Chris (iP95p4xoKVk53GoZ742B, eleven_multilingual_v2, speed 1.05) with `voice_fx: vlog`.
- Talking scenes: Kling v3 Pro motion clip + lip sync (`talk_motion`) looks more natural than the photo
  avatar. Keep the face roughly frontal WHILE speaking (head turns break lip sync); optional `resync`
  (Sync lipsync-2, $3/min) for the most visible frontal shots.
- Talking clips are keyed on the WHOLE narration: any text or voice change re-generates every talking
  scene (~$0.5 each). Lock the script before making talking scenes.
- Story that worked best on preview: dramatic irony (viewer knows, host doesn't), fun first half, turn,
  tragedy, meaningful ending (no "I survived while others died").
- Always quote the cost and get an explicit yes before each paid run, even after the owner picks an option.

## Owner rules
- NEVER start any video production (never set a spec to `ready`, never run the pipeline) without asking
  the owner first and getting explicit permission for that specific run. No exceptions.
- Produce at most 2 shorts per day (owner's rule from 2026-10-26).
- Owner reviews videos before they are saved to the owner's PC.

## Next
- 007-012 (Yesterday's Tomorrow): specs + fact checks written
  (`specs/_build_yesterdays_tomorrow_batch.py`, `specs/FACTCHECK_007-012.md`) in the OLD structure.
  Rewrite them in the retention template (as done for 002-006 in `_build_never_built_batch.py`),
  then get owner confirmation and mark `ready`. Budget ~US$45; owner should top up fal first.
- Track per short: viewed-vs-swiped %, average % viewed, likes; compare 001 (old) vs new format.
- COST TEST (next session, needs owner permission + quoted cost first): keep EVERY shot moving (owner says
  fewer moving shots = boring). Use the premium model (Kling v3 Pro) only for hook + climax shots and a
  cheaper image-to-video model on fal for the other shots. Render the same short in both versions and
  show them side by side so the owner can judge. Goal: ~US$4-5 per short.
- Second channel research (next session): check YouTube/TikTok directly for channels doing
  "1990s TV news / sports broadcast format + weird true history stories". Owner wants a fresh topic with
  dopamine-heavy editing.
- TikTok-specific channel: later, after Paper Tomorrows data. First confirm whether South Korea is
  eligible for the TikTok Creator Rewards Program (needs 1 min+ videos, 10k followers, 100k views/30 days).
- Owner will cross-post the same shorts to Instagram Reels, Threads and TikTok (AI label on).

## PYOG bilingual plan (2026-10-29)
- Two separate channels: English = "Play Your Own Game" (existing channel); Korean = "당신만의 게임" (@당신만의게임); KR specs use mark_text + kicker_text "당신만의 게임". English channel handle is @playyourowngameplz.
- Every episode: Korean version (from EP003 on: voice Korean_IntellectualMan "M3", speed 0.92, warm conversational 해요체 script like a kind person explaining step by step; EP001-002 used Korean_CalmGentleman) + English adaptation (pyog/en/*.md, voice English_CaptivatingStoryteller "D", speed 0.95, lang English, spec id pyog_epXXX_en).
- English is rewritten naturally, not literal; stock keywords partly different from KR.
- Chapter title cards: yes for story/info episodes, NO for meditation/affirmation/sleep episodes.
- Cost: EN voice ~$0.1 per 1k chars (~$0.45-0.65/ep), KR re-render with cached voice ~$0.3.
- EP001+EP002 KR final and EN v1 delivered; EP003 on hold (status hold-ep003), needs EN script.

## Paper Tomorrows LONG-FORM recipe (decided 2026-10-30, LF002 Atlantropa)
Owner rule: "think through the optimal, best direction FIRST, then make it" (no trial-and-error spending).
- Pipeline: modal_app/pyog.py, spec name lf_*, script in longform/*.md. Voice Brian (ElevenLabs, voice_provider eleven).
- Visual mix per section, cuts every ~4.5 s:
  1. Reuse the matching short's Kling motion clips (spec short_clips, cropped to fill 16:9) - free.
  2. ~10-13 new moving scenes: AI still + Hailuo 2.3 Fast (ai item "image prompt >> motion", $0.25 each incl. image).
  3. Period/people/city sections: `stock: no` + `paint:` prompts (AI stills with varied Ken Burns, $0.06 each).
  4. Pixabay stock ONLY for era-neutral nature (sea, cliffs, desert, clouds, fields). Stock for "Munich", "dam",
     "city", "archive", "film" etc. returned modern/off-topic footage - never again.
- Brand: label "AI CONCEPT VISUALIZATION" 4 s, kicker "NEVER BUILT", mark "Paper Tomorrows", chapter cards.
- Music bed: outputs/shorts/music_doc_bed/music.mp3 (reuse).
- Target cost ~US$4 per episode, ~7-9 min. Quote and get approval before running.

- KR channel (당신만의게임) script style from EP003: 해요체 (~이에요/~거든요/~잖아요), ask a question then pause and answer, explain hard ideas with everyday analogies. Voice M3 Korean_IntellectualMan (chosen 2026-10-31).
- Keyword research method: YouTube autocomplete via suggestqueries (built-in browser on youtube.com, trustedTypes policy + JSONP).

## Titles vs thumbnails (2026-11-01, user decision)
- YouTube title and thumbnail text are always different and complementary: thumbnail pokes (e.g. "착하게 살수록 가난해진다?"), title opens a curiosity gap (e.g. "부자들이 돈보다 먼저 챙긴 단 한 가지"). Do not put the answer/keyword in the title; put search keywords in the description first line, tags and captions.
- Narration speed for PYOG: 1.1 (long-form and shorts), shorts gap 0.15.

## English voice (2026-11-03, user decision)
- From EP009 on, Play Your Own Game (English) uses MiniMax `English_Gentle-voiced_man` (sample C), speed 1.1, for long-form and shorts. Previous voice English_CaptivatingStoryteller sounded too AI-like to the user. ElevenLabs Daniel was preferred but rejected for cost (needs Pro $99/mo for daily output).
- Do not edit already-rendered specs with status "ready-*" (a diff re-triggers rendering); set the voice in new specs.

- Titles: do NOT use the "~하는 이유 / Why X..." template (user finds it cliche). Lead with a story scene, a direct question to the viewer, a sharp statement, or a named person (e.g. EP009 KR "스티브 잡스가 매일 아침 거울 앞에서 던진 질문"). Never state the conclusion in the title.

- Guided "together" sections: use {pause:N} markers (seconds of silence, music continues) so viewers can actually breathe along; ~3s inhale, ~4s exhale, 4-6s after imagery prompts. Total hold ~40s.

- Upload notes: ALWAYS include for every short (KR+EN) a description (2-3 lines + "▶ 전체 영상: <long title>" + hashtags, top 3 first, include #shorts) and 15-25 search-keyword tags (real search phrasing, mix broad/narrow, people/book names). See EP015-017 *_쇼츠_설명_태그.txt.
- 2026-11-13: 사용자 결정 — 영어(Play Your Own Game) 영상은 앞으로 만들지 않음. 한국어만 제작.

## PYOG visual QA rules (2026-11-22, user request after EP026)
- Longform stock: write `visuals` keywords that carry the mood of the line (e.g. "woman calmly cooking at home kitchen"), never a bare broad noun ("chef cooking"). Food/commercial-kitchen words are blocklisted (meat, steak, grill, bbq, burger, chef...). In preview review, judge every clip by "does this feel odd while hearing this sentence?", not just keyword match.
- Shorts characters: when one person appears in several images, define a fixed character sheet (age, hair, face, clothes) and paste the identical description into every prompt (consider reference-image editing — check cost first). Different people in the same setting must look clearly different (clothes/setting). After images are generated, view all 4 side by side and regenerate any image where the same person looks different, before rendering.

## Tags & search keywords (user request 2026-11-25)
- From EP029 on, take extra care with tags: many tags, all phrased the way people actually search (Korean search phrasing, not literal translations).
- Method: before writing tags, gather real searches: YouTube search-box autocomplete for the main keywords (via the built-in browser on the user's PC when available), plus related popular video titles. Mix broad (노자, 니체, 마음공부) + mid (노자 명언, 니체 아모르파티 뜻) + long-tail (자기 전 듣는 철학, 힘들 때 듣는 말).
- Fill the tag box close to the 500-character limit, no unrelated/spam tags.
- YouTube says title, thumbnail and description matter more than tags, so put the top 2-3 real search phrases in the title or first 2 lines of the description as well.
- Exposure checklist for every episode from EP029 (user: "use every method to maximize exposure"): real-search tags (autocomplete via built-in browser: suggestqueries.google.com client=firefox ds=yt hl=ko), top search phrase in title/description first 2 lines, chapters, 3 lead hashtags, upload SRT captions, shorts linked to longform via "관련 동영상", pinned comment with a question, playlist placement, end screen + cards to related episodes, consistent upload time.

## Script-writing guide (user: "앞으로 대본 만들 때 참고해줘", learned on EP029 Nietzsche, 2026-11-26)
Write the first draft this way so fewer revision rounds are needed:
1. Hook (first ~60 s): open with a relatable moment the listener has had (e.g. "그때 그 선택만 안 했더라면"), then the central question; open a loop (why/how) that the next section answers; correct one common misconception early ("아, 그랬어?" moment); preview 1-2 vivid scenes coming later; close with a promise ("끝날 때쯤 이 질문이 다르게 들릴 거예요"). No clickbait.
2. Person intro: detailed but easy and not boring - start from the familiar image (famous line/nickname), flip it ("알고 보니 여리고 아픈 사람"), use memorable verified facts (birth anecdote, unusual achievement, hardship, unrecognized in life). Don't repeat the hardships again in later sections/ending.
3. Hard quotes/concepts: never leave a quote abstract. Split into concrete scenes ("두 가지 모습"), explain right after in one plain line, add an everyday example per stage ("우리 삶으로 치면…"), say the order clearly ("첫 번째는… 두 번째는…").
4. Weave the user's core messages naturally (never preachy, phrased fresh each episode): every life stage is just a stage, do your best in each; no absolute must/must-not, life as play/"나만의 게임"; look at feelings with curiosity, sort heal/keep/let go; check the soul's mood; clear eyes -> synchronicity/creation; the more we remember who I/we are, the more we can choose in everything; we come from the same source and return to it, so no comparing.
5. Practices: concrete, one per idea (each idea maps to a practice); make nuance explicit so nothing reads as avoidance/passivity (e.g. 눈 돌리기 = 먼저 보고 고르기, 풀 수 있는 일은 마주하기).
6. Ending: one flowing close, not several endings; one easy metaphor (max two images), callback to the hook question, a short memorable last line that answers it.
7. Interpretations not in the source are marked ("어쩌면 ~인지도 몰라요"); quotes stay faithful; check every fact.
8. Self-check before showing: repetition inside the script and vs. past episodes, shorts and 영혼의 날씨; same word/phrase in consecutive lines; listening clarity (e.g. avoid "예라고" -> "그래, 라고"); length ~18-20 min at the slower pace.
9. Years/numbers: numerals in captions, Hangul reading via `say`; read smoothly without breaks.
- Shorts: use `line_vis` (e.g. [0,0,1,2,3]) so each spoken line shows the matching picture. When editing a shorts spec after its assets exist, set status "done" in the SAME commit, or the workflow re-generates (and re-bills) all its assets.
- gh CLI token may be invalid; repo is public, so poll runs with curl https://api.github.com/repos/papertomorrows/paper-tomorrows/actions/runs

## EP030 notes (2026-11-28)
- User: "문장 끝나고 다음 문장 너무 빨리 시작하지 말고 약간 쉬고" -> longform spec keys now: `sentence_pause` 0.4 (extra breath cut into paragraph clips at real pauses between sentences), `para_gap` 1.0, `section_gap` 1.0. Measured: ~0.9 s between sentences, ~1.4 s between paragraphs.
- After every longform render: check the whole narration (pause stats, pace outliers, mid-sentence breaks) AND scan the whole video at 1 frame / 2-8 s before delivering (user: narration/visual review belongs to production and post-production).
- `near_dupe` (e.g. 25): skip Pixabay ids within N of an already shown id (same shoot = repetitive).
- `spread_special` true: shorts images / own AI images are spread evenly through the section in script order (not all at the start). Split a long story section into two sections (second without title) so its AI images land in the right half.
- Pixabay has almost no high-jump footage: for sports/history stories rely on own AI images + `paint` fallback prompts per section; `max_ai_fallbacks` caps new fallback images.
- Hailuo motion on complex body action (high jump) came out wrong (jumper ends up standing / face down). Use stills for athletic motion.
- Careful with regex edits of section headers: a non-greedy `.*?` with re.S once spanned several headers and copied Fosbury prompts into the `day` section. Edit headers per section, then print every section's ai list to verify.
- Script rule (user, 2026-11-30, applies to ALL future scripts): easy but precise and delicate — never compress into vague phrases; say exactly what is meant (e.g. not "흐름이 막혔다" but "이 문제가 생긴 근본적인 이유는 뭘까요").

## 롱폼 화면-나레이션 맞추기 규칙 (2026-11-30, EP032부터 기본)
- 섹션 하나에 검색어 한 묶음을 주면 영상이 섹션 전체에 섞여 깔려서 말과 화면이 어긋남 (EP031 하루키: 글쓰기 이야기에 달리기 영상).
- 이야기 주제가 바뀌는 문단마다 제목 없는 하위 섹션으로 나누고, 문단 내용에 맞는 visuals/ai/paint/short_media를 따로 지정 (EP032는 47개).
- para_gap = section_gap(1.0)이라 나눠도 나레이션 타이밍은 그대로.
- 렌더 전 preview로 picks.txt를 문단 내용과 대조해 vetting, 렌더 후 자막 타임라인과 화면을 나란히 놓고 검사.
- 기존 ai/paint 프롬프트 문자열을 그대로 재사용하면 캐시되어 무료. max_ai_fallbacks = 이번 렌더에서 새로 생성할 수 있는 그림 수.
- (2026-12-01 사용자 피드백, EP032: 우유·카페 이야기 중에 반창고 그림이 먼저 나옴) 원인: 한 하위 섹션에 다른 주제 그림(우유 + 반창고)을 같이 넣어서, 섹션 안에서 섞여 순서가 어긋남. 그림 예산이 차면 다른 섹션 그림을 빌려 오던 것도 원인.
- 규칙: 하위 섹션 = 한 주제. 그 섹션의 visuals/ai/paint는 전부 그 주제(우유·카페면 우유·카페 그림만). 주제가 바뀌는 바로 그 문장에서 섹션을 끊음(필요하면 문단을 쪼갬).
- 여러 장 OK, 단 전부 지금 말하는 내용과 맞을 것. 맞는 게 없으면 맞는 한 장을 길게 두거나, 새 그림 생성. 다른 섹션 그림 빌려 오기 금지.
- pyog.py `topic_lock`(기본 true): 예산이 차면 같은 섹션 그림을 길게 보여 주고, 그림이 하나도 없는 섹션만 새로 생성.
- preview가 storyboard.txt를 만듦(섹션별 시간, 들어갈 그림 목록, 그동안 나오는 문장). 최종 렌더 전에 이걸로 문장-그림을 하나씩 대조.

## EP033 (2026-12-03) 거절 연습
- 쇼츠 KR_108/109/110 (pyog_sh108_rejectpain, sh109_sayno, sh110_selfreject), 롱폼 pyog_ep033 (35:04).
- minimax TTS 콘텐츠 필터 오탐: "숨고 싶어 하는", "몸의 어디가 반응…가슴이 조이는지" 문장이 self-harm/sexual로 막힘 → 뜻 유지하며 표현 바꿈.
- fresh_before를 지금 시각으로 두면 캐시된 모든 클립이 빠져 stock이 거의 안 잡힘. EP033은 fresh_before 제거 + EP032 credits id 전부 ban.
- pyog `paint_unique`: 섹션 paint 프롬프트 수만큼만 생성, 나머지는 같은 섹션 그림을 길게(비용 절약, 주제 고정). 섹션마다 장면 paint를 2~3개 써 두기.
- 키워드 함정: "moving boxes"→구름(moving clouds), "door opening light"→폐허, "parking lot"→후지산. 이런 섹션은 stock: no.
- 렌더 후 한 클립만 틀리면 재렌더 대신: 같은 섹션 AI 프레임 상단 78% 크롭 + 같은 ASS 스타일 자막(Cap 70/Mark 26) 재생성 → overlay로 교체하며 최종 재인코딩.
- (2026-12-03 사용자 지적: "2012년"을 이상하게 읽음) 원인: say 규칙 "2년"→"이 년"이 "2012년" 안에 걸려 "201이 년". 수정: pyog say 치환은 긴 키 먼저 + 숫자 앞에 다른 숫자가 붙어 있으면 적용 안 함.
- 규칙(절대): 대본의 모든 숫자(연도·금액·횟수·시간)를 say 맵에서 한글 읽기로 지정해 TTS가 숫자를 직접 해석하지 않게 함. 렌더 전에 숫자가 들어간 모든 문장의 실제 읽기 문장을 표로 뽑아 확인(남은 숫자 0개).
- (2026-12-03 사용자 지적: "백 일을"→"백닐을") 띄어 쓴 한글 숫자 + 모음으로 시작하는 단위(일, 월, 억 등)는 TTS가 ㄴ을 넣어 읽음. say 값은 숫자와 단위를 붙여 씀: 백일, 삼십일, 일학년, 십일월. 렌더 전 읽기표에서 "숫자 + 공백 + 모음 시작 단위" 패턴이 0개인지 확인.
- (2026-12-03 사용자 피드백: EP033 한 이미지가 너무 오래 머묾, 이미지 생성 많음) 다음 편부터: 한 화면 최대 약 10초. 설계 단계에서 10초당 1장면 계획, preview storyboard에서 hold>10s 섹션은 렌더 전에 보강. 비용 없이 장면 늘리기: 같은 그림을 다른 크롭/줌/패닝으로 나눠 쓰는 기능(pyog에 추가 예정). 키워드별 stock 결과 사전 확인. 새 그림 장수를 세어 정확한 비용 먼저 안내.
- EP033 비용 추정 약 9,000~10,500원(롱폼 새 그림 약 75~85장 + 쇼츠 15장 + 애니 3 + TTS).
- (2026-12-03 사용자 피드백: EP033 지아가 장면마다 다른 사람) 원인: 롱폼 pyog ai/paint는 글 설명만으로 장면마다 따로 생성 → 얼굴·나이·옷이 매번 바뀜. 쇼츠처럼 기준 이미지(ref)를 쓰지 않음.
- 규칙(다음 편부터): 주인공이 여러 장면에 나오면 먼저 인물 기준 이미지 1장을 만들고, 그 인물이 나오는 모든 장면은 기준 이미지를 참조(flux-2-pro edit, 쇼츠의 ref 방식)해 생성. 나이가 바뀌는 인물(6살·14살·30살)은 나이대별 기준 이미지를 따로 둠. pyog에 캐릭터 ref 기능 추가 필요. 렌더 전 그 인물 장면들을 한 장에 모아 같은 사람인지 확인.
- (2026-12-03 사용자 피드백) 장면 그림마다 인물의 행동·표정을 그 문장 내용에 정확히 맞출 것. 예: EP033 로비 장면은 "떨리는 목소리, 쿵쾅거리는 심장"인데 인물이 웃고 있었음. 프롬프트에 그 순간의 감정(긴장·창피·안도·기쁨)과 몸짓(손 떨림, 고개 숙임, 뒤돌아 뛰기)을 구체적으로 쓰고, 렌더 전 장면표에서 문장과 표정이 맞는지 확인.
- EP034(경외감, 16:17) 완성. pyog 새 기능: spec "chars"{name: 설명} → 기준 그림 생성, ai/paint 프롬프트의 "@name"은 flux-2-pro/edit로 기준 그림 참조(인물 일관성 확인됨). "preview_chars": true면 미리보기에서 인물 장면을 먼저 그려 한 장에 모아 확인(본 렌더에서 캐시 재사용). "max_hold": 9.5 → 섹션 그림이 부족하면 같은 그림을 다른 크롭/구간으로 다시 보여 10초 넘는 화면 없음. 섹션 헤더 "clip: N"으로 섹션별 컷 길이. 비용: 그림 약 55장(기준 3 + 참조편집 약 22).
- EP034 교훈: "goosebumps on forearm" 그림은 피부병처럼 보임 → 신체 클로즈업 금지. 로컬 오버레이 패치(크롭한 같은 섹션 그림 + ASS 자막 재렌더)로 교체함. 여러 항목 나열 문단(여덟 가지 경이)은 스톡 순서가 말과 안 맞음 → 한 장 콜라주 + max_hold 재프레이밍이 잘 맞음.
- 주의(EP034): 쇼츠 assets 모드는 캐시가 없어 spec을 다시 올리면 그림·움직임·음성을 전부 새로 만든다(111·112 재녹음 때 약 2,000원 낭비). 한 줄만 고칠 때는 바뀌지 않은 images 항목에 {"skip": true}, voices 항목에 "skip": true를 넣어 기존 파일을 유지할 것(voices skip은 pipeline에 추가함). 애니메이션은 그림 url이 없으면 자동으로 건너뜀.
- TTS 발음: 겹받침 낱말(기슭→깃 오독)은 녹음 전 tools/check_gyeop.py로 찾아 say 맵에 소리 나는 대로(기슬게서, 말께, 여덜) 넣는다. "와,"는 짧게 끊겨 읽히므로 읽기만 "와아!"로.
- 제작 순서(2026-12-04 사용자 지시, 앞으로 계속): 대본 확정 → 쇼츠 후보 제시·사용자 3개 선택 → 쇼츠 먼저 제작 → 쇼츠 그림을 롱폼 해당 섹션에 short_media로 재사용 → 롱폼 비용 산정·"만들어" → 롱폼 제작. 비용 견적은 쇼츠 재사용분을 뺀 정확한 장수로.

## 영상 제작 원칙 추가 (2026-12-06, 사용자 요청)
- 영상 차별화: 비슷한 AI 이미지·영상이 반복되지 않게 장면 구성 다양화 (같은 구도/모티프 연속 금지, 섹션마다 샷 유형 섞기: 와이드/클로즈업/상징/실사 스톡/텍스트 카드)
- 영상 품질: 주제에 맞는 실사 스톡 영상 + AI 생성 이미지·영상 조합 개선
- 수익화 경쟁력: 대량생산 AI 콘텐츠처럼 보이지 않게 회차마다 고유 비주얼 컨셉 + 실질적 콘텐츠 가치
- 다큐 느낌: 이름/연도 자막, 인용 카드, 필름 질감·색보정, 효과음. 남의 인터뷰 영상은 저작권 때문에 사용 안 함(퍼블릭도메인/CC만). AI 이미지에 '재연' 표기 안 함. 가짜 인터뷰 금지.

## EP036 (영혼이 고른 삶, 25:56) 완성 2026-12-06
- 쇼츠 117·118·119 (움직임 없이 그림 6장씩, 편마다 다른 화풍: 실사 출근길 / 무대 조명 / 우주 극장). 118 첼로→바이올린 재생성.
- 롱폼: 쇼츠 그림 18장 재사용, @man 인물(sh117 img_00), 새 그림 28 + 대체 6. full2에서 상하이 야경 반복·지도·망원경·할머니 클로즈업 등 ban.
- 주의: fal 잔액 소진 시 "User is locked. Exhausted balance" → 충전 직후에도 몇 분간 잠김이 남을 수 있음(2번 실패 후 3번째 성공).
- 26분 영상은 원본 520MB → 기기 전송 한도 400MB 넘음. crf24/maxrate 2500k로 재인코딩(390MB) 후 전달.
- (2026-12-06 사용자 지시, 앞으로 계속) 대본 확정 전 '논리 일관성 점검'을 따로 할 것: 섹션마다 핵심 주장 한 줄씩 뽑아 서로 부딪치는 곳이 없는지(예: EP036 "결말은 일부러 가려 둔다" ↔ "선택으로 흐름이 바뀐다"), 비유가 주장과 반대 뜻을 품지 않는지(추리 드라마=정해진 결말), 인용한 출처의 뜻을 옮기며 바꾸지 않았는지 확인하고 결과를 사용자에게 보고.

## EP038 (나를 지치게 하는 6개의 문, 12:01) 완성 2026-12-07
- 쇼츠 120·121·122 (실사, 같은 여자 주인공: 120 img_00을 121·122에서 ref_url로 참조 → 세 편 모두 같은 얼굴). 121·122는 120 완료 후 따로 push.
- 롱폼: chars woman = sh120 img_00, 쇼츠 그림 21장 재사용, 새 AI 19 + paint 3. full에서 d4_b '귓속말 동료' 프롬프트가 키스하는 커플로 나옴 → 프롬프트에 "two female coworkers, not touching" 명시 후 full2(1장만 재생성).
- ban 추가: 24745(콜로니얼 거리), 12421(달·찬장 그림), 307302(새), 14476(석조 주택).
- 비용 약 3,300원(쇼츠 약 1,550 + 롱폼 약 1,750).
- (2026-12-07 사용자 지시) 대본에 올드하고 교훈조인 표현 금지("그 말, 지금 이 방에 있나?", "마음에 없는 네가 쌓이면", "자동 응답처럼" 등) → 젊고 담백한 말투. 문 이름은 내레이션에서 먼저 말로 불러 주기(귀로 듣는 시청자용).

## 대본 방향 (2026-12-07 사용자 지시, 앞으로 모든 영상)
- EP039 머스크 편 최종 대본이 기준: 첫 문장부터 시청자 자신의 고민("미뤄 둔 그 일")으로 시작 → "영상 끝나면 손에 쥘 것" 약속 → 인물 이야기는 근거로 두세 줄만 → 나머지는 내 삶에서 바로 써먹는 구체적 방법(돈·성장·감정·실행) → 처음 장면을 끝의 행동(댓글 질문)으로 회수.
- 인물 배경·생애·연대기는 최소화(특히 앞부분 금지). 시청자가 원하는 건 "그래서 내 삶이 어떻게 달라지나".
- 젊은 층을 특히 겨냥: 신선하고 흥미진진하게, 억지 힙 말고, 올드한 표현 금지. 게임 비유(공략법, 0.1 버전, 보스전 음악) 같은 요즘 말.
- 참고 게시물을 바탕으로 쓸 땐 구성·표현을 원글과 다르게(베끼기 금지).

## 젊은층 타깃 내레이션 (2026-12-08 사용자 확정, EP039부터)
- 목소리: MiniMax Korean_PlayboyCharmer, speed 1.1, pitch 0(톤 낮추지 말 것), voice_modify {"intensity": 50}. 샘플 L3.
- 말끝이 날리지 않게: "~고," 나열 대신 "~요."로 짧게 끊기, 긴 문장은 둘로, 질문은 하나씩 끊기, 소제목 뒤 짧은 멈춤.
- pyog.py: spec "voice_modify" 지원 추가, 문장 속 MiniMax 멈춤 <#0.3#> 지원(읽기에만 쓰이고 자막에서는 빠짐).

## EP039 (머스크식 인생 공략법, 7:29) 완성 2026-12-08
- 새 내레이션(매력남 1.1, intensity 50) 첫 적용. 12분 분량 대본이 7분 29초로 나옴(목소리가 빠름) → 다음부터 길이 예상은 대본 글자수/6.3자초 기준.
- 쇼츠 123(돈 질문)·124(머스크도 무서웠다), 같은 청년(@man = sh123 img_00, 124는 ref_url). ref_url 편집은 원본 배경(사무실)이 따라오는 경향 → 다른 장소가 필요하면 배경을 프롬프트에 강하게 쓰거나 ref 없이 그릴 것.
- 비용 약 2,700원(샘플 목소리 약 1,300원 별도).

## EP040 (보류 — 제작 예정)
- 확정 방향: C안 "나를 가난하게 만드는 생각 5가지" + 무의식 정화(영성) — 대본 /mnt/user-data/outputs/EP040/EP040_가난한생각정화_대본.txt (약 4,900자, 12~13분)
- 구조: 몸 신호로 알아차리기 → 정화 4단계(알아차리기/뿌리+숨은 이유/느끼고 보내기/새 문장+증거) → 생각 5개(속물·돈복·힘들게·받을 자격·티끌) → 기본 설정 바꾸기 → 댓글 번호+새 문장
- 사용자 지적: 회사원 기준 금지(모든 사람 대상), 크몽·숨고 등 특정 경로 금지, 재테크 팁 나열은 별로
- 다음: 길이 유지/10분 축약 결정 → 쇼츠 후보 → 비용 견적 → "만들어"

## EP041 (무의식 정화, 16:09) 완성 2026-12-10
- 목소리: 원래 목소리 Korean_IntellectualMan (롱폼 1.14, 쇼츠 1.15), voice_modify 없음. 사용자 요청으로 젊은 목소리(PlayboyCharmer) 대신 복귀.
- 쇼츠 125(다음에 하자)·126(5분마다 확인)·127(울어도 돼), 새 주인공(@woman = sh125 img_00, 세이지그린 맨투맨·낮은 포니테일).
- 주의: 쇼츠 이미지 다시 그리기는 {"ref":0}이 같은 실행에서 img 0을 새로 그릴 때만 됨 → 다시 그릴 땐 ref_url(게시된 img_00) + 목소리 skip.
- ref_url 편집은 원본 구도(침대·노트북)를 따라가는 경향이 강함 → 안 맞으면 line_vis 순서 바꾸기로 해결.
- 새 연출(비용 0): tools/gfx_radio_dial.py(불안→설렘 다이얼), tools/gfx_sns.py(가상 앱 'moment' 피드), spec key_lines(화면 가운데 핵심 문장), kb_variety(Ken Burns 7종), finish(그레인+빛 호흡). 사용자가 게임 화면 단계 표시·브레이크 게이지는 거절.
- 장 제목 카드가 그래픽 클립 위에 겹침 → 제목 있는 섹션은 정지 이미지를 먼저 둘 것.
- 술 장면 금지(AI 프롬프트에 no alcohol). 대본에 전문가·상담 연락 권유 문장 넣지 말 것(사용자 요청).
- 비용 약 5,800원(쇼츠 다시 그리기 포함). Hailuo 움직이는 클립 3개.
- (2026-12-10 사용자 결정) 앞으로 영상마다 배경음악을 바꿀 것 (pyog_test1/music.mp3 재사용 금지). 대본 쓰기 전에 매번 "이번 편에 본인 이야기·관점을 어떻게 넣을지" 사용자에게 먼저 물어볼 것. 사용자는 별도 시리즈(본인 목소리, 3분, 매일)를 구상 중.

## EP042 (보류): 머스크 'NPC·대화 트리' 비유
- 참고: /mnt/user-data/outputs/EP042/참고_머스크_NPC_스레드.jpg (Tablet 매거진 인터뷰, 2026-12 초, 해외에서 '사람 무시' 비판 받음)
- 제안 방향: 남을 NPC로 보지 말고 '나도 모르게 NPC 모드로 사는 신호 → 내 대화 트리 넓혀 플레이어 되기'. 머스크는 근거 2~3줄. EP041(반복 감정 패턴)과 연결.
- 대본 전에 물어볼 것: 본인 NPC 경험·깨고 나온 계기 / 머스크 말에 대한 관점 / 꼭 넣을 메시지 / 초점(돈·성장 vs 관계·삶)

## EP043 (보류): 완벽주의 — "완벽하지 않더라도 공격적으로 완수하라", 피카소·세스 고딘 "자주 세상에 내보내라"
- 참고: /mnt/user-data/outputs/EP043/참고_완벽주의_세스고딘_스레드.jpg
- 주의: 사용자는 EP039에서 '완벽 말고 완료', '0.1 버전', '베타', '못생긴 첫 작품' 표현·개념을 거절함 → 다른 표현·각도로. '준비 말고, 실전'(EP039)과 겹치지 않게.
- 사실 확인 필요: 피카소 작품 수(원글 '1000점 이상' — 실제로는 훨씬 많음), 세스 고딘 인용 출처.
- 대본 전에 본인 경험·관점 먼저 물어볼 것.

## EP044 (보류): 매력 = 자기 세계가 크고 충만한 사람 (타인 인정 구걸하지 않음, 스스로 자족, 외부 노이즈에서 멀어짐)
- 참고: /mnt/user-data/outputs/EP044/참고_자기세계_매력_스레드.jpg (소설 발췌 — 문장 인용 말고 아이디어만 사용)
- 대본 전에 본인 경험·관점 먼저 물어볼 것.

## EP045 (보류): 현재의 정체성에 갇히지 않기
- 참고: /mnt/user-data/outputs/EP045/참고_정체성에갇히지않기_스레드.jpg (스스로 부여한 정체성, 확언보다 일상에서 나를 대하는 방식, 가치를 증명하려 하지 않기)
- 주의: EP040 '받을 자격'·'제값 받기', EP042 '나는 원래 이런 사람'과 겹치지 않게 각도 잡기. 원글 문장 그대로 쓰지 않기.

## EP046 (보류): 지금 당장은 좋은 일인지 나쁜 일인지 알 수 없는 것들
- 사용자 지정 주제 (참고 글 없음). 핵심: 지금 일어난 일이 당장 좋은 일인지 나쁜 일인지는 지금 알 수 없다는 것 (선택으로 흐름이 바뀐다는 의미가 아님 — 사용자 정정).
- 대본 전에 본인 경험·관점 먼저 물어볼 것.

## EP042 NPC 모드 (2026-12-12)
- 대본 최종: /mnt/user-data/outputs/EP042/EP042_NPC모드_대본_최종.txt (v6), 롱폼 md pyog/ep042_npc.md
- 쇼츠: sh128_crossbow(석궁 살래), sh129_whythree(왜 세 번), sh130_empty(다 이뤘는데 허전) — line_vis 꼭 넣기(없으면 이미지가 대사와 안 맞음)
- 새 주인공: 20대 후반 남성, 회색 맨투맨 (sh129 img_00 기준). 석궁 상점 주인 sh128 img_00
- 새 배경음악: outputs/shorts/music_ep042_lofi/music.mp3 (Stable Audio, 밝은 로파이) — 다음 편은 또 새 곡
- 무료 그래픽: tools/gfx_ep042.py (four/timer/ladder/compare). 롱폼에서 영상 클립은 max_hold(9.5s) 넘으면 처음부터 다시 재생되므로 섹션을 짧게 나눌 것
- 업로드 정리는 앞으로 파일 하나에 롱폼+쇼츠 전부: 롱폼 제목/설명란(소개+챕터+출처+해시태그를 한 블록으로 복사 가능)/태그/고정댓글, 쇼츠마다 제목/설명(출처 포함)/태그. 출처=Pixabay는 "영상 일부: Pixabay" 한 줄만(링크 나열 X), 인용 기사 URL, AI 이미지·음악 표기
- [다음 편부터 필수] 나레이션: 따옴표·불필요한 쉼표 때문에 TTS가 끊겨 읽음("그냥"). 자막엔 그대로 두고 읽는 글(say map/raw)에서는 따옴표 빼고 숨 쉬는 곳에만 쉼표. 사람처럼 끊김 없이.
- [다음 편부터 필수] 장면: 시작 1분 30초에 서로 다른 장면 충분히(10장+), max_hold 6초 정도, 같은 사진을 구도만 바꿔 연달아 쓰지 않기, 비슷한 구도 이미지 두 장 연속 금지.
- [필수] 음성 검사: 롱폼 spec에 "spoken_clean": true, "voice_check": true. 먼저 "voice_only": true로 음성만 만들어 voice_check.txt(deliveries) 확인 → tools/vc_filter.py로 실제 문제만 보기 → 고친 뒤 full render. 쇼츠는 specs/asr_*.json(shorts 목록)으로 modal_app/asr_check.py 실행 → outputs/shorts/asr_*/voice_check.txt. 잘못 들린 단어는 다른 말로 바꾸기(예: 이뤘어요→잃었어요로 들림, 석궁은→석품/석훈, 다예요→다 해요, 짤 때→자일 때). 발음 보정(say map)으로 글자 바꿔 넣기 금지(삶은→살믄 등이 "살게"로 들림). 그런데 뒤 0.45초 쉼은 자연스러운 편.
- 롱폼 그래픽 영상은 한 장면(max_hold) 안에 끝나게 짧게 자르기. 넘치면 처음부터 다시 재생됨.
- [다음 편부터] 채널 데이터(2026-12-13, 28일): 터진 영상 2편(이 영상이 보였다면 7:57 / 애쓰지 않아도 흘러가는 삶)은 노출 21만·9만, 나머지 롱폼 노출 5천~1만. 클릭률은 다 4~5.6%로 비슷 → 차이는 노출. 한 번 볼 때 평균 약 1분 → 처음 1분이 관건.
  적용: 메시지형 제목(시청자에게 말 거는), 8~10분 길이, 처음 1분에 핵심 약속+바로 첫 방법, 어두운 배경+금색 큰 글씨 썸네일, 업로드 정리에 최종 화면·카드·고정 댓글·쇼츠 관련 동영상 연결 정보 포함. 옛날 영상 썸네일·제목은 고치지 않기로 함.

## EP046 아직 모른다 (2026-12-13)
- 쇼츠 sh133_exhibit(약속 취소 전시회), sh134_onephrase(아직 몰라 한 마디). 새 주인공: 20대 후반 여성, 크림 니트(sh133 img_00). 새 음악: outputs/shorts/pyog_sh133_exhibit/music.mp3 (피아노+앰비언트)
- 새 손그림 그래픽: tools/gfx_ep046.py (flip/timeline/door_close/door_open/memo/levelup/three/reflect, 어두운 책상 배경, NanumPenScript). 세로 기본, 가로는 "6 1920 1080" 인자. SPEED 환경변수로 빠르게.
- 쇼츠 빌더: spec "visuals"(mp4 그래픽 섞기), "cap_pause"(문장 중간 긴 쉼 줄이기), "min_tempo".
- 롱폼: 섹션당 그림 수가 ceil(길이/6)보다 적으면 같은 그림 반복·그래픽 처음부터 재생 → clip_seconds 6, 섹션마다 그림 충분히. title 있는 섹션 첫 화면에 그래픽 두지 말 것(제목 글씨 겹침). 이상한 스톡은 ban_ids.
- fal.ai 잔액 바닥나면 FAL_BALANCE_EXHAUSTED — 사용자에게 충전 요청.
