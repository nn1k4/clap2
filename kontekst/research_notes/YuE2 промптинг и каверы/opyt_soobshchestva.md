# Community practice, recipes and common mistakes running YuE2 locally (m-a-p/YuE2-3B)

> Research date: 2026-11-01. Sources are dated where the page exposed a date; several GitHub/HF pages show only relative timestamps ("about 1 month ago"), which I have preserved as-is.
>
> **Critical caveat for the report writer:** YuE v1 (the 7B+1B two-stage model from the 2025 paper, arXiv 2503.08638) and YuE2 (3B, symbolic-planning, arXiv 2609.33757) are routinely conflated. The widely-quoted "80 GB VRAM for a full song" figure is **YuE v1** guidance from the original README/paper ([arXiv 2503.08638](https://arxiv.org/html/2503.08638v1)) and does **not** apply to YuE2-3B. Any blog repeating 80 GB for YuE2 is recycling v1 text. Likewise v1-era advice about "dual-track prompting", "in-context learning with a reference song" and `--audio_prompt` does not transfer: YuE2 has **no audio-reference input at all** (see official SKILL.md below).

---

## Q1. Reported failure modes and the fixes that worked

### Takeaway
The dominant *documented* YuE2 failure modes are not "garbled vocals" in the v1 sense but structural: lyric drift across sections when lyrics are passed as one block, abrupt endings from semantic-token budget exhaustion, early end-token emission in cover/prefix workflows, vocals appearing in requested instrumentals, doubled final syllables from transcription artifacts, and silent vocals when lyrics are too short for the style. The best-documented fixes come from one deep community cover project (Ornn8, issue #261) and the official ComfyUI troubleshooting list.

### Cited findings

**Abrupt endings / truncated audio (budget exhaustion)**
- Official ComfyUI docs: "If the console reports the semantic budget ended before the end token, the audio may cut off abruptly. Raise Max Duration." But if a *budget reduction* was also logged, the fix is the opposite — shorten the prompt instead of raising duration — [ComfyUI YuE2 tutorial](https://docs.comfy.org/tutorials/audio/yue2/yue2)
- The budget is **25 semantic tokens per second** of audio; style + lyrics + ABC plan all consume from the same context, so a long style prompt silently reduces the achievable song length ("song budget was lowered to fit the prompt"), and an over-long prompt errors out entirely — [ComfyUI YuE2 tutorial](https://docs.comfy.org/tutorials/audio/yue2/yue2)
- Separate failure: the **ABC/notation phase** can cut the score short; fix is raising `max_abc_tokens` on the YuE2 Generate ABC node — [ComfyUI YuE2 tutorial](https://docs.comfy.org/tutorials/audio/yue2/yue2)
- In pytraveler's node pack the score has its own budget of **4096 tokens, about five minutes of music**, independent of `max_seconds` which "stops the singing, not the score" — [pytraveler/YuE2-ComfyUI](https://github.com/pytraveler/YuE2-ComfyUI)

**Lyric drift across sections (cover workflows)**
- Ornn8 (issue #261, opened Oct 20 2026): "Putting all lyrics in one block drifted after the first section." Fix: **one lyric block per section label, in order, with empty blocks for instrumental sections** — [YuE issue #261](https://github.com/multimodal-art-projection/YuE/issues/261)

**Early stop right after a forced prefix (cover workflows)**
- Ornn8: YuE2 sometimes emitted the end token immediately after the forced semantic prefix, and this was "sensitive to reference alignment." One concrete case stopped at **0.9 s** with a measured clip tempo of **60.609 BPM**, while a successful run on the same material sang the whole song at **60.683 BPM** — i.e. a ~0.07 BPM difference in the reference flipped the outcome — [YuE issue #261](https://github.com/multimodal-art-projection/YuE/issues/261)

**Speech-like / non-sung output (tempo mismatch)**
- Ornn8: when a reference section kept its own tempo marking, "the output followed the audio's tempo and became speech." Fix: use **one tempo for the whole composite score**, pick the reference clip nearest the song's tempo, and time-stretch it **by at most 1.18×** — [YuE issue #261](https://github.com/multimodal-art-projection/YuE/issues/261)

**Doubled last syllable**
- Ornn8: SheetSage2 sometimes splits a held line-final note into two same-pitch attacks, so YuE2 sings the syllable twice. Fix: **tie the pair, but only in lines that have more notes than syllables.** The author explicitly notes "changing anything else made results worse" — [YuE issue #261](https://github.com/multimodal-art-projection/YuE/issues/261)

**Looping / hallucinated lyrics (upstream ASR, not YuE2)**
- Ornn8: Whisper's `condition_on_previous_text` "made long songs loop on one line"; Whisper also hallucinated credits, subtitles and stray English over instrumental parts of Chinese songs, "which YuE2 then sang." Fix: filter these out before building the lyric blocks — [YuE issue #261](https://github.com/multimodal-art-projection/YuE/issues/261)
- Reference-length artifact: MERT drops a sub-second tail for inputs just over a multiple of 30 s; avoid those lengths — [YuE issue #261](https://github.com/multimodal-art-projection/YuE/issues/261)

**Silent / missing vocals**
- pytraveler's node-pack README reports a measured effect: "Lyrics too short for a long instrumental style can leave the voice silent. One line got no voice in **8 of 8** scores, while nine lines gave the voice its notes in **4 of 4**" — [pytraveler/YuE2-ComfyUI](https://github.com/pytraveler/YuE2-ComfyUI)

**Unwanted vocals in instrumentals**
- Open issue #208 (Sep 28 2026): "Instrumental generation still produces human voices" — [YuE issues](https://github.com/multimodal-art-projection/YuE/issues)
- HF discussion #1 (Ixel1, ~2 months ago): "Reliable instrumental-only output" — [HF discussions](https://huggingface.co/m-a-p/YuE2-3B/discussions)
- pytraveler's empirical fix for the inverse case: to get a cappella, write literally "a cappella" in the **style** field — "other phrasings did not remove the accompaniment" — [pytraveler/YuE2-ComfyUI](https://github.com/pytraveler/YuE2-ComfyUI)

**Corrupted output on Apple silicon**
- Open issue #268 (Oct 21 2026): "MPS: torch 2.10 corrupts decode attention" — an upstream PyTorch bug on MPS that corrupts decoded output — [YuE issues](https://github.com/multimodal-art-projection/YuE/issues)
- Mac support is described as experimental with reported install errors — [MindStudio](https://www.mindstudio.ai/blog/yue2-local-ai-music-install)

**Timing / meter problems**
- Open issue #258 (Oct 16 2026): "Unable to reliably create music with set time signatures" — [YuE issues](https://github.com/multimodal-art-projection/YuE/issues)
- Open issue #183 (Sep 15 2026): "SheetSage2's rhythm grid cannot encode an in-beat tuplet" — a representational limit of the transcriber, so some rhythms cannot round-trip through the cover pipeline — [YuE issues](https://github.com/multimodal-art-projection/YuE/issues)
- pytraveler: transcribing with `listen` = "the whole song" can **fragment drum-and-bass instrumentals** — one came back with **49 meter changes**; `listen` = "a minute at a time" helps for singer recordings but not for instrumentals — [pytraveler/YuE2-ComfyUI](https://github.com/pytraveler/YuE2-ComfyUI)

**Pronunciation / language**
- HF discussion #30 (Exo87, ~24 days ago): "Arabic language support and ABC melody issues"; #7 (stablellama): "Supported languages" — [HF discussions](https://huggingface.co/m-a-p/YuE2-3B/discussions). I could not read the replies, so these are open questions, not documented failures.
- pytraveler warns against a common prompting mistake read as a stress mark: "A capital letter inside a word splits it where you clicked. It is **not** a stress mark" — [pytraveler/YuE2-ComfyUI](https://github.com/pytraveler/YuE2-ComfyUI)
- Lyric alignment is explicitly *not* phonetic: the official skill says lyric adaptation uses "a syllable/phoneme-to-note sidecar, which is not hard acoustic alignment," and recommends treating ASR/PER and listening as separate evidence — [YuE2 SKILL.md](https://github.com/multimodal-art-projection/YuE/blob/main/skills/yue2-music/SKILL.md)
- YuE v1 authors already stated Whisper transcription accuracy is "insufficiently robust for reliable automated lyrics-following," so they used human raters — relevant because community cover tooling depends on Whisper — [YuE paper](https://arxiv.org/html/2503.08638v1)

**Repeated sections / re-singing the whole song**
- pytraveler issue #13: Edit Track "sometimes re-sings a whole song." Maintainer explanation: ComfyUI loses the cached track after a restart or after another workflow runs, so YuE2 Generate Song sings the whole track from scratch before the edit starts; additionally a **randomized or incrementing seed makes each Render produce a new song** — [pytraveler issue #13](https://github.com/pytraveler/YuE2-ComfyUI/issues/13)
- Edit Track rejects foreign input: "Edit Track only accepts tracks made by this installation or saved as FLAC/WAV"; an MP3 or other lossy file "cannot be matched back to a song for editing"; vocal-only edits are refused — the whole song must be edited first — [pytraveler issue #6](https://github.com/pytraveler/YuE2-ComfyUI/issues/6), [pytraveler/YuE2-ComfyUI](https://github.com/pytraveler/YuE2-ComfyUI)

**Infinite / hung generation**
- Yue2_Studio issue #22 (RTX 4060, 8 GB): generation runs indefinitely with GPU utilisation and VRAM pinned at 100% while power draw and temperature fall — a classic stall signature, not a slow run — [Yue2_Studio issue #22](https://github.com/vrgamegirl19/Yue2_Studio/issues/22)
- yue2.cpp: `%%yue2-gen` holes in a partial score are "retried up to four times, then filled with rests (`ZN|`)" — i.e. the runtime fails soft to silence rather than hanging — [engival/yue2.cpp](https://github.com/engival/yue2.cpp)

**Voice variety / style adherence (quality complaints)**
- Issue #211 (SarahPeterson2854, Oct 1 2026), verbatim: "The same style prompts result in much flatter/plain songs and poorer adherence to genre than suno." The poster also says sung lyrics don't fit the style. **Two 👎 reactions and, as of fetch, no maintainer reply or prompting advice in the thread** — so this is a single anecdote, visibly contested — [YuE issue #211](https://github.com/multimodal-art-projection/YuE/issues/211)
- HF discussion #21 (UniversalLove333, ~1 month ago): "Same female voice in every generation"; #10 (iamscr3wballl): "Difficulty making rock songs" — [HF discussions](https://huggingface.co/m-a-p/YuE2-3B/discussions)
- Open issue #216 (Oct 5 2026) requests **per-section vocal control in lyric tags**, which is currently absent — [YuE issues](https://github.com/multimodal-art-projection/YuE/issues)
- pytraveler confirms this empirically: "naming two voices asks for both but does not assign them to sections. Tags like `[Chorus - male rap vocal]` did not place voices where asked" — [pytraveler/YuE2-ComfyUI](https://github.com/pytraveler/YuE2-ComfyUI)

**Seed behaviour (the "just try another seed" advice, qualified)**
- pytraveler's pack: the same seed + same settings produces the same song **byte for byte**, because each stage's attention kernel is pinned. "The same settings" includes `attention_backend`, `max_seconds`, and the exact lyrics, **capitalisation included**. Also: "The ceiling is not a free parameter" — changing `max_seconds` changes the song for the same seed, so **fix the length before seed-hunting** — [pytraveler/YuE2-ComfyUI](https://github.com/pytraveler/YuE2-ComfyUI)
- yue2.cpp is the opposite: "A seed selects a song but does not guarantee a repeat. Batching changes kernel shapes, so output can differ. Exact re-creation requires the saved `semantic.npy` and `latent.npy`" — [engival/yue2.cpp](https://github.com/engival/yue2.cpp)
- Cross-version seeds are not portable: in pytraveler's pack a seed from v0.8 "gives the same score and performance, but the sound differs by 20 to 40 dB below the song" — [pytraveler/YuE2-ComfyUI](https://github.com/pytraveler/YuE2-ComfyUI)
- pytraveler also reports binary llama.cpp vs. the Python wheel "produced different songs from the same prompt" (affects the lyric-writer stage) — [pytraveler/YuE2-ComfyUI](https://github.com/pytraveler/YuE2-ComfyUI)

**Official anti-patterns (what *not* to do when it breaks)**
- SKILL.md: on OOM, "don't silently shorten the song or lower inference settings" — free allocations or use suitable hardware, and report changes. Also: "A successful run or playable file doesn't establish musical quality. Evaluate by listening." And: old acoustic latents can be re-decoded but "can't carry musical or lyric edits" — regenerate after changing style, lyrics or ABC. If `abc` is null, the edit is discarded. CLI `--resume` "only verifies a completed result; it doesn't continue interrupted generation" — [YuE2 SKILL.md](https://github.com/multimodal-art-projection/YuE/blob/main/skills/yue2-music/SKILL.md)

### Inferences
- Because the context budget is shared between style text, lyrics and the ABC plan at ~25 semantic tokens/second, "abrupt ending" and "shorter than requested song" are usually the *same* bug seen from two sides. The diagnostic that distinguishes them is which console message appeared (budget reduced vs. budget ended before end token), not the audio.
- "Try another seed" is sound advice only where the pipeline is seed-deterministic (pytraveler's pack); on yue2.cpp and with `--parallel > 1` a seed is a lottery ticket, not an address. Advice from one runtime should not be ported to the other.
- Most cover-specific vocal defects documented so far originate **upstream of YuE2** (SheetSage2 note splitting, Whisper hallucination/looping, tempo markings in the composite score), so debugging should start by inspecting the ABC and the lyric blocks, which matches the official instruction to "correct missed notes, meter, or key before blaming YuE2."
- The absence of per-section vocal assignment (#216) plus "same female voice in every generation" (#21) suggests voice control is the weakest axis of the model as of Oct–Nov 2026, and is not fixable by prompting.

### Gaps
- No source I found documents "noise bursts" as a named YuE2 failure mode. The nearest quantified artifact is yue2.cpp's fp16-staged VAE decode measuring "about 58.5 dB from the exact F32 one (about 40 dB at the worst burst)", with the maintainer stating a listening test could not separate them — [engival/yue2.cpp](https://github.com/engival/yue2.cpp). That is a precision figure, not a reported defect.
- No reliable Reddit thread surfaced. Searches for Reddit YuE2 discussion returned only YuE v1 material; I found **no verifiable r/LocalLLaMA, r/comfyui or r/StableDiffusion thread about YuE2** and so have not cited any.
- HF discussion replies were not readable through the fetch tool (only thread titles rendered), so the answers to #10 (rock), #21 (same voice), #30 (Arabic) and #1 (instrumental-only) are unknown.
- Issue #211's comment thread did not render; whether maintainers eventually posted prompting advice there is unverified.

---

## Q2. ComfyUI YuE2 nodes: workflows, quantizations, VRAM, prompting docs

### Takeaway
Two distinct ComfyUI paths exist: the **official Comfy-Org packaging** (a two-template, int8-checkpoint setup documented at docs.comfy.org, requiring ComfyUI ≥ v0.36.0) and **pytraveler/YuE2-ComfyUI**, a far larger third-party pack with 12 templates, int8/full builds, explicit low-VRAM modes down to ~3.1 GiB, and unusually thorough measured documentation. A third, jplenio's MiniMax toolkit, adds a "YuE2 Cover" option.

### Cited findings

**Official Comfy-Org packaging**
- Model files: YuE2 checkpoint `yue2_3b_int8_convrot.safetensors` → `ComfyUI/models/checkpoints/`; audio encoder `sheetsage2_bf16.safetensors` → `ComfyUI/models/audio_encoders/` (cover workflow only). The docs list **only** the int8 YuE2 checkpoint and the bf16 SheetSage2 encoder — no bf16/fp8/GGUF YuE2 is mentioned — [ComfyUI YuE2 tutorial](https://docs.comfy.org/tutorials/audio/yue2/yue2)
- Two templates: **Text to Music** and **YuE2: Music Cover** (Template Library). Cover steps: load reference song in `LoadAudio` (sample `yue2_reference_song.flac`), describe new style, enter lyrics, queue — [ComfyUI YuE2 tutorial](https://docs.comfy.org/tutorials/audio/yue2/yue2)
- Pipeline: reference audio → SheetSage2 transcription → melody ABC score → YuE2 generates from score + style + lyrics. **The reference audio is never fed to YuE2 directly** — [ComfyUI YuE2 tutorial](https://docs.comfy.org/tutorials/audio/yue2/yue2)
- Key settings: `Mode` — `full` plans melody and chords, `melody` plans melody only, empty `abc` input disables planning. `Max Duration` up to **900 s** (Text-to-Music template uses 120; Music Cover uses the node default 360). `cfg_scale` range 0–100, default 1.0; "1.0 matches the ABC workflow", 1.01 matches the earlier default for runs without planning — [ComfyUI YuE2 tutorial](https://docs.comfy.org/tutorials/audio/yue2/yue2)
- Prompting doc: style should carry genre, vocal type, language, tempo, instruments, mood; "Keep musical instructions in Style, not in the lyrics"; lyrics should contain "only words meant to be sung"; section tags `[Verse]`, `[Chorus]`, `[Bridge]`, `[Outro]`. For covers: new lyrics should stay "reasonably close to the original phrasing and syllable count" — [ComfyUI YuE2 tutorial](https://docs.comfy.org/tutorials/audio/yue2/yue2)
- Requires **ComfyUI v0.36.0 or later**; **not available on Comfy Cloud** — local installs only. The official docs give **no VRAM figures and no generation times** — [ComfyUI YuE2 tutorial](https://docs.comfy.org/tutorials/audio/yue2/yue2)

**pytraveler/YuE2-ComfyUI (12 templates)**
- Templates: (1) song from one line, (2) style + lyrics, (3) longer song, (4) score-first editing, (5) four takes on one song, (6) one take decoded two ways, (7) **Sing a MIDI file**, (8) **Cover a song**, (9) a cappella, (10) song with LoRA, (11) editing a song, (12) instrumental. Templates 4–6 expose individual stages under `YuE2/Advanced` — [pytraveler/YuE2-ComfyUI](https://github.com/pytraveler/YuE2-ComfyUI)
- Template 7 (MIDI) needs only the YuE2 weights. Template 8 (Cover) additionally needs SheetSage2 (**1.29 GB**), Qwen3-ASR (**3.8 GB**), Whisper (**1.62 GB**) and a **2.55 GB** writer model — [pytraveler/YuE2-ComfyUI](https://github.com/pytraveler/YuE2-ComfyUI)
- Quantization: full model **7.26 GB** (one file or three); **INT8 build 3.69 GB**; **no fp8 mentioned**; a `quantization` option is read by the run nodes — [pytraveler/YuE2-ComfyUI](https://github.com/pytraveler/YuE2-ComfyUI)
- Measured VRAM — YuE2 Generate Song: "~4.4 GiB" (40 s song) / "~4.5 GiB" (4-minute song) with half the model on the card; "~3.1 GiB" either way with `low_vram`; "about 10 GiB" with the whole model resident. Transcribe peaks 1.9 GiB, or 5.5 GiB while recognising words in a 4-minute song (3.5 GiB with `low_vram`); Whisper peaks 1.7 GiB; vocal separation peaks 2.5 GiB; Edit Track peaks no higher than singing the song did — [pytraveler/YuE2-ComfyUI](https://github.com/pytraveler/YuE2-ComfyUI)
- Hardware notes: RTX 30-series (Ampere) or newer recommended; RTX 20 / GTX 16 have no BF16 so the last stage runs FP16 there, and `fast`/`flash` attention backends do not run; **CPU works at "roughly an hour per song"** — [pytraveler/YuE2-ComfyUI](https://github.com/pytraveler/YuE2-ComfyUI)
- Low-VRAM tips: enable `low_vram`; use `offload` so only the half of the model each stage needs is resident; leave `keep_model_loaded` off; Unload Models releases it — [pytraveler/YuE2-ComfyUI](https://github.com/pytraveler/YuE2-ComfyUI)
- Prompting/lyrics docs (unusually specific): style decides genre, voice, instruments; lyrics "decide what is sung, not how." Section tag UI: clicking cycles Verse → Pre-Chorus → Chorus → Bridge → Outro → Intro; right-click lists all ten. Piano-roll feedback: a lyric line is **white when its syllables match its notes, amber when they do not** — amber means "look here", not "wrong". For MIDI with no section names, lyrics are laid along the tune by phrase; `without_sections` controls whether section comments are kept. Karaoke files: "a paragraph sung twice is taken as the chorus" — [pytraveler/YuE2-ComfyUI](https://github.com/pytraveler/YuE2-ComfyUI)
- Measured lyric-placement quality: a Pirates of the Caribbean MIDI theme scored a **median word error rate of 0.50** when words were laid along it — [pytraveler/YuE2-ComfyUI](https://github.com/pytraveler/YuE2-ComfyUI)
- Environment variables: `YUE2_MODELS_ROOT`, `YUE2_OLLAMA_MODELS`, `YUE2_LLAMA_BIN`, `HF_HUB_CACHE`/`HF_HOME`, `YUE2_CONSOLE_PROGRESS`, `YUE2_ALLOW_REMOTE_EDITS=1`, and `AIOHTTP_NOSENDFILE=1` as a **Windows workaround for ComfyUI file transfers stalling during audio playback** — [pytraveler/YuE2-ComfyUI](https://github.com/pytraveler/YuE2-ComfyUI)
- Install gotcha: "a restart is required after installing or updating the pack, because Python caches imports" — [pytraveler/YuE2-ComfyUI](https://github.com/pytraveler/YuE2-ComfyUI)
- Licensing in the pack: code Apache-2.0 (including vendored SheetSage2, Qwen3-ASR, Qwen3-ForcedAligner, Whisper, Mel-Band RoFormer implementations); YuE2 and SheetSage2 **weights CC BY-NC 4.0**; writer model / Qwen3-ASR / Qwen3-ForcedAligner Apache-2.0; Whisper and the voice separator MIT; the Mothersuperior instrumental adapter CC BY-NC 4.0 — [pytraveler/YuE2-ComfyUI](https://github.com/pytraveler/YuE2-ComfyUI)

**Cover prompting advice from a workflow host (third-party, treat as practice not official)**
- RunComfy recommends **melody-only ABC** for tighter alignment with the original tune, leaving harmony and arrangement to the style prompt; its style-prompt checklist is language, genre, vocalist type, tempo feel, key instruments, mood, production notes; if transcription misses notes in dense sections, regenerate from a cleaner verse or chorus — [RunComfy YuE2 Music Cover](https://www.runcomfy.com/comfyui-workflows/yue2-music-cover-in-comfyui)
- Third-party guide notes the audio-encoder file must go in `models/audio_encoders` and is used only by the cover section — [pommedeterre.ru](https://pommedeterre.ru/en/journal/yue2-local-music-generation-comfyui/)

**Third ComfyUI route**
- jplenio's ComfyUI-MiniMax-Music-Production-Toolkit adds a "YuE2 Cover" option: select it, upload source audio, describe the new arrangement; its prompt includes the source filename and the ABC transcription — [jplenio toolkit](https://github.com/jplenio/ComfyUI-MiniMax-Music-Production-Toolkit)
- jplenio also announced "Plenio 1.0 ComfyUI song studio, including covers and mastering" on HF (~15 days before 2026-11-01) — [HF discussions](https://huggingface.co/m-a-p/YuE2-3B/discussions)

### Inferences
- The official packaging and pytraveler's pack disagree about `cfg_scale` defaults only in presentation: both land on 1.0 with planning and 1.01 without, which matches the HF model card's "Semantic CFG defaults: 1.0 for full and melody, 1.01 for off."
- For an 8–12 GB card, pytraveler's pack is the practical choice: it is the only ComfyUI route that publishes per-stage measured VRAM and ships `low_vram` + `offload` switches. The official int8 template has no documented memory story at all.
- The cover-model-zoo cost is easy to underestimate: template 8 pulls ~9.3 GB of auxiliary models (SheetSage2 + Qwen3-ASR + Whisper + writer) on top of the 3.69–7.26 GB YuE2 build. Disk, not VRAM, is the first wall.
- The amber/white syllable-vs-note indicator in the piano roll is the single most actionable cover QA tool documented anywhere, because it surfaces the exact mismatch class that produces drift and doubled syllables before generation starts.

### Gaps
- No bf16 YuE2 checkpoint is offered by either ComfyUI route. A community bf16 repack exists ([Audante/YuE2-3B-bf16](https://huggingface.co/Audante/YuE2-3B-bf16)) but I did not verify its provenance or any usage reports, so I would not rely on it.
- I found no Comfy-Org/ComfyUI pull request text mentioning YuE2; the official tutorial page was the only first-party ComfyUI source that surfaced.
- Reported real-world VRAM for the *official* int8 template is undocumented; the numbers above are pytraveler's pack, not Comfy-Org's.

---

## Q3. Known issues in the official repo and in yue2.cpp

### Takeaway
The official repo had roughly 33 open issues at fetch time, clustered around low-VRAM/quantization paths, instrumental leakage, time-signature control, SheetSage2 rhythm limits and MPS corruption. yue2.cpp is a single-maintainer, single-machine-tested project whose README is unusually candid: the maintainer states the code was written by Claude and not closely reviewed, and documents a long list of mutually exclusive feature combinations.

### Cited findings

**Official repo (multimodal-art-projection/YuE), ~33 open issues**
- #262 (Oct 20 2026): "CUDA graph refused on the FP8 AR path" — a patch reportedly speeding up composing on an **8 GB GPU** — [YuE issues](https://github.com/multimodal-art-projection/YuE/issues)
- #261 (Oct 20 2026): community `yue2-cover` voice-prefix cover project (details in Q1) — [#261](https://github.com/multimodal-art-projection/YuE/issues/261)
- #268 (Oct 21 2026): "MPS: torch 2.10 corrupts decode attention"
- #258 (Oct 16 2026): "Unable to reliably create music with set time signatures"
- #216 (Oct 5 2026): request for per-section vocal control in lyric tags
- #208 (Sep 28 2026): instrumental generation still produces human voices
- #193 (Sep 17 2026): "Low-VRAM Symbolic Best-of-N (Bo4/Bo8) Score Ranking Loop for YuE2"
- #183 (Sep 15 2026): "SheetSage2's rhythm grid cannot encode an in-beat tuplet"
- #264: feature-suggestions thread — all via [YuE issues](https://github.com/multimodal-art-projection/YuE/issues)
- **No open issue on page 1 of 2 matched** tempo drift, pronunciation, repeated sections, abrupt endings, silence, noise, long songs, or lyric alignment as a titled topic — [YuE issues](https://github.com/multimodal-art-projection/YuE/issues)

**Official hard limits (SKILL.md, first-party)**
- "No audio-reference input, phoneme-alignment argument, or local inpainting."
- "Public MERT feature tensors can't be fed to YuE2 as codec tokens."
- `cot="melody"` doesn't remove chord symbols automatically.
- `--resume` only verifies a completed result.
- Covers "condition on the melody symbolically. They don't preserve the source singer's identity or waveform."
- Official cover recipe: transcribe with SheetSage2, select the melody voice, **correct missed notes/meter/key before blaming YuE2**, export chord-free ABC keeping melodic voices and their rests, render with `cot="melody"`; use full transcription + `cot="full"` to keep original harmony. Section structure is set purely through lyric section tags — all [YuE2 SKILL.md](https://github.com/multimodal-art-projection/YuE/blob/main/skills/yue2-music/SKILL.md)
- Official baseline: one request at a time, BF16-capable NVIDIA GPU with 24 GB VRAM, default settings — [YuE2 SKILL.md](https://github.com/multimodal-art-projection/YuE/blob/main/skills/yue2-music/SKILL.md)
- Model card: Linux, Python 3.10+, **24 GB NVIDIA GPU with BF16**, 24 GB host RAM; max-context testing peaked at **14.08 GiB** host RAM; **measured ~11 GiB VRAM peak on an RTX 4090** across the three CoT modes; "One song at a time" for the HF package, concurrent serving needs a separate vLLM runtime on an H800 — [m-a-p/YuE2-3B](https://huggingface.co/m-a-p/YuE2-3B)
- Model card recommendations: `cot="melody"` for covers ("For covers, we recommend melody-only mode"); `cfg_scale=1.2` suggested for stronger text guidance; ABC sampling uses no CFG; `YuE2-Vae` by default, `YuE2-Vae-legacy` only when reproducing the paper's benchmarks; the quick start includes concrete seeds (e.g. **831001** for a cover example) — [m-a-p/YuE2-3B](https://huggingface.co/m-a-p/YuE2-3B)

**yue2.cpp (engival) — self-declared status and limits**
- Architecture: AR (libllama) → NAR flow matching → Oobleck VAE → 24-bit FLAC; single C++ binary, **no Python or PyTorch at runtime**; ggml/Vulkan; aimed at AMD and Intel GPUs "where the ROCm reference path is slow or crashes" — [engival/yue2.cpp](https://github.com/engival/yue2.cpp)
- Maintainer's own warning: "the code was written by Claude and not closely reviewed… treat it as unreviewed software: use at your own risk." Tested on **one machine only** (Slackware64-current, RX 7900 XTX/RADV and Intel Arc Pro B70/ANV). **NVIDIA, Windows, macOS untested** — [engival/yue2.cpp](https://github.com/engival/yue2.cpp)
- First-run cost: "The first Vulkan run spends ~16 min compiling RADV pipelines; later runs start in under a second" — [engival/yue2.cpp](https://github.com/engival/yue2.cpp)
- Release notes: v0.1.0 first binary release; **v0.1.1 fixed a Windows failure at the NAR stage where the loader used a 32-bit seek, so tensors past 2 GiB could not be read** — [v0.1.1 release](https://github.com/engival/yue2.cpp/releases/tag/v0.1.1)
- Weights must be downloaded separately from HF; the first run converts them to GGUF next to the binary (one-time CPU step, ~0.3 GB RSS, ~35 s) — [engival/yue2.cpp](https://github.com/engival/yue2.cpp)
- Mutually exclusive features (the main source of "it refuses my request"): guidance needs `--parallel 1`, does not combine with `"abc_template"`; `--draft` (speculative decoding) refuses guided requests, `semantic_keep`, `handover`, `--greedy`, and `--parallel > 1`; `song` and `batch` refuse `--vk-f16-matmul`; `--draft-k` above 2 "loses on both cards" — [engival/yue2.cpp](https://github.com/engival/yue2.cpp)
- Counter-intuitive behaviours documented: `--nar-f32` switches the whole process including the AR to exact pipelines, so it "yields a different song," not a cleaner render of the same one; changing tags mid-stream alone "does nothing audible" after about 3 s of audio — amplifying the push is what works — [engival/yue2.cpp](https://github.com/engival/yue2.cpp)
- Parameters and ranges: `--steps` = NAR ODE steps, **default 16 while "the reference uses 32"**; `cfg_scale` applies constant weight `c-1` on one negative branch (`cot:"off"` defaults to 1.01; 1.0 gives a plain single-sequence decode); `cfg_score` 0 < c ≤ 20 and **requires `"negative_lyrics": true`**; `score_tempo` 20–300 written as `Q:1/4=t`; guidance **25 frames = 1 s**; `handover.seconds` default 5, range 0.2–30 (`"seconds": 1` on a section boundary gives a hard cut); `sections.lead_frames` default 35, range 0–250; `--parallel` default 4; `--draft-k` default 2; `--draft-lambda` default 1 (exact); `--opus-bitrate` 16–510 kbps default 160; `--nar-lora` strength default 1.0; seed integer in [0, 2^63) — [engival/yue2.cpp](https://github.com/engival/yue2.cpp)
- A matching **EAGLE-3 draft head** exists for speculative decoding with a modest **~1.1×** gain on the semantic phase with exact sampling, on an experimental branch not merged to master — [engival/YuE2-3B-EAGLE3-draft-GGUF](https://huggingface.co/engival/YuE2-3B-EAGLE3-draft-GGUF), [yue2-eagle3-train](https://github.com/engival/yue2-eagle3-train)
- yue2.cpp has also been reported as featured in an `awesome-YuE` list (issue #1) — [yue2.cpp issue #1](https://github.com/engival/yue2.cpp/issues/1)
- An `audio.cpp` ecosystem exists alongside it; engival contributed a PR to export the semantic token stream as a result artifact — [audio.cpp PR #635](https://github.com/0xShug0/audio.cpp/pull/635). Separately, LocalAI's audio-cpp backend had an open bug where YuE2 requests fail with "Yue2 requires non-empty style", with the reporter not having confirmed a fix — [LocalAI issue #12695](https://github.com/mudler/LocalAI/issues/12695)

**yue2.cpp cover / re-skin recipes (the most detailed local cover documentation found)**
- **Re-skin:** render with `--artifacts DIR`, then point a new request's `"abc_file"` at `DIR/score.abc`. Reported result: the re-skinned song came out **"within 0.3 %"** of the original's length and took **~25 % less time** because the score phase is skipped. Crucial caveat: **"The NAR ignores a changed style text, so the style change has to come through the score"** — [engival/yue2.cpp](https://github.com/engival/yue2.cpp)
- Negative prompting: `"cfg_scale": 3` with `"negative_style"`, plus `"negative_lyrics": true` "so the difference is only in the tags" — [engival/yue2.cpp](https://github.com/engival/yue2.cpp)
- Partial score: `"abc_template"` with `%%yue2-gen` holes; `%%yue2-primer-begin`/`-end` feeds context then drops it; `%%yue2-continue` as the last line writes the rest freely — [engival/yue2.cpp](https://github.com/engival/yue2.cpp)
- Mid-song band change: `guidance` entries, starting points band change `previous [[0, 5]]`, blank `[[0, 2]]`, starting **about 35 frames before the bar line** — [engival/yue2.cpp](https://github.com/engival/yue2.cpp)
- `semantic_keep` (keep an earlier start) exists but "fresh guided takes often cut cleaner" per the README's own warning — [engival/yue2.cpp](https://github.com/engival/yue2.cpp)
- Section-based styles via `sections` by label and `nth`, with the note "Match the voice tag to the register the score actually writes." Genre change between takes via `handover`, rendering one full take per style from the same score — [engival/yue2.cpp](https://github.com/engival/yue2.cpp)
- Opus output is lossy — "use it only for listening or uploading. FLAC remains the exact path" — [engival/yue2.cpp](https://github.com/engival/yue2.cpp)

### Inferences
- The two most load-bearing cover facts in the whole corpus are first-party and agree: covers are **symbolic-only** (SKILL.md: no audio reference, no voice preservation) and in yue2.cpp **the NAR ignores changed style text on a re-skin**. Together they mean a "cover" in YuE2 is "regenerate from a transcribed score," and any workflow promising timbre transfer is either upstream tooling (Ornn8's forced semantic prefix) or marketing.
- yue2.cpp's `--steps` default of 16 against a reference of 32 is a silent quality knob: a user comparing yue2.cpp output to the PyTorch reference and hearing it as worse may simply be running half the ODE steps.
- Issue #261's approach (forcing a singer's semantic tokens into history via a community real-audio tokenizer head) is the community's answer to the missing audio-reference input, and its own author asks for an official route — i.e. voice-preserving covers remain unsupported, not merely undocumented.

### Gaps
- Issue comment threads on GitHub did not render for unauthenticated fetches, so for #211, #261, #262, #268 I have the opening posts and (for #261) the body detail, but cannot confirm whether maintainers responded or whether patches were merged.
- yue2.cpp's issue tracker showed one open issue with no readable details on the repo page.
- Only page 1 of 2 of the official issue list was readable; older open issues may contain additional failure modes.

---

## Q4. Benchmarks and memory on consumer GPUs (8–12 GB class, incl. AMD)

### Takeaway
Credible measured numbers cluster around 4.4–11 GiB VRAM depending on residency strategy, with real-time-ish throughput on recent NVIDIA and surprisingly competitive Vulkan numbers on AMD via yue2.cpp. The single most important finding for AMD owners: yue2.cpp's Vulkan VAE path is reported ~26× faster than the ROCm/torch reference on the same RX 7900 XTX, and the ROCm reference occasionally crashes the GPU.

### Cited findings

**NVIDIA**
- Official model card: **~11 GiB VRAM peak on an RTX 4090** across the three CoT modes; stated requirement 24 GB BF16 NVIDIA GPU + 24 GB host RAM; max-context host RAM peak 14.08 GiB — [m-a-p/YuE2-3B](https://huggingface.co/m-a-p/YuE2-3B)
- pytraveler's pack: a **75-second song in 40.2 s on an RTX 5090**; transcription 1.1–10.4 s/song; Whisper second hearing 10–17 s/run; vocal separation ~7 s for a 3-minute song; MIDI reading 3–140 ms; writer stage 1–6 s/song with Qwen3.5-4B-Q4_K_M (writer throughput at 8192-token context: 146 tok/s for the 4B, 42 for Qwen3.6-27B, 215 for 26B-A4B Q6) — [pytraveler/YuE2-ComfyUI](https://github.com/pytraveler/YuE2-ComfyUI)
- HF discussion #3 (audio-cpp, ~2 months ago): Q8 GGUFs, **under 9 GB VRAM**, and a ~3m40s song in about **60 seconds on an RTX 5090** — [HF discussions](https://huggingface.co/m-a-p/YuE2-3B/discussions)
- Ornn8's cover pipeline: a **228 s song in about 230 s on one RTX 3090, 8.5 GB peak** — i.e. roughly real-time on a 24 GB consumer card, inside a 12 GB-class memory envelope — [YuE issue #261](https://github.com/multimodal-art-projection/YuE/issues/261)
- HF discussion #22 (nerualdreming, ~1 month ago): an open-source Windows desktop app described as low-VRAM; a separate third-party app devlog claims YuE2 running on **8 GB of VRAM** — [HF discussions](https://huggingface.co/m-a-p/YuE2-3B/discussions), [Song Creator Pro devlog](https://mortartribe.itch.io/song-creator-pro/devlog/1672037/version-164-update-yue2-running-on-8gb-of-vram-with-commercial-rights)
- A macOS-targeted "YuE2 Studio" project and a Japanese writeup both advertise a **6 GB+ VRAM** floor — vendor claims, unverified — [xuyinuox-ui/YuE2-Studio](https://github.com/xuyinuox-ui/YuE2-Studio), [note.com writeup](https://note.com/humble_bobcat51/n/n1b5179532f66?hl=en)

**AMD and Intel via yue2.cpp (Vulkan)** — all from [engival/yue2.cpp](https://github.com/engival/yue2.cpp)
- RX 7900 XTX (Vulkan/RADV): VAE 7.5 s on a 164 s song (1.9 s on a 191 s song); NAR at 32 steps on a 164 s song **52 s with `--flash-attn --vk-f16-matmul`** (29.3 dB) vs **124 s** on the exact path; AR Q8_0 about **200 tokens/s** in both phases; speculative decoding 1.11× on the semantic phase.
- AMD ROCm reference (torch, same card): VAE **~194 s for a 3.4-minute song, with MIOpen occasionally crashing the GPU**; NAR 46 s (bf16); AR **42 tok/s (prefix) and 33 tok/s (semantic)**.
- Intel Arc Pro B70 (Vulkan/ANV): **340 s of audio in 200 s total** (abc 31 s, semantic 84 s, NAR 78 s, VAE 6.8 s). The 7900 XTX is "roughly 1.7×" as fast end to end.
- Weight file sizes: AR Q8_0 = 2,308,448,480 B; NAR F16 = 2,939,691,584 B; VAE F32 = 265,437,856 B.
- Memory model: KV cache **112 KiB per token per sequence**, ≈ **1.5 GiB per slot** at a full song's ~13.8k context; VRAM peak is `max(AR batch, one NAR)`, **not** the sum; NAR arena with `--query-chunk 8192` needs **2.8 GB at N = 4111**, while 512–1024 trades about 10 % speed for about a quarter of that.
- Memory-reduction levers: `--parallel 1`; `--kv-f16` (halves K/V cache); `--query-chunk 512`–`1024`; on AMD `--flash-attn` with `--vk-f16-matmul`.

**pytraveler low-VRAM levers (NVIDIA/ComfyUI)**
- `low_vram` brings generation to **~3.1 GiB** and 4-minute-song transcription to 3.5 GiB; `offload` keeps only the half of the model each stage needs on the card; full residency is "about 10 GiB" — [pytraveler/YuE2-ComfyUI](https://github.com/pytraveler/YuE2-ComfyUI)
- CPU-only fallback: "roughly an hour per song" — [pytraveler/YuE2-ComfyUI](https://github.com/pytraveler/YuE2-ComfyUI)

**Conflicting / unreliable VRAM claims (flagged)**
- Promptus claims the official weights need 24 GB and that "cards like the 3060, 4060 or 4070 cannot run them" — [Promptus](https://www.promptus.ai/blog/run-yue2-locally-hardware-vram-setup). This matches the official *requirement* but is contradicted in practice by Ornn8's 8.5 GB peak and pytraveler's 3.1–4.5 GiB measurements.
- MindStudio claims "about 4.5 GB of VRAM" and Nvidia+AMD support in one article — [MindStudio](https://www.mindstudio.ai/blog/yue2-local-ai-music-install) — and "under 8 GB in local testing" in another, where the test actually ran on a 48 GB card — [MindStudio](https://www.mindstudio.ai/blog/yue2-open-music-generation-model). The 4.5 GB figure coincides suspiciously with pytraveler's published number, suggesting derivation rather than independent measurement.
- A third-party review cites a Zenn test on a Colab L4 at about **9 GB peak** — [Airmore](https://airmore.ai/ai-review/yue2-3b-review).
- ComfyUI Wiki warns YuE2 pins exact PyTorch and Transformers versions, so a standalone install can overwrite packages ComfyUI needs — [ComfyUI Wiki](https://comfyui-wiki.com/en/news/2026-09-11-yue2-3b)

### Inferences
- The gap between the official 24 GB requirement and 3–9 GB measured peaks is explained by residency strategy, not by quantization alone: the reference implementation keeps everything on-device, while int8 + offload + `low_vram` (ComfyUI) or `--parallel 1 --kv-f16 --query-chunk 512` (yue2.cpp) trade latency for footprint. An 8–12 GB card is viable; it is simply not the *supported* configuration.
- yue2.cpp is the strongest documented recommendation for AMD, with the ROCm reference's VAE stage (~194 s and occasional GPU crashes) being the specific pain it removes.
- KV cache dominates at long contexts (~1.5 GiB per parallel slot), so `--parallel 4` alone costs ~6 GiB — the first thing to cut on an 8 GB card, and consistent with the Yue2_Studio 8 GB stall report.
- The ~40 s/75 s (RTX 5090) and ~230 s/228 s (RTX 3090) data points bracket consumer throughput at roughly 0.5–2× real time for the generation stage, before auxiliary ASR/separation stages.

### Gaps
- No benchmark found for YuE2 on a 3060/4060/4070 or any 8–12 GB NVIDIA card from a first-party or clearly-measured community source; the 8 GB claims are app-vendor marketing or a stall report, not timings.
- No ROCm (as opposed to Vulkan) YuE2 benchmark on RDNA3 beyond yue2.cpp's own comparison figures, which come from the competing project's maintainer and are therefore not independent.
- No power/thermal or long-session stability data.

---

## Q5. Licensing in practice (CC BY-NC 4.0 plus "creator permission")

### Takeaway
The official LICENSE on the HF repo is plain CC BY-NC 4.0 covering the **weights** and contains **no** clause about outputs, covers, individual creators, monetization, or a "creator permission" — I checked the raw file. Multiple community and vendor sources nevertheless assert that a 2026-09-16 license update permits individual creators to monetize outputs; I could not corroborate that from any M-A-P source, and official HF threads asking exactly this question sit unanswered. For personal non-commercial use the picture is unambiguous; anything beyond it is unsettled.

### Cited findings

**What the official license actually says**
- "The YuE2-3B, YuE2-Vae and YuE2-Vae-legacy checkpoint weights are licensed under Creative Commons Attribution-NonCommercial 4.0 International"; the grant is "for NonCommercial purposes only" (§2(a)(1)), with "NonCommercial means not primarily intended for or directed towards commercial advantage or monetary compensation." §3(a)(1)(A)(i) requires "identification of the creator(s) of the Licensed Material" when sharing, and the page asks for attribution to YuE2, the model name, and its HF source repository. The license "does not replace separately applicable licenses for code, text tokenization files, evaluation assets or other bundled material." **No clause on output ownership or output use, no creator-permission clause beyond standard CC terms, no "last updated" date** — [m-a-p/YuE2-3B LICENSE](https://huggingface.co/m-a-p/YuE2-3B/raw/main/LICENSE)
- The model card states only "Weights: CC BY-NC 4.0" with a link, carries the `cc-by-nc-4.0` metadata tag, lists third-party licenses in THIRD_PARTY_NOTICES.md, and **contains no creator-permission statement and no license wording about covers** — its cover section is workflow steps only, starting "from an existing recording" — [m-a-p/YuE2-3B](https://huggingface.co/m-a-p/YuE2-3B)
- SKILL.md licenses the skill's own instructions/helpers/templates Apache-2.0 (© 2026 the YuE2 authors), bundled instrumental helpers MIT, and says "Model weights and third-party dependencies keep their own licenses." It has **no statement on commercial use or creator permission** — [YuE2 SKILL.md](https://github.com/multimodal-art-projection/YuE/blob/main/skills/yue2-music/SKILL.md)

**The unanswered official questions**
- HF discussion #27, "Licensing inquiry: commercial use of music generated with YuE2-3B" (VitoCor, ~1 month before 2026-11-01) asks whether CC BY-NC restricts **output** or only the weights and their redistribution/adaptation, across four specific questions (monetizing on YouTube/Facebook/Spotify; selling or licensing to third parties / paid client work; whether a separate commercial license exists; what attribution applies if commercial use is permitted). VitoCor notes neither document "states explicitly" whether the restriction extends to output. Replies: HacksterT "same question..." (29 days ago); emircanerkul "same here" (29 days ago), citing a Qwen-Image-2.1 precedent and saying they cannot use the audio while streaming. **No M-A-P reply appears in the thread** — [HF discussion #27](https://huggingface.co/m-a-p/YuE2-3B/discussions/27)
- The same question is open in discussion #5 ("Commercial use of generated audio outputs", JusterLex, ~2 months ago) and #18 proposes a "threshold-based commercial license" (adm1223). **No official answer visible on the discussions index** — [HF discussions](https://huggingface.co/m-a-p/YuE2-3B/discussions)

**The contested "creator permission" claim**
- A community GitHub repo states that as of a **YuE2 model license update dated 2026-09-16**, individual creators may publish, distribute, sell, license or otherwise monetize outputs, subject to the upstream license's responsible-use conditions — [xzmagic/yue](https://github.com/xzmagic/yue) (via search result summary)
- A Japanese blog describes the same permission and adds that **companies still need a separate commercial license** to use the weights commercially — [note.com guide](https://note.com/sepiablue/n/n0d79de507613?hl=en)
- A Japanese guide separately notes the developer said **personal commercial use is acceptable** — [note.com guide](https://note.com/sepiablue/n/n0d79de507613?hl=en)
- An app vendor states "M-A-P gave us written permission to ship the model in Song Creator" and that users "may release and commercially use the music you generate with it" — a **vendor claim, not published M-A-P license text** — [Song Creator Pro devlog](https://mortartribe.itch.io/song-creator-pro/devlog/1672037/version-164-update-yue2-running-on-8gb-of-vram-with-commercial-rights)
- Contradicting reading: an AI-film studio blog says the CC BY-NC weights mean non-commercial only, and that "a song from YuE2 may not go into a paid film, an ad or a monetized channel" under that license — [aifilms.ai](https://studio.aifilms.ai/blog/yue2-open-source-lyrics-to-song-editable-score)
- Downstream licensing in practice: pytraveler's pack is Apache-2.0 code with CC BY-NC YuE2 **and** SheetSage2 weights, plus a CC BY-NC Mothersuperior instrumental adapter — so the cover pipeline is NC in more than one place — [pytraveler/YuE2-ComfyUI](https://github.com/pytraveler/YuE2-ComfyUI); yue2.cpp is MIT code with CC BY-NC weights, and explicitly states **"GGUFs you create inherit this licence"**, with the EAGLE-3 draft head also CC BY-NC as a derivative of the YuE2 weights and NAR LoRAs carrying their own (so far CC BY-NC) licenses — [engival/yue2.cpp](https://github.com/engival/yue2.cpp)

### Inferences
- For the user's stated scope — personal, non-commercial, local cover/re-skin experiments — CC BY-NC 4.0 is satisfied as long as nothing is published for commercial advantage and, if shared, YuE2 is credited per §3(a)(1)(A)(i). This is the only part of the licensing picture that is actually settled.
- The "2026-09-16 creator permission" is a real claim repeated across at least three independent-looking sources, but every one of them is downstream of M-A-P, and the authoritative LICENSE file I read has no such clause and no revision date. Two readings are possible: the permission lives in a document I did not locate (e.g. a separate MODEL_LICENSE or responsible-use addendum in the GitHub repo rather than the HF LICENSE), or it is a misreading that propagated. The report should present it as **unverified**, not as fact.
- A separate, independent legal issue that none of these licenses address: a cover re-uses someone else's composition and lyrics. The model license has nothing to say about the underlying musical work's copyright, and no source I found raised this. For personal use it is moot; for anything shared it is the binding constraint regardless of the weights' license.
- Because quantized artifacts inherit CC BY-NC (yue2.cpp states this explicitly), redistributing one's own GGUF/int8 conversions is constrained even when the surrounding code is MIT/Apache.

### Gaps
- I did not locate a `MODEL_LICENSE` file in the GitHub repo distinct from the HF `LICENSE`; the claimed 2026-09-16 update text was never seen in primary form. This is the single most important open item for the report writer to resolve before any commercial-use statement is made.
- M-A-P has issued no visible public answer in #5, #18 or #27 as of 2026-11-01. There may be an answer on the project Discord (discord.gg/ssAyWMnMzu), which I could not read.
- No source addresses covers specifically in licensing terms — neither the model license's view of cover output nor any responsible-use clause about imitating a named artist's voice (relevant given Ornn8's singer-reference-library tooling).

---

## Cross-cutting note: source quality

- **First-party / official:** docs.comfy.org YuE2 tutorial, m-a-p/YuE2-3B model card and LICENSE, skills/yue2-music/SKILL.md, the YuE2 paper (arXiv 2609.33757). These are the only sources for the 24 GB baseline, the `cot="melody"` cover recommendation, `cfg_scale=1.2`, and the "no audio reference / no phoneme alignment / no inpainting" limits.
- **High-quality community, measured:** pytraveler/YuE2-ComfyUI README (per-stage VRAM, timings, n-of-n prompting experiments, WER figures) and engival/yue2.cpp README (per-stage Vulkan vs ROCm timings, KV-cache math, exclusive-flag matrix). Both are single-maintainer documents but quantitative and internally consistent; yue2.cpp's maintainer volunteers that the code is unreviewed and tested on one machine.
- **Single anecdotes, valuable but unreplicated:** YuE issue #261 (Ornn8's six documented cover failure modes with fixes — the richest single source on cover pathology, with no maintainer corroboration), issue #211 (style-adherence complaint, two 👎, no reply), Yue2_Studio #22 (one 8 GB stall).
- **Low-reliability SEO blogs:** promptus.ai, mindstudio.ai, airmore.ai, aifilms.ai. These conflict with each other on VRAM (4.5 GB vs 8 GB vs 9 GB vs 24 GB) and on licensing, appear to paraphrase the official card and pytraveler's README, and in one case present a 48 GB-card test as evidence for an under-8 GB claim. I have cited them only where flagged as such.
- **No Reddit evidence:** despite targeted searches, no r/LocalLLaMA, r/comfyui or r/StableDiffusion thread on YuE2 surfaced. Searches for "reddit YuE2" returned YuE v1 material only. The report should not imply Reddit consensus exists.
