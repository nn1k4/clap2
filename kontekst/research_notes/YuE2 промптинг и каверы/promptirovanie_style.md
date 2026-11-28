# YuE2 (m-a-p/YuE2-3B): prompting the `style` field and sampling parameters

**Scope note / source tiers used throughout:**
- **[OFFICIAL]** = m-a-p/YuE2-3B model card, `multimodal-art-projection/YuE` repo (incl. `skills/yue2-music/`), YuE2 / SheetSage2 papers.
- **[3P-RUNTIME]** = `engival/yue2.cpp`, an independent ggml/Vulkan reimplementation. Its *descriptions of reference behaviour* are reverse-engineered from the official PyTorch code and are backed by numeric acceptance tests against it; its *own extra request fields* (`negative_style`, `negative_lyrics`, `cfg_score`, `score_tempo`, `guidance`, `sections`, `handover`, `abc_template`, `semantic_keep`, `base_take`) **do not exist in the official API**. Its README explicitly states the code "was written entirely by Claude ... directed by a human who ... did not closely review the source" and to "treat it as unreviewed software" — [yue2.cpp README](https://github.com/engival/yue2.cpp/blob/master/README.md).
- **[COMMUNITY]** = third-party guides/issues, not official.

---

## How is the `style` field structured? (tag-list vs prose, length, contents, real examples)

### Takeaway
`style` is a single free-text string — in all official examples a **short comma-separated descriptor stack**, not a fixed tag vocabulary and not a prose caption. The official skill prescribes its contents exactly: "Put genre, instruments, vocal character, language and intended tempo in `style`". There is no documented character limit; the WildSongBench prompt set has a median of 17 words.

### Cited Findings
- Official skill instruction, verbatim: "Start with [assets/prompt.json](assets/prompt.json), an original example. Put genre, instruments, vocal character, language and intended tempo in `style`; put section tags and actual words in `lyrics`. Keep implementation notes out of lyrics." — [YuE/skills/yue2-music/SKILL.md](https://github.com/multimodal-art-projection/YuE/blob/main/skills/yue2-music/SKILL.md)
- The request accepts `style` and also `tags` as an alias: "YuE2's song request accepts `style`, `lyrics`, `cot`, `seed`, `abc`, `cfg_scale` and `id`. `tags` is an alias for `style`; the two must agree if both are supplied." — [generation-and-covers.md](https://github.com/multimodal-art-projection/YuE/blob/main/skills/yue2-music/references/generation-and-covers.md)
- **Official example 1** — `examples/tonight-awake.json` (the Mandarin funk / nu-disco demo, 3:24), exact `style` string: `"City Pop, upbeat, danceable, groovy bass, electric guitar, synth, energetic, joyful, neon city night"`, with `"cot": "full"`, `"seed": 12300`. Note the lyrics are Chinese while the style is entirely English. — [m-a-p/YuE2-3B examples/tonight-awake.json](https://huggingface.co/m-a-p/YuE2-3B/raw/main/examples/tonight-awake.json)
- **Official example 2** — the skill's `assets/prompt.json`: `"style": "English, warm piano pop, expressive female voice, acoustic piano, rounded bass and light drums, lyrical memorable melody, unhurried phrasing, 88 BPM"`, `"id": "city_lights"`, `"cot": "full"`, `"seed": 831001`. — [YuE/skills/yue2-music/assets/prompt.json](https://github.com/multimodal-art-projection/YuE/blob/main/skills/yue2-music/assets/prompt.json)
- **Official example 3** — the model card's cover example: `style="Jazz-funk, warm lead vocal, Rhodes piano, electric bass, tight drums"` with `cot="melody"`, `seed=831001`. — [m-a-p/YuE2-3B model card](https://huggingface.co/m-a-p/YuE2-3B)
- **Official example 4** — the model card's "edited style" for a reharmonization: `edited_style = ("Jazz, expressive lead vocal, piano, tenor saxophone, upright bass, " "brushed drums, no guitar, spacious modern harmony")`. Note the **negative-by-wording** trick `no guitar` inside the positive style. — [m-a-p/YuE2-3B model card](https://huggingface.co/m-a-p/YuE2-3B)
- **Official example 5** — the skill reference's two matched styles (same song, two arrangements):
  - `"English, warm female vocal, contemporary pop, 96 BPM, piano, rounded electric bass, restrained drums, clear diction"`
  - `"English, intimate female jazz vocal, relaxed 88 BPM, piano, tenor saxophone, upright bass, brushed drums, no guitar, spacious modern harmony, natural English phrasing"`
  — [generation-and-covers.md](https://github.com/multimodal-art-projection/YuE/blob/main/skills/yue2-music/references/generation-and-covers.md)
- **Official example 6** — instrumental style from the bundled instrumental workflow CLI: `--style "Instrumental, warm solo piano, lyrical and gentle, no vocals"`. — [instrumental/SKILL.md](https://github.com/multimodal-art-projection/YuE/blob/main/skills/yue2-music/instrumental/SKILL.md)
- **[3P-RUNTIME] example styles** used in yue2.cpp docs: `"slow dream pop, reverb guitar, brushed drums, breathy female vocal"`; `"orchestral rock, distorted guitars, gravelly male vocal"`; `"brass band, snare rolls, bright trumpet lead"`; `"uptempo ska, offbeat guitar, horn section, bright tenor vocal"`. — [yue2.cpp README](https://github.com/engival/yue2.cpp/blob/master/README.md)
- **How the style is actually wrapped into the prompt** (reverse-engineered from `protocol.py` / `SongRequest.text()`): `text = INSTRUCTIONS[cot] + "\n[Tags]\n" + style + "\n[Lyrics]\n" + lyrics + "\n"`, then `prefix_abc = [EOD] + tokenize(NFC(text)) + [ABC_START]`. Constants: `EOD 151643, ABC_START 151847, ABC_END 151848, MUSIC_START 151851`. — [yue2.cpp SPEC_AR.md](https://github.com/engival/yue2.cpp/blob/master/SPEC_AR.md)
- **Length statistics of the official benchmark prompts** (from the WildSongBench manifest, reported in a third-party issue): the 192 styles have "a median of 17 words, p75 of 30, p90 of 74, and 179/192 use commas." — [codenamegary/yuekbox issue #33](https://github.com/codenamegary/yuekbox/issues/33)
- **[COMMUNITY]** On bracket tags: "Per-dimension bracket tags (`[Genre]`, `[Vocals]`, `[Tempo]`) are **not** a YuE2 convention" and "appear in none of the docs or examples. That is a Suno habit." Square brackets "belong to that framing [the native `[Tags]`/`[Lyrics]` markers] and to lyric section tags, nothing else." — [yuekbox issue #33](https://github.com/codenamegary/yuekbox/issues/33)
- **[COMMUNITY]** Recommended shape: "a natural, comma-separated description rather than prose sentences," e.g. `"Jazz-funk, warm lead vocal, Rhodes piano, electric bass, tight drums, upbeat"`; and "put the most important words first, because they receive the most weight." Five ingredients: genre, instruments, mood, vocal gender, vocal tone — "You don't need to include all five every time, but the more of them you cover, the more predictable the result tends to be." — [dav.one YuE2 guide](https://dav.one/how-to-generate-music-with-yue2/)
- **[COMMUNITY]** A third-party browser UI's house ordering: "language first, then genre, voice, instruments, mood and production, ending with meter and tempo ... they end with the time signature and tempo, such as `4/4, 96 BPM`." No character limit is given; the only practical limit is that style + lyrics share the context/duration budget: "Too long for this duration: shorten the lyrics or style, pick a shorter clip, or turn off Plan melody." — [chunks.md YuE2 prompt guide](https://chunks.md/yue2-prompt-guide)
- **Do not put the instruction in the style**: "These modes select different native instructions. **Do not paste your own replacement instruction into the style prompt.**" — [generation-and-covers.md](https://github.com/multimodal-art-projection/YuE/blob/main/skills/yue2-music/references/generation-and-covers.md)
- Context budget: "The standard preset uses BF16 AR/NAR, FP32 VAE, 32 midpoint synthesis steps and **context 24576**." Style, lyrics and ABC all live in that one context. — [generation-and-covers.md](https://github.com/multimodal-art-projection/YuE/blob/main/skills/yue2-music/references/generation-and-covers.md)

### Inferences
- The style is a plain prefix string with no parser: there is **no tag vocabulary, no delimiter semantics and no field structure**. Commas are a human convention that happens to match the training distribution; nothing enforces them.
- Because style, lyrics and (if supplied) ABC share one 24576-token context, a very long style measurably eats song length. Staying near the official distribution (~15–30 words) is the low-risk choice; the p90 of 74 words shows long briefs are in-distribution but uncommon.
- Negation inside `style` as plain English (`no guitar`, `no vocals`) is an official pattern and appears to be the only negation available in the official API.

### Gaps
- No official statement of a maximum `style` length in characters or tokens.
- No official ablation on word order within `style` (the "most important words first" claim is community opinion only).
- I found no official, published list of recognised style descriptors for YuE2 (unlike YuE v1's `top_200_tags.json`).

---

## Does naming tempo (BPM) or key in `style` actually influence output? What is the documented way to control tempo/key?

### Takeaway
The official docs **do** put BPM in `style` (e.g. `96 BPM`, `relaxed 88 BPM`) but only as a *description that must be consistent with the score* — the authoritative tempo and key live in the ABC header (`Q:1/4=...`, `K:...`, `M:...`). The documentation is explicit: "There is no request field for ... `bpm`" and "Put tempo and meter in the ABC and describe them consistently in the style." This is fully consistent with your local measurement that "D-flat major, 57 BPM" in `style` produced C major / 120 BPM in the generated score — i.e. `style` text is soft conditioning on the planner, not a constraint.

### Cited Findings
- **The key quote [OFFICIAL]**: "There is no request field for `reference_audio`, `phonemes`, `bpm`, `negative_prompt`, an edit interval or a reference singer. **Put tempo and meter in the ABC and describe them consistently in the style.** Keep pronunciation and note-alignment instructions in validation sidecars; they are not hard conditioning inputs." — [generation-and-covers.md](https://github.com/multimodal-art-projection/YuE/blob/main/skills/yue2-music/references/generation-and-covers.md)
- Official workflow table routes tempo changes through the **score**, not the style: "Change harmony, instruments, **tempo**, structure, or lyrics → Copy full plan → edit ABC/text → regenerate". The ABC comparison tool needs an explicit opt-in for tempo edits: "Add `--allow-tempo-change` for intentional tempo changes." — [skills/yue2-music/SKILL.md](https://github.com/multimodal-art-projection/YuE/blob/main/skills/yue2-music/SKILL.md)
- The ABC header is where tempo/meter/key actually live. Annotated reference score header:
  ```
  X:1
  T:
  M:4/4                       meter
  L:1/32                      unit length: a bare number after a note counts 32nds
  Q:1/4=120                   tempo
  V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
  V: Ins   clef=treble name="Ins Melody"  snm="Inst."
  K:Em                        key
  ```
  — [yue2.cpp docs/SCORE_RECIPES.md](https://github.com/engival/yue2.cpp/blob/master/docs/SCORE_RECIPES.md)
- **[3P-RUNTIME] — strongest indirect evidence that style-BPM is not binding.** yue2.cpp added a dedicated field precisely because the model writes its own tempo: `"score_tempo": t` "forces the score's tempo line to `Q:1/4=t` (quarter notes per minute, `20 ≤ t ≤ 300`): sampling stops at the header's `Q:`, and the rest of that line is fed as given text, the way a template line is — or a whole `Q:` line goes in ahead of `K:` if the model skips it." It errors on requests with no header to write (`abc`, `abc_template`, `semantic_keep`, `cot: "off"`). `plan.json` records both `score_tempo` and **`score_tempo_sampled`** — "what the model had begun to write" — i.e. the implementation deliberately captures the divergence between the requested tempo and the model's own. — [yue2.cpp README](https://github.com/engival/yue2.cpp/blob/master/README.md)
- Also from the same source, on key: the score-phase guidance weight "is 0 until the first `K:` line is written, **so the metre and key lines stay the model's own**." — [yue2.cpp README](https://github.com/engival/yue2.cpp/blob/master/README.md)
- **Documented way to change key**: transpose the ABC. `scripts/abc_transpose.lua` "moves every note of both voices, the chord symbols and the `K:` field, respelling in the new key, and re-reads the result to check each pitch before printing it." Examples: `lua scripts/abc_transpose.lua DIR/score.abc 5 > up5.abc # Em -> Am`; `... 5 -1 > up5_low.abc # Am, singer an octave down`; `... -2 > down2.abc # Em -> Dm`. — [yue2.cpp docs/SCORE_RECIPES.md](https://github.com/engival/yue2.cpp/blob/master/docs/SCORE_RECIPES.md)
- Register and vocal tags interact: "Vocals sound an octave below the written pitch. The written register of the Vocal line is part of what picks the singer, so a register move and a vocal tag in the style text work together." — [yue2.cpp docs/SCORE_RECIPES.md](https://github.com/engival/yue2.cpp/blob/master/docs/SCORE_RECIPES.md)
- **[COMMUNITY]** A third-party UI tells users to verify tempo by ear rather than trust the number: "Treat tempo, voice and arrangement as directions to test by ear." The page "does not say that a BPM value in the style reliably sets the output tempo"; key is not mentioned at all. — [chunks.md YuE2 prompt guide](https://chunks.md/yue2-prompt-guide)
- **[COMMUNITY]** A third-party issue analysing prompt format notes it has **no test** of whether YuE2 follows BPM or key in style: it "presents no test of whether YuE2 follows bracket tags, BPM, or key in the style field" and calls the format question "a risk reduction, not a proven failure." It also notes the chord/key instruction in its own prompt template should be softened "because the planner writes chords in `cot=\"full\"`." — [yuekbox issue #33](https://github.com/codenamegary/yuekbox/issues/33)
- The official `cfg_scale` note confirms the planner is the thing that fixes harmony: in the CFG negative branch the model keeps "the same instruction and exact ABC while removing style and lyrics" — i.e. the score, not the style, is the structural carrier. — [generation-and-covers.md](https://github.com/multimodal-art-projection/YuE/blob/main/skills/yue2-music/references/generation-and-covers.md)

### Inferences
- **Your measurement is corroborated by the documentation, not contradicted by it.** No official source claims a BPM or key in `style` is honoured; the official sources route both to the ABC header, and the one independent runtime that tried to make BPM work had to intercept `Q:` token sampling to do it. Treat BPM/key in `style` as a *stylistic hint* (influences the planner's prior slightly) and as *documentation of the score you supply*, never as a control.
- Practical control path for tempo/key, in order of reliability: (1) supply the ABC yourself with the `Q:`/`K:`/`M:` you want and `cot="full"` (or `"melody"`); (2) generate with `pipe.plan()`, edit `score.abc`'s `Q:`/`K:` (or transpose it), regenerate with `abc=...`; (3) [3P-RUNTIME only] `"score_tempo": 90`; (4) hoping style text works — unreliable.
- Reported BPM values in style should still be made *consistent* with the ABC: official docs ask for consistency, and inconsistent conditioning plausibly degrades quality (not measured).

### Gaps
- No published ablation quantifying how much (if at all) a BPM string in `style` shifts the sampled `Q:` distribution. Your local D♭/57 BPM → C/120 result appears to be the only concrete measurement available, and it is a single-trial anecdote.
- yue2.cpp's `docs/` does not contain a published table of `score_tempo` vs `score_tempo_sampled` values, so there is no aggregate measure of drift.

---

## `cot` modes: `off | melody | full`

### Takeaway
`cot` selects a different **native instruction string** prepended to the prompt and changes whether an editable ABC score is produced. `full` (melody + chords) is the default and recommended for original songs and instrumentals; `melody` is the official recommendation for covers; `off` skips planning entirely, is ~20 % faster, and yields no editable score.

### Cited Findings
- Official option table:

  | Option | What it does |
  |---|---|
  | `cot="full"` | Melody + chord planning (default) |
  | `cot="melody"` | Melody-only planning; recommended for covers |
  | `cot="off"` | Generate without a symbolic plan |
  | `cfg_scale=1.2` | Experiment with stronger text guidance |

  — [m-a-p/YuE2-3B model card](https://huggingface.co/m-a-p/YuE2-3B)
- Official conditioning-mode / ABC-input matrix:

  | Task | `cot` | ABC input |
  |---|---|---|
  | Generate melody, harmony and audio from text | `full` | Omit; YuE2 plans a melody with chords |
  | Generate a melody and then audio | `melody` | Omit; YuE2 plans without chord symbols |
  | Generate audio directly from text | `off` | **Must be omitted** |
  | Cover an existing melody in another style | `melody` | Supply melody-only ABC with chord symbols removed |
  | Reharmonize or otherwise edit a score | `full` | Supply the edited melody-and-chord ABC |

  — [generation-and-covers.md](https://github.com/multimodal-art-projection/YuE/blob/main/skills/yue2-music/references/generation-and-covers.md)
- **Exact native instruction strings** (reverse-engineered, with a token-level acceptance test against the reference):
  - `off`: `"Generate music with codec tokens from the given conditions."`
  - `melody`: `"Generate a melody-only ABC transcription without chord symbols, then generate music with codec tokens from the given conditions."`
  - `full`: `"Generate a chord-annotated ABC transcription, then generate music with codec tokens from the given conditions."`
  - With `cot == "off"` the prefix is `[EOD] + tokenize(text) + [ABC_START, ABC_END, MUSIC_START]` — no ABC phase at all.
  — [yue2.cpp SPEC_AR.md](https://github.com/engival/yue2.cpp/blob/master/SPEC_AR.md)
- Key caveat, stated twice officially: "`cot=\"melody\"` does not remove chord symbols automatically. Use `cot=\"full\"` if you want to supply the original or edited harmony as well." — [model card](https://huggingface.co/m-a-p/YuE2-3B); and "`cot=\"melody\"` does not remove chords from an input file automatically." — [generation-and-covers.md](https://github.com/multimodal-art-projection/YuE/blob/main/skills/yue2-music/references/generation-and-covers.md)
- External ABC bypasses the planner and is not repaired: "An external ABC input bypasses the symbolic planner; it does not call a second planner to repair the score." — [generation-and-covers.md](https://github.com/multimodal-art-projection/YuE/blob/main/skills/yue2-music/references/generation-and-covers.md)
- **Measured runtime cost of each mode** (RTX 4090 24GB, 32 warm samples, PyTorch 2.10 / Transformers 4.57.6, BF16 AR/NAR, FP32 VAE, no quantization):

  | GPU | CoT | LM tokens/s | Generation / audio | Peak VRAM |
  |---|---|---:|---:|---:|
  | RTX 4090 24GB | full | 139.48 | 71.04 / 214.85 s | 11.18 GiB |
  | RTX 4090 24GB | melody | 139.32 | 68.68 / 214.67 s | 11.02 GiB |
  | RTX 4090 24GB | off | 121.07 | 57.91 / 196.88 s | 11.09 GiB |
  | H800 80GB | full | 164.38 | 54.74 / 224.96 s | 10.34 GiB |

  — [m-a-p/YuE2-3B model card](https://huggingface.co/m-a-p/YuE2-3B)
- **Measured quality impact of planning on covers** (SHS100K zero-shot cover benchmark, 3,792 songs per method, no candidate selection) — this is the clearest published evidence that the score, not the style, carries identity:

  | Method | CLEWS mAP ↑ | CLEWS Hit@1 ↑ | VINet mAP ↑ | MuLan ↑ | Musicality ↑ |
  |---|---:|---:|---:|---:|---:|
  | YuE2 (full score) | **0.647** | **71.3 %** | **0.288** | 0.382 | 5.104 |
  | YuE2 (without chords) | 0.598 | 67.3 % | 0.179 | 0.417 | 5.490 |
  | YuE2 (without score) | 0.006 | 0.3 % | 0.004 | **0.474** | **5.691** |

  I.e. dropping the score destroys song identity (mAP 0.647 → 0.006) while *raising* target-style similarity (MuLan 0.382 → 0.474) and musicality (5.104 → 5.691). — [m-a-p/YuE2-3B model card](https://huggingface.co/m-a-p/YuE2-3B)
- Official benchmark configuration always used planning: "Both YuE2 settings use symbolic planning". — [model card](https://huggingface.co/m-a-p/YuE2-3B)
- **[3P-RUNTIME]** Skipping the ABC phase is worth about a quarter of the runtime: re-skinning with a supplied `abc` came out "~25 % faster (no score phase)". Measured on an Intel Arc B70, a full `cot=full` render was "200 s for 340 s of audio (abc 31 s, semantic 84 s, NAR 78 s, VAE 6.8 s)". — [yue2.cpp README](https://github.com/engival/yue2.cpp/blob/master/README.md)
- **[COMMUNITY]** `cot="full"` is "described as the most reliable overall"; `cot="off"` is for "quick experiments and maximum variety"; and `full` is recommended even for instrumentals. — [dav.one YuE2 guide](https://dav.one/how-to-generate-music-with-yue2/)

### Inferences
- `off` costs ~18 % of generation time but gives up the whole editing workflow and (per SHS100K) any melodic identity control. Use it only for fast style auditions.
- `melody` vs `full` differ by <4 % in runtime; the choice is musical, not economic: `full` fixes harmony, `melody` lets the accompaniment re-harmonize in the target style. Hence the cover recommendation.
- The SHS100K row "without chords" (mAP 0.598, MuLan 0.417, Musicality 5.490) vs "full score" (0.647 / 0.382 / 5.104) quantifies the official cover advice: chord-free melody ABC + `cot="melody"` trades a little identity for noticeably more style freedom and musicality.

### Gaps
- No official measurement of `off` vs `full` on WildSongBench quality (all published WSB numbers use planning), so the quality cost of `cot="off"` for *original* songs is unquantified.

---

## `cfg_scale`, `cfg_score`, `negative_style`, `negative_lyrics`, `guidance`, `seed`, `steps`

### Takeaway
Only `cfg_scale`, `seed` and `id` are tunable knobs in the official API; sampler temperature/top-p/top-k and the 32 synthesis steps are fixed in the preset and not exposed. `cfg_scale` defaults to 1.0 (1.01 for `cot="off"`), applies to the **semantic phase only**, and the docs warn it "is not a guaranteed quality improvement." `cfg_score`, `negative_style`, `negative_lyrics` and `guidance` are **yue2.cpp extensions only** — they do not exist in `yue2-infer`.

### Cited Findings — official
- Complete official field list: "`style`, `lyrics`, `cot`, `seed`, `abc`, `cfg_scale` and `id`" (+ `tags` alias). Explicitly absent: "`reference_audio`, `phonemes`, `bpm`, `negative_prompt`, an edit interval or a reference singer." — [generation-and-covers.md](https://github.com/multimodal-art-projection/YuE/blob/main/skills/yue2-music/references/generation-and-covers.md)
- **`cfg_scale` defaults and scope**: "Semantic CFG defaults to **1.0** in `full`/`melody` and **1.01** in `off`. For an explicit experiment, pass `cfg_scale=1.2` or CLI `--cfg-scale 1.2`. **It is not a guaranteed quality improvement.** With a score, the negative branch retains the same instruction and exact ABC while removing style and lyrics. **ABC generation itself has no CFG.**" — [generation-and-covers.md](https://github.com/multimodal-art-projection/YuE/blob/main/skills/yue2-music/references/generation-and-covers.md)
- Same, condensed, on the model card: "Each CoT mode selects its native instruction. Semantic CFG defaults to 1.0 for full/melody and 1.01 for off; ABC sampling uses no CFG." — [m-a-p/YuE2-3B model card](https://huggingface.co/m-a-p/YuE2-3B)
- **`steps` is not a user parameter**: "The standard preset uses BF16 AR/NAR, FP32 VAE, **32 midpoint synthesis steps** and context 24576. Preserve it for reproducible comparisons." And: "do not silently shorten the song or reduce synthesis steps to report a successful baseline run." — [generation-and-covers.md](https://github.com/multimodal-art-projection/YuE/blob/main/skills/yue2-music/references/generation-and-covers.md); the skill repeats "保持默认采样、BF16 AR/NAR、FP32 VAE 和 32 步" ("keep default sampling, BF16 AR/NAR, FP32 VAE and 32 steps") — [instrumental/SKILL.md](https://github.com/multimodal-art-projection/YuE/blob/main/skills/yue2-music/instrumental/SKILL.md)
- **`seed` semantics**: a fixed seed only aids tracing, it does not freeze audio across changed conditions — "A fixed seed makes comparisons easier to trace; different conditions still produce different audio." Official examples use `seed=831001` and `seed=12300`. Valid range per the 3P runtime: "integer in `[0, 2**63)`". — [generation-and-covers.md](https://github.com/multimodal-art-projection/YuE/blob/main/skills/yue2-music/references/generation-and-covers.md); [yue2.cpp README](https://github.com/engival/yue2.cpp/blob/master/README.md)
- **Best-of-N is how the official numbers were obtained** — i.e. reseeding is the real quality lever: "YuE2 selects the lower-PER candidate from two. Best-of-8 selects by Musicality → Q3O → PER." Best-of-8 lifts SongBench Avg from 6.7316 to **6.9632** and Musicality from 5.9075 to **6.2666**. — [m-a-p/YuE2-3B model card](https://huggingface.co/m-a-p/YuE2-3B)
- **Sampler values are fixed and not exposed.** Reverse-engineered from the reference, with per-phase settings:

  | | abc phase | semantic phase |
  |---|---|---|
  | allowed ids | `< EOD` (0..151642) ∪ {ABC_END} | `[CODEC_OFFSET, CODEC_OFFSET+CODEC_SIZE)` ∪ {MUSIC_END} |
  | end token | ABC_END | MUSIC_END |
  | temperature / top_p / top_k | **0.7 / 0.9 / 30** | **1.0 / 0.95 / 100** |

  Sampling order: "temperature == 0: argmax → else divide by temperature → top-k (keep ≥ k-th value) → top-p (sort desc, softmax, drop where `cumsum − p > top_p`, always keep the top 1) → sample from softmax with a seeded RNG". — [yue2.cpp SPEC_AR.md](https://github.com/engival/yue2.cpp/blob/master/SPEC_AR.md)
- **The CFG formula as implemented in the reference**: `logits = unconditional + cfg_scale * (conditional - unconditional)` then the unchanged sampler, "with a *negative* prefix that carries the instruction and the exact score but no tags and no lyrics." Equivalently `B + (c − 1)·(B − N)`. The negative (blank) prefix is, exactly: `cot != "off"`: `[EOD] + tokenize(instruction(cot)) + [ABC_START] + abc_ids + [ABC_END, MUSIC_START]`; `cot == "off"`: `[EOD] + tokenize(instruction(cot)) + [MUSIC_START]`. "The abc phase is never guided." — [yue2.cpp SPEC_GUIDANCE.md](https://github.com/engival/yue2.cpp/blob/master/SPEC_GUIDANCE.md)
- **Truncation / failure mode to watch**: "`status=\"complete\"` does not imply an untruncated song. Inspect both ABC and semantic truncation flags, then check duration, the ending, audibility and the requested musical behavior." — [generation-and-covers.md](https://github.com/multimodal-art-projection/YuE/blob/main/skills/yue2-music/references/generation-and-covers.md)
- Hardware floor and OOM honesty rule: "one request at a time, BF16-capable NVIDIA GPU with 24 GB VRAM, default YuE2 settings. Do not silently shorten a requested song or lower inference settings to hide an OOM." Peak VRAM measured 10.34–11.18 GiB; "maximum-context testing peaked at 14.08 GiB." — [skills/yue2-music/SKILL.md](https://github.com/multimodal-art-projection/YuE/blob/main/skills/yue2-music/SKILL.md); [model card](https://huggingface.co/m-a-p/YuE2-3B)

### Cited Findings — [3P-RUNTIME] yue2.cpp extensions (NOT in the official API)
All of the following are from [yue2.cpp README](https://github.com/engival/yue2.cpp/blob/master/README.md) unless noted.
- Full yue2.cpp request surface: "`style` and `lyrics` are required strings; `cot` (`off|melody|full`, default `full`), `seed` (integer in `[0, 2**63)`), `id`, `abc`, `abc_template` (or `lyrics_file` / `abc_file` / `abc_template_file`), `cfg_scale`, `negative_style`, `negative_lyrics`, `cfg_score`, `score_tempo`, `guidance`, `sections`, `semantic_keep`, `handover` and `base_take` are optional."
- **`negative_style`** — "turns that blank branch into a negative prompt: its text replaces the branch's (empty) tags, so the song is pushed away from what you describe as well as towards its own tags and lyrics." Example: `{ "style": "…", "lyrics": "…", "cfg_scale": 3, "negative_style": "children's song" }`. Requires `cfg_scale != 1`, must be non-empty, "does not combine with `guidance`, `sections` or `handover`"; weight is still `c - 1`.
- **`negative_lyrics: true`** — "gives that negative branch the song's own lyrics, so it differs from the song in its tags alone and `cfg_scale` pushes along the style difference only." Examples: `{..., "cfg_scale": 3, "negative_style": "children's song", "negative_lyrics": true }`, `{..., "cfg_scale": 3, "negative_lyrics": true }`. Default is `false`.
- **Measured effect of `negative_lyrics`** (the only published measurement of negative-prompt strength I found): "Without it a short negative tag line behaves almost exactly like the blank: both branches are mostly 'the song without its words'. Measured with `--guidance-trace` on full songs at `cfg_scale` 3, the mean TV(song, negative) was **0.095** for `\"children's song, happy\"` vs **0.093** for the blank; on a second song **0.124** vs **0.122**, and **0.029** once that negative kept the lyrics." Note the direction: keeping lyrics *shrinks* the divergence to 0.029, which is what makes the push act on style alone.
- **`cfg_score`** — guides the **score phase**: "every abc step samples from `B + (c - 1)·(B - N)` over the ids the abc sampler can visit, so the score itself is written away from the negative style instead of every cfg take of a seed sharing one `score.abc`. **The reference has no equivalent — it never guides the abc phase** — so this is opt-in and yue2.cpp's own." Range `0 < c ≤ 20`; requires `"negative_lyrics": true`; needs `--parallel 1`; errors if the request supplies its own score or has none (`cot: "off"`). Example: `{ "style": "…", "lyrics": "…", "negative_style": "eurodance, four on the floor", "negative_lyrics": true, "cfg_score": 2, "cfg_scale": 3 }`. "The score's header (`X:` … `K:`) is never guided."
- **`guidance`** — time-varying CFG with a positive prefix that can change mid-song:
  ```json
  "guidance": [
    { "frame": 3400,
      "style": "brass band, snare rolls, bright trumpet lead",
      "against": { "previous": [[0, 11], [60, 11], [85, 3]], "blank": [[0, 2]] } }
  ]
  ```
  Units: "**25 frames = 1 s**". Curve keyframes are `[offset, weight]`, "`weight` finite, `|weight| <= 20`", linear interpolation between keyframes. Up to two negative branches (`previous`, `blank`). — [SPEC_GUIDANCE.md](https://github.com/engival/yue2.cpp/blob/master/SPEC_GUIDANCE.md)
- **Measured sweet spots for mid-song restyling** (prototype findings, single-box, by ear): "Swapping the tags mid-stream and continuing does nothing audible: after ~3 s of audio the codec history dominates the next-token distribution and the tags barely move it." / "Amplifying what is left of the tags' influence does work: `B + w·(B − previous_tags)` with **`w ≈ 5–6`** re-orchestrates the band coherently." / "A strong push (**`w ≈ 11`** for ~2.4 s) can bring in a voice the recording has never contained, but **alone it destroys the lyrics**. Adding a second push against the reference's blank negative, `+ 2·(B − blank)`, keeps the words intelligible through the change." — [SPEC_GUIDANCE.md](https://github.com/engival/yue2.cpp/blob/master/SPEC_GUIDANCE.md)
- **Failure mode of guidance**, stated by its own author: "It is not automatically the better way to restyle a render you like. Guidance ... [pushes into] history that lacks what the new style expects (no drums under a voice the model ...)". And on how far a style can actually move against a fixed score: "**The style tags. They colour the result. They do not win against 1 or 2** [the score and the lyrics]." / "A style is only as different as this score lets it [be] ... What survives a fixed score is a style that changes *how the notes sound*: a drum kit, a guitar tone, a singer ... What does not is a style that needs *other notes*." — [docs/COOKBOOK_STYLE_CHANGE.md](https://github.com/engival/yue2.cpp/blob/master/docs/COOKBOOK_STYLE_CHANGE.md)
- **The NAR ignores style entirely**: "Nothing after the AR can do this: the NAR follows the semantic tokens and **ignores both its noise seed and a changed style text, audibly**." So all style conditioning acts in the AR (score + semantic) phases only.
- **`--steps` exists in yue2.cpp's CLI** (`yue2 song ... [--steps 32]`), default 32, matching the official preset; official `yue2-infer` exposes no such flag. — [yue2.cpp SPEC_SINGLE.md](https://github.com/engival/yue2.cpp/blob/master/SPEC_SINGLE.md)
- Seed reproducibility is **not** bit-compatible with the reference: "Seed compatibility with torch is already gone at the AR stage ... Same seed → same noise" within yue2.cpp only. — [SPEC_SINGLE.md](https://github.com/engival/yue2.cpp/blob/master/SPEC_SINGLE.md)

### Inferences
- The practical official tuning space is small: `cot`, `style` wording, the ABC, and **seed sweeps**. The model card's own best-of-8 protocol (+0.23 SongBench Avg, +0.36 Musicality over single-shot) implies seed sweeping is the highest-yield parameter in the official API by a wide margin.
- `cfg_scale` sweet spot: the only official values named anywhere are `1.0` (default), `1.01` (off) and `1.2` ("experiment with stronger text guidance"). The 3P runtime's experiments use `cfg_scale: 3` but *only* in combination with a negative prompt; there is no evidence that bare `cfg_scale=3` is good.
- If you want negative prompting in the official API, the only route is phrasing it positively inside `style` (`no guitar`, `no vocals`), as the official examples do.
- Because "ABC generation itself has no CFG" officially, `cfg_scale` cannot influence the score's key/tempo/melody at all — only the acoustic/semantic realization. This is another independent reason style-BPM cannot be enforced by raising `cfg_scale`.

### Gaps
- No official recommended range or sweep results for `cfg_scale` beyond the single suggested value 1.2.
- No official exposure or documentation of temperature / top_p / top_k; the values above are reverse-engineered by a third party (albeit test-verified against the reference).
- No reported failure threshold for `cfg_scale` in the official pipeline (where it starts to degrade).

---

## Prompting for wordless / vocalise / scat / choral material; non-English and nonsense syllables

### Takeaway
There is an official, explicit mechanism for **instrumental** (empty section tags + a `no vocals` style + the Vocal→Ins note transfer), but I found **no official guidance for vocalise, scat, or nonsense syllables** — the model has no wordless-vocal mode and the documented interface treats lyrics as real words with phoneme/PER evaluation. For non-English: official examples write the **style in English and the lyrics in the target language**, and name the language inside the style.

### Cited Findings
- **Instrumental, official recipe** — the style prompt and the structural trick are both specified: `--style "Instrumental, warm solo piano, lyrical and gentle, no vocals"`; and "最终歌词为空或只有曲式标签，不含歌词正文" ("the final lyrics are empty or contain only section tags, with no lyric body"). The default route is "调用 YuE2 的符号规划器写谱，保存原谱，将 Vocal 旋律移到 Ins 后重新生成音频" (let YuE2's symbolic planner write the score, save the original, move the Vocal melody to Ins, then regenerate the audio). — [instrumental/SKILL.md](https://github.com/multimodal-art-projection/YuE/blob/main/skills/yue2-music/instrumental/SKILL.md)
- The conversion rule is note-level, not name-level: "转换的是音符事件，不是轨名字符串：Vocal 的全部音高、起音和时值移到 Ins；Vocal 只留休止和和弦" ("what is converted are note events, not track-name strings: all of Vocal's pitches, onsets and durations move to Ins; Vocal keeps only rests and chord symbols"). `--overlap error` rejects any reduction; `--keep-harmony` preserves original harmony on covers; `--plan-mode melody` plans melody only. — [instrumental/SKILL.md](https://github.com/multimodal-art-projection/YuE/blob/main/skills/yue2-music/instrumental/SKILL.md)
- Chord symbols can live on a silent Vocal line — the mechanism that lets a wordless section carry harmony: "Chord symbols sit on the **Vocal** line only, including on its rests, so a section the singer sits out (intro, interlude, outro) still carries the harmony on the Vocal line." — [yue2.cpp docs/SCORE_RECIPES.md](https://github.com/engival/yue2.cpp/blob/master/docs/SCORE_RECIPES.md)
- Official example lyrics show **empty section tags are legitimate**: `tonight-awake.json` begins with `[Intro]\n\n[Verse]…` and its `[Interlude]` is likewise empty. Its `[Outro]` ends with bare vocal interjections: `霓虹色的风 吹向那梦\n摇摆\n闪耀\nYeah` — i.e. single words / `Yeah` as a filler syllable. — [examples/tonight-awake.json](https://huggingface.co/m-a-p/YuE2-3B/raw/main/examples/tonight-awake.json)
- **Official statement of what YuE2 does NOT accept** — relevant to any plan to force syllables: "YuE2 exposes **no audio-reference, phoneme-alignment, or local-inpainting argument**." And: "Do not invent a `phonemes` field or mistake the sidecar for hard acoustic alignment." — [skills/yue2-music/SKILL.md](https://github.com/multimodal-art-projection/YuE/blob/main/skills/yue2-music/SKILL.md)
- **Non-English, official practice**: the model card is tagged `language: [zh, en]`; the Mandarin demo pairs an all-English style (`"City Pop, upbeat, danceable, groovy bass, …"`) with Chinese lyrics — [examples/tonight-awake.json](https://huggingface.co/m-a-p/YuE2-3B/raw/main/examples/tonight-awake.json). The skill's examples name the language *first* in the style (`"English, warm piano pop, …"`, `"English, warm female vocal, contemporary pop, 96 BPM, …, clear diction"`) — [assets/prompt.json](https://github.com/multimodal-art-projection/YuE/blob/main/skills/yue2-music/assets/prompt.json), [generation-and-covers.md](https://github.com/multimodal-art-projection/YuE/blob/main/skills/yue2-music/references/generation-and-covers.md)
- **Official lyric-translation guidance** (the closest thing to syllable control): "For lyric translation, adapt syllables, stress, vowels and breath points. Keep a syllable/phoneme-to-note sidecar. ... Use ASR/PER and listening as separate evidence." And: "An English-lyric change often needs stress and vowel-duration adjustments even when its syllable count matches the old lyrics." — [skills/yue2-music/SKILL.md](https://github.com/multimodal-art-projection/YuE/blob/main/skills/yue2-music/SKILL.md); [generation-and-covers.md](https://github.com/multimodal-art-projection/YuE/blob/main/skills/yue2-music/references/generation-and-covers.md)
- **Changing lyrics against a fixed score garbles them** [3P-RUNTIME]: "Keep the lyrics as they were. A kept score fixes the phrase lengths, and other words sung to them come out garbled." — [yue2.cpp docs/SCORE_RECIPES.md](https://github.com/engival/yue2.cpp/blob/master/docs/SCORE_RECIPES.md)
- **[COMMUNITY]** For instrumentals: "remove vocal-related words from the style prompt and keep the rest," e.g. `"Indie pop, bright acoustic guitar, soft drums, hopeful, instrumental"`; "Keep the section labels in the lyrics but leave them empty ... YuE2 still needs the labels to plan the arrangement"; recommends `cot="full"`. — [dav.one YuE2 guide](https://dav.one/how-to-generate-music-with-yue2/)
- **[COMMUNITY]** "An empty `[Intro]` or `[Interlude]` asks for an instrumental stretch." One example style is a cappella and includes the phrase `"No instruments."` "Write the tags in English even when the lyrics are in another language." Mandarin briefs use `"clear Mandarin diction"` in the style field. — [chunks.md YuE2 prompt guide](https://chunks.md/yue2-prompt-guide)
- **[COMMUNITY]** Language/genre consistency: "The lyrics' language should match the style's genre or language. For example, if the style says 'Korean pop,' write the lyrics in Korean," and mixing a language-associated genre with lyrics in another language "tends to sound less natural." — [dav.one YuE2 guide](https://dav.one/how-to-generate-music-with-yue2/)
- Context note: the official benchmark PER (phoneme error rate) for YuE2 is **8.44 %** (best-of-8: 9.79 %), vs Suno v5 8.10 % and MiniMax Music 3's best 6.27 % — so word intelligibility is itself a measured weak-ish point, which matters if you intend to supply unusual syllables. — [m-a-p/YuE2-3B model card](https://huggingface.co/m-a-p/YuE2-3B)

### Inferences
- The supported route to wordless *vocal* material (vocalise/choir "ah", scat) is almost certainly: write the syllables literally in the `lyrics` field (as `tonight-awake.json` does with `摇摆 / 闪耀 / Yeah`) and describe the texture in `style` (e.g. `wordless vocalise`, `choral oohs`, `scat syllables`). This is an **extrapolation from the official examples, not documented** — and the only measurement bearing on it is the 8.44 % PER, which suggests nonsense syllables may be re-interpreted toward real words.
- Truly wordless *instrumental* output has a documented, mechanical path (empty sections → planner → Vocal-to-Ins note transfer) that is far more reliable than asking for "no vocals" in `style` alone; the official helper does the transfer *because* the style request by itself is insufficient.
- Because PER is evaluated via ASR and the lyrics field is presented as "actual words," YuE2's training distribution for the lyrics channel is real-language text; nonsense syllables are out of distribution and should be expected to degrade.

### Gaps
- **No source, official or community, addresses vocalise / scat / melisma / choral-"ah" prompting for YuE2.** This is a genuine hole; treat any recipe as untested.
- No source states which languages beyond `zh`/`en` are supported, nor any per-language quality numbers. A community guide on YuE2 languages exists ([songcreator.pro](https://songcreator.pro/blog/yue2-styles-and-languages)) but I did not verify its contents and it is not official.
- No official guidance on whether to write the `style` in the lyrics' language (official examples always use English style text, but this is never stated as a rule).

---

## YuE (v1) vs YuE2 prompting: which advice applies to which

### Takeaway
They are different interfaces and v1 advice should not be carried over: **v1** used a *space-separated* prompt drawn from a published 200-tag vocabulary (`genre.txt`, five components: genre / instrument / mood / gender / timbre); **YuE2** uses a single free-text `style` string with no tag list, wrapped by native `[Tags]`/`[Lyrics]` markers, plus an optional symbolic ABC score that is where structural control actually lives. YuE2 also massively outperforms v1 on the official benchmark.

### Cited Findings
- **v1 format** [COMMUNITY summary of the v1 README]: "The prompt is a space-separated list of tags in `genre.txt`. The README says a stable tagging prompt usually consists of five components: genre, instrument, mood, gender, and timbre. The project also provides the top 200 most commonly used tags, and the order of the tags is flexible." — [YuE v1 branch](https://github.com/multimodal-art-projection/YuE/tree/YuE-v1), as summarized in search results
- **YuE2 has no tag vocabulary** [COMMUNITY]: "YuE2's documentation just says to describe the genre, instruments, vocal character, language and tempo in the style prompt, with **no official tag list**." / "YuE2 wants a compact comma-separated style string, not a long caption and **not YuE v1 space-separated tags**." — summarized from [yuekbox issue #33](https://github.com/codenamegary/yuekbox/issues/33) and community guides
- YuE2 is structurally different in kind — v1 had no score: YuE2 is "Frontier music generation with **editable scores**" and the headline capabilities are "Compose and edit: melody + chords, melody-only, or direct generation; bring your own ABC score" and "Edit with an agent". — [m-a-p/YuE2-3B model card](https://huggingface.co/m-a-p/YuE2-3B)
- **Quantified generational gap** on WildSongBench (192 prompts): YuE 1 scores Musicality **4.0847**, SongBench Avg **4.9165**, MuLan 0.2623, AllMusicCaps 0.2882, Q3O 3.7301, PER **36.38 %**; YuE2 scores Musicality **5.9075**, SongBench Avg **6.7316**, MuLan 0.5068, AllMusicCaps 0.4054, Q3O 4.6819, PER **8.44 %**. — [m-a-p/YuE2-3B model card](https://huggingface.co/m-a-p/YuE2-3B)
- YuE2's own framing marker is `[Tags]`, not user-written brackets: the native template puts the style text "between its own `[Tags]` and `[Lyrics]` markers," per `SongRequest.text()` in `protocol.py`; square brackets therefore "belong to that framing and to lyric section tags, nothing else." — [yuekbox issue #33](https://github.com/codenamegary/yuekbox/issues/33); the template itself is confirmed as `INSTRUCTIONS[cot] + "\n[Tags]\n" + style + "\n[Lyrics]\n" + lyrics + "\n"` in [yue2.cpp SPEC_AR.md](https://github.com/engival/yue2.cpp/blob/master/SPEC_AR.md)
- Both versions share the `[Section]` lyric-tag convention: YuE2 lyrics "carry `[Section]` tags on their own lines" — [yue2.cpp README](https://github.com/engival/yue2.cpp/blob/master/README.md); and official lyrics use `[Intro] [Verse] [Pre-Chorus] [Chorus] [Interlude] [Bridge] [Outro]` — [examples/tonight-awake.json](https://huggingface.co/m-a-p/YuE2-3B/raw/main/examples/tonight-awake.json)

### Inferences
- **Carry over from v1:** only the *content taxonomy* (genre / instrument / mood / vocal gender / timbre) and the `[Section]` lyric tags. The five-component habit maps cleanly onto YuE2's "genre, instruments, vocal character, language and intended tempo."
- **Do NOT carry over from v1:** space-separated tags, the 200-tag vocabulary, any claim that specific tag strings are "supported," any dual-prompt (genre.txt + lyrics.txt) file workflow, and any v1-era parameter advice (v1's stage-1/stage-2 CodecLM pipeline and its `--run_n_segments`, `--stage2_batch_size` etc. have no YuE2 equivalents).
- Community content predating roughly the YuE2 release is almost all v1 and will mislead on both prompt format and parameters. Where a guide mentions `genre.txt` or space-separated tags, it is v1.

### Gaps
- I did not fetch the v1 README directly (the v1 details above come from a search summary of it), so the exact v1 wording and the exact `top_200_tags` filename should be re-verified if quoted in the report.
- No official migration note from the YuE2 authors telling v1 users how to translate their prompts.

---

## Practical synthesis for the report-writer (all claims traced above)

1. **`style` shape that matches official practice:** `<Language>, <genre>, <vocal character>, <instruments>, <mood/production>, <meter + BPM>` — comma-separated, ~15–30 words, English, no brackets. Official template: `"English, warm female vocal, contemporary pop, 96 BPM, piano, rounded electric bass, restrained drums, clear diction"`.
2. **Tempo/key: do not trust `style`.** Set them in the ABC `Q:`/`K:`/`M:` header (plan → edit → regenerate with `abc=`), or use yue2.cpp's `score_tempo` / `abc_transpose.lua`. Keep the style's BPM text *consistent* with the score. Official docs: "There is no request field for ... `bpm`. Put tempo and meter in the ABC and describe them consistently in the style."
3. **`cot`:** `full` default and best for originals/instrumentals; `melody` + chord-free ABC for covers; `off` only for fast auditions (≈18 % faster, no editable score, destroys melodic identity on covers — CLEWS mAP 0.006).
4. **Parameters:** officially only `cfg_scale` (1.0 / 1.01-off, try 1.2, "not a guaranteed quality improvement"), `seed`, `id`. Steps fixed at 32, context 24576, samplers fixed (abc 0.7/0.9/30; semantic 1.0/0.95/100). Best-of-N over seeds is the documented quality lever (+0.23 SongBench Avg at N=8).
5. **Negative prompting** exists only in yue2.cpp (`negative_style`, `negative_lyrics`, `cfg_score`, `guidance`), typically at `cfg_scale: 3`, and `negative_lyrics: true` is what makes the push act on style rather than on words (TV 0.095 → 0.029). In the official API, negate in plain English inside `style` (`no guitar`).
6. **Instrumental** = empty `[Section]` tags + `no vocals` in style + the official Vocal→Ins note transfer. **Vocalise/scat is undocumented** — write the syllables in `lyrics` and expect PER-level unreliability (8.44 % baseline).
7. **The score always beats the style.** "The style tags. They colour the result. They do not win against [the score or the lyrics]."
