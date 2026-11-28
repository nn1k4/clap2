# MuScriptor: maximising transcription accuracy on a close-harmony vocal ensemble

Scope note: MuScriptor is real and primary sources are good. Code: `github.com/muscriptor/muscriptor` (MIT), weights `huggingface.co/MuScriptor/muscriptor-{small,medium,large}` (CC BY-NC 4.0, gated). Paper: Rouard, Krause, Roebel, Simon-Gabriel, Défossez, *"MuScriptor: An Open Model for Multi-Instrument Music Transcription"*, arXiv:2607.08168v2, ISMIR 2026 camera-ready. Flag list below was read out of `muscriptor/main.py` at HEAD, not out of the README (the README documents only a subset).

---

## Q1. Every CLI flag and option — and what each actually changes

### Takeaway
The CLI splits cleanly into **inference flags that change what the model predicts** (`--model`, `--cfg-coef`, `--sampling/--temperature`, `--beam-size`, `--instruments`, `--prelude-forcing`, `--batch-size`, `--dtype`) and **post-processing flags that only re-time or re-notate an already-fixed note list** (`--quantize`, `--grid`, `--quantize-strength`, `--fill-gaps`, `--bpm`, `--beats-per-bar`, `--first-downbeat`, `--beat-scale`, `--tempo-map/--fixed-tempo`, `--trim-leading-bars`, `--detect-tempo`). Only the first group can raise note accuracy; the second group cannot recover a note the model never emitted.

### Cited Findings
Inference-affecting flags (verbatim semantics from `muscriptor/main.py`):

- `--model, -m` — `small` | `medium` | `large`, **default `medium`**; also accepts a local `.safetensors` path or an `hf://` / `http(s)://` URL — [main.py](https://github.com/muscriptor/muscriptor/blob/main/muscriptor/main.py)
- `--device, -d` — `auto` (default), `cpu`, `cuda`, `cuda:0`, `mps`, … — [main.py](https://github.com/muscriptor/muscriptor/blob/main/muscriptor/main.py)
- `--dtype` — `float32` | `float16` | `bfloat16`; **default float16 on MPS, float32 everywhere else** — [main.py](https://github.com/muscriptor/muscriptor/blob/main/muscriptor/main.py)
- `--cfg-coef` — classifier-free guidance coefficient, **default 1.0**, with an in-source `# todo: make it dynamic` — [main.py](https://github.com/muscriptor/muscriptor/blob/main/muscriptor/main.py)
- `--sampling` — "Use temperature sampling instead of greedy decoding" (default off, i.e. greedy); `--temperature, -t` default 1.0, "only with `--sampling`" — [main.py](https://github.com/muscriptor/muscriptor/blob/main/muscriptor/main.py)
- `--beam-size` — "Beam search width (1 = greedy/sampling, ≥2 enables beam search)", **default 1**. Not documented in the README at all — [main.py](https://github.com/muscriptor/muscriptor/blob/main/muscriptor/main.py)
- `--batch-size, -b` — "Chunks generated per forward pass (default: 1; with `--no-prelude-forcing`: 4 on GPU, 1 on CPU). **Values > 1 lower quality at chunk boundaries** and require `--no-prelude-forcing`" — [main.py](https://github.com/muscriptor/muscriptor/blob/main/muscriptor/main.py)
- `--prelude-forcing / --no-prelude-forcing` — **default on**: "Teacher-force each chunk's tie prologue from the previous chunk's still-sounding notes, so chunks can't restart with the wrong instruments. Needs chunks generated in order, so it requires `--batch-size 1`" — [main.py](https://github.com/muscriptor/muscriptor/blob/main/muscriptor/main.py)
- `--instruments` — "Comma-separated list of expected instrument group names. When given, **every instrument not in the list is forbidden from being decoded at all**. Case-insensitive; unambiguous abbreviations accepted (e.g. `timp,cello,dist`)" — [main.py](https://github.com/muscriptor/muscriptor/blob/main/muscriptor/main.py)
- `--strict-eos` — "Raise an error if a chunk fails to emit EOS within the generation budget (default: downgrade to a warning)" — [main.py](https://github.com/muscriptor/muscriptor/blob/main/muscriptor/main.py)

Output / post-processing flags:

- `--format, -f` — `midi` (default) | `json` (single array of events) | `jsonl` (one event per line, streamed) | `sheets` (directory of engraved PDFs + MusicXML + MIDI; requires MuseScore 4+) — [main.py](https://github.com/muscriptor/muscriptor/blob/main/muscriptor/main.py)
- `--output, -o` — file path, `-` for stdout; with `--format sheets` it is a directory that must be empty or non-existent — [main.py](https://github.com/muscriptor/muscriptor/blob/main/muscriptor/main.py)
- `--notes` — print decoded events to stdout — [main.py](https://github.com/muscriptor/muscriptor/blob/main/muscriptor/main.py)
- `--quantize / --no-quantize` — "Snap note starts and ends onto the beat grid." **Default off. Always on for `--format sheets`** — [main.py](https://github.com/muscriptor/muscriptor/blob/main/muscriptor/main.py)
- `--grid` — "Steps per beat to quantize to: 4 = sixteenths, 3 = eighth triplets… Default: the one the notes sit on best" (min 1, max 32) — [main.py](https://github.com/muscriptor/muscriptor/blob/main/muscriptor/main.py)
- `--quantize-strength` — 0.0–1.0, "How far to move notes onto the grid: 1 all the way, 0.5 halfway", default 1.0 — [main.py](https://github.com/muscriptor/muscriptor/blob/main/muscriptor/main.py)
- `--fill-gaps` — "Hold notes on until the next note of their instrument when the silence in between is at most this many beats, to avoid spurious rests in notation software. 0 disables." Default 0.0 — [main.py](https://github.com/muscriptor/muscriptor/blob/main/muscriptor/main.py)
- `--detect-tempo` — `true` | `false` | `best-effort` (**default `best-effort`**): "'true' fails if no beats are found, 'best-effort' warns and uses a placeholder 120 BPM with no time signature, 'false' skips detection altogether" — [main.py](https://github.com/muscriptor/muscriptor/blob/main/muscriptor/main.py)
- `--bpm` (20–400), `--beats-per-bar` (1–32, written as n/4), `--first-downbeat` (seconds), `--beat-scale` (beats per detected beat; 2 if detected tempo is half, 0.5 if double; "a power of two"), `--tempo-map / --fixed-tempo` ("Default: a tempo map only when the tempo isn't steady"), `--trim-leading-bars` ("The MIDI then no longer lines up with the start of the audio") — [main.py](https://github.com/muscriptor/muscriptor/blob/main/muscriptor/main.py)
- `--auralize` — writes stereo L=original / R=MIDI synthesis WAV or MP3, requires fluidsynth on PATH, only valid with `--format midi`; `--soundfont` points at a `.sf2` (defaults to MuseScore_General.sf2, auto-downloaded) — [main.py](https://github.com/muscriptor/muscriptor/blob/main/muscriptor/main.py)
- Other subcommands: `muscriptor serve` (local web UI, `--port`), `muscriptor list-instruments` — [README](https://github.com/muscriptor/muscriptor), [main.py](https://github.com/muscriptor/muscriptor/blob/main/muscriptor/main.py)

- **There is no `--overlap` flag at HEAD.** It exists only in open PR #58 (see Q4) — [PR #58](https://github.com/muscriptor/muscriptor/pull/58)
- Tempo/beat detection is a separate module (`muscriptor/utils/beats.py`) that wraps **beat_this**; its code comments reference "a frame grid (50 Hz for beat_this)" and note "beat_this sometimes skips a beat (a break, a held chord) or adds one" — [beats.py](https://github.com/muscriptor/muscriptor/blob/main/muscriptor/utils/beats.py)
- Beat tracking is trusted over the transcription for timing: the code comments say to "trust the beats tracked by beat_this over the transcription - they're a bit" [better] and implement an onset-phase-based downbeat correction that bails out with log messages like "not correcting the downbeat: onsets sit on no subdivision of the beat" — [beats.py](https://github.com/muscriptor/muscriptor/blob/main/muscriptor/utils/beats.py)
- Paper: αCFG = 2 was used "for most experiments"; RL sampling used αCFG = 1 and "CFG gave no further gains for the RL model, so the second forward pass can be skipped" — [arXiv:2607.08168v2](https://arxiv.org/html/2607.08168v2)
- Paper: inference uses **argmax decoding**; RL *training* sampled at τ = 0.75 with G = 8 samples per segment — [arXiv:2607.08168v2](https://arxiv.org/html/2607.08168v2)
- Released models are the full `Synth + Real + RL` pipeline, for which the paper's own table shows α=1 ≥ α=2 on every metric (onset 60.4/60.4, frame 73.3/72.4, offset 49.0/48.6, drums 50.2/49.6, multi 48.2/47.8) — [arXiv:2607.08168v2](https://arxiv.org/html/2607.08168v2)

### Inferences
- **`--cfg-coef` is a dead lever on the shipped weights, and raising it is likely to hurt.** The default of 1.0 matches the paper's best RL-model setting; α=2 helped only the synth-only checkpoint (onset 26.1→34.5), and on the released RL model every metric is equal or marginally worse at α=2. It also doubles compute (second forward pass). Leave it at 1.0.
- **`--quantize`, `--grid`, `--fill-gaps`, `--bpm` etc. cannot improve note recall.** They operate on the already-decoded note list (`ExportOptions` is constructed before the model even loads, and applied in `utils/midi.py`). For an interval-sequence accuracy metric like yours they are neutral at best; `--quantize` with a wrongly-detected grid will *add* timing error. This directly contradicts a common assumption that `--quantize` mitigates seam artefacts — it does not.
- **`--beam-size 2`–`4` is the single most under-documented accuracy lever**: it is in the code, absent from the README, and is the only flag that changes the search over the token sequence without changing the model. Worth a controlled A/B on your Swingle Singers excerpt. Expect ~beam_size× the already-slow decode time.
- `--fill-gaps 0.25…0.5` is the right tool for the "fragmented sustained note" artefact (see Q6), because it merges consecutive same-instrument notes separated by a short rest — but note it holds a note *until the next note of that instrument*, so on a single merged `voice` track it can smear distinct successive pitches of different singers.
- `--detect-tempo false` is the safest setting when you only care about pitch/interval content: it skips beat_this entirely, removing a whole class of tempo-map and downbeat errors from the output. For a cappella Swingle-Singers material (walking-bass vocal, but rubato phrasing) beat_this is a plausible source of error, and the README itself warns "rubato recordings will still work noticeably worse".

### Gaps
- No published measurement of `--beam-size > 1` effect on accuracy; neither paper nor README nor issues report it.
- No documented tuning guidance for `--quantize-strength` or `--grid` on vocal material.

---

## Q2. Preprocessing: stems vs full mix (demucs/UVR)

### Takeaway
**Neither the paper nor the README documents or recommends stem separation** — the paper deliberately targets full mixes and uses no separation at train or test time. The only documentation of the stem trick is a community report in the issue tracker, which matches your result qualitatively ("transcription is better, less note fragmentation") but publishes no numbers.

### Cited Findings
- The paper's framing is explicitly the opposite of a stem pipeline: it motivates the work by noting earlier methods "often handle only single-instrument recordings or fail on complex mixes" — [arXiv:2607.08168](https://arxiv.org/abs/2607.08168)
- "The paper does not discuss source separation, and it does not use separated stems for training or evaluation. Stems appear only in the related-work discussion, where YourMT3+ uses 'cross-dataset stem augmentation.'" The synthetic pipeline instead uses symbolic augmentation, random soundfonts and detuning — [arXiv:2607.08168v2](https://arxiv.org/html/2607.08168v2)
- Community report, user `acul71` in the MuScriptor issue tracker, proposing a post-processing contribution: "**Stem + transcribe + mix all track in one midi.** I've noticed that if I take an isolated version of the instrument to transcribe the part, the transcription is better, less note 'fragmentation'. So it's over killing, but maybe split song into stems, then process each stem, then mix all tracks together, could lead to better quality results." (2026-07-20) — [muscriptor issue tracker](https://github.com/muscriptor/muscriptor/issues)
- A maintainer replied inviting exactly this as an external contribution: "If you want to work on some kind of post-processing, we could link your code in the readme so that users can try it!" — [muscriptor issue tracker](https://github.com/muscriptor/muscriptor/issues)
- The model card lists as limitations: training data "skews toward pop and Western classical", a long-tailed instrument distribution with "piano, guitar, bass, and drums most common", and "Expect errors on **dense mixes**, unusual timbres, and heavily processed audio" — [muscriptor-large model card](https://huggingface.co/MuScriptor/muscriptor-large/blob/main/README.md)
- In the training data, the "Voice" group appears in roughly **21% of tracks** (paper Fig. 2) — [arXiv:2607.08168v2](https://arxiv.org/html/2607.08168v2)
- Model card and FAQ: audio is **resampled to 16 kHz mono** before the mel front end (n_fft 2048, hop 160 → 100 Hz frames, 512 mel bins) — [muscriptor-large model card](https://huggingface.co/MuScriptor/muscriptor-large/blob/main/README.md)
- Web FAQ: "MuScriptor tends to work better on acoustic and guitar music than electronic music" and "Expect a very good starting point that you clean up in a DAW" — [Faq.tsx](https://github.com/muscriptor/muscriptor/blob/main/web/src/components/Faq.tsx)

### Inferences
- **Why the stem helps so much (mechanistic explanation for your 83% vs 37%).** Three compounding mechanisms, each individually documented:
  1. *Instrument-label ambiguity drives the autoregressive state.* The model must emit an instrument program with every note, the prologue of each chunk is teacher-forced from the previous chunk's predicted instruments (Q4), and maintainers confirm label errors compound across chunks. On a dense a-cappella mix the "which instrument is this" decision is genuinely ambiguous (voices read as `string_ensemble`, `synth_pad`, `voice`, `cello`, …), so the error source that compounds is maximally active. On a clean vocal stem it nearly vanishes.
  2. *Distribution shift.* 170k-song training set skewed to pop/Western-classical with piano/guitar/bass/drums dominant and Voice in only ~21% of tracks; "dense mixes" named as a failure mode. A 4–8 voice close-harmony mix is simultaneously dense, vocal, and timbrally homogeneous — a worst case. A demucs vocal stem at least removes the "dense mix of dissimilar instruments" axis, though not the vocal-homogeneity axis.
  3. *The 16 kHz mono mel front end* leaves relatively little spectral room to separate several voices in the same register; demucs does the separation in a higher-resolution domain first, i.e. you are front-loading work the 512-bin/16 kHz front end is poorly placed to do.
- **Model size cannot compete with this, by the authors' own numbers.** The scaling table spans only ~2 F1 points from 100M to 1.3B on onset (51.2 → 53.2) — see Q7. A preprocessing step that removes a dominant error source is expected to dwarf a 2-point architectural scaling effect, which is exactly what you measured.
- **Your small > medium > large ordering on the mix is not evidence against scaling**; it is consistent with the compounding-error regime, where a single bad chunk propagates and run-to-run outcome is dominated by whether the teacher-forced prologue goes wrong, not by capacity. Treat single-track mix comparisons between sizes as high-variance.
- **Optimal vocal stem model**: no MuScriptor-specific evidence exists. Inference from the pipeline's constraints, not from a cited benchmark: MuScriptor downsamples to 16 kHz mono anyway, so stem bandwidth above 8 kHz is irrelevant and the thing to optimise is *interference suppression in the 100 Hz–4 kHz band and absence of musical-noise artefacts*, not SDR headline numbers. Flagged explicitly as unverified for MuScriptor.
- Practical recipe implied by the above: separate → vocal stem → run with `--instruments voice` → consider also running the stem *without* `--instruments` and diffing, because instrument restriction has a documented ghost-note failure (Q3).

### Gaps
- **No measured accuracy delta for stems vs mix anywhere in the project's own materials** — your 83%/37% figure appears to be more quantitative than anything published. This is a genuine contribution, not a reproduction.
- No comparison of demucs vs UVR vs MDX-Net stem models as MuScriptor front ends, from any source.
- No documentation of whether re-upmixing a mono stem, loudness-normalising, or de-reverberating before MuScriptor changes anything.

---

## Q3. Polyphony, simultaneous voices, and per-voice separation

### Takeaway
MuScriptor outputs **one MIDI track per instrument group, never one per voice**, and its tokenization **cannot represent two simultaneous notes of the same pitch on the same instrument** — a hard structural limit that bites precisely on close harmony, where every singer collapses into the single `voice` group. The paper quantifies the cost: including such notes drops onset F1 from 60.4 to 51.8.

### Cited Findings
- Output is MT3-style note events; the 128 MIDI programs map to **36 instrument subgroups** (`MT3_FULL_PLUS`). It recovers onset, offset, pitch and instrument, and "**Does not produce velocity**" — [muscriptor-large model card](https://huggingface.co/MuScriptor/muscriptor-large/blob/main/README.md)
- "**Cannot represent two notes of the same pitch and instrument sounding at once.**" Drums are onset-only — [muscriptor-large model card](https://huggingface.co/MuScriptor/muscriptor-large/blob/main/README.md)
- Paper ablation: keeping same-instrument/same-pitch overlapping notes in the test set "lowered onset F1 from 60.4 to 51.8 and multi F1 from 48.2 to 42.0"; removing them raised scores — [arXiv:2607.08168v2](https://arxiv.org/html/2607.08168v2)
- The complete group taxonomy, from `muscriptor/tokenizer/mt3.py` — ids 0–33 plus 36: `acoustic_piano`(0), `electric_piano`(1), `chromatic_percussion`(2), `organ`(3), `acoustic_guitar`(4), `clean_electric_guitar`(5), `distorted_electric_guitar`(6), `acoustic_bass`(7), `electric_bass`(8), `violin`(9), `viola`(10), `cello`(11), `contrabass`(12), `orchestral_harp`(13), `timpani`(14), `string_ensemble`(15), `synth_strings`(16), **`voice`(17)**, `orchestra_hit`(18), `trumpet`(19), `trombone`(20), `tuba`(21), `french_horn`(22), `brass_section`(23), `soprano_and_alto_sax`(24), `tenor_sax`(25), `baritone_sax`(26), `oboe`(27), `english_horn`(28), `bassoon`(29), `clarinet`(30), `flutes`(31), `synth_lead`(32), `synth_pad`(33), `drums`(36) — [mt3.py](https://github.com/muscriptor/muscriptor/blob/main/muscriptor/tokenizer/mt3.py)
- There is exactly **one** vocal group (`voice`); no soprano/alto/tenor/bass distinction and no separate `choir` group — [mt3.py](https://github.com/muscriptor/muscriptor/blob/main/muscriptor/tokenizer/mt3.py)
- Source comment: "Notes the model still decodes into an omitted group surface as `program_<n>`" — [mt3.py](https://github.com/muscriptor/muscriptor/blob/main/muscriptor/tokenizer/mt3.py)
- MIDI writing groups notes per program: `notes_to_midi(... program_names: dict[int, str] | None ...)` where "`program_names` maps program numbers to human-readable **track names**"; gap filling groups `by_instrument[(note.program, note.is_drum)]` — [utils/midi.py](https://github.com/muscriptor/muscriptor/blob/main/muscriptor/utils/midi.py)
- Independent user verification of the track layout on a 241 s full-mix track with `large`: "output contains 6,560 notes in **8 instrument tracks**" — [muscriptor issue tracker](https://github.com/muscriptor/muscriptor/issues)
- Instrument conditioning is track-level, not segment-level: the presence list "is given as a list for the full track, not the local 5-second excerpt, so it may include instruments that are silent in that segment"; conditioning was dropped with probability 0.2 during training — [arXiv:2607.08168v2](https://arxiv.org/html/2607.08168v2)
- Measured gain from instrument conditioning (paper Table 3, real-data-only model, α=2, **oracle ground-truth instrument list at test time**): onset 51.6→53.2, frame 66.5→68.7, offset 40.1→41.0, drums 40.6→42.5, multi 38.7→40.5 — [arXiv:2607.08168v2](https://arxiv.org/html/2607.08168v2)
- Model card confirms the same conditioning in the Python API: `transcribe_to_midi` takes an `instrument_group` argument, "a space-separated string of MT3_FULL_PLUS group IDs" — [muscriptor-large model card](https://huggingface.co/MuScriptor/muscriptor-large/blob/main/README.md)
- **Instrument restriction has a documented failure mode**: issue #98 reports that selecting only "Acoustic Piano" produced "a large number of invalid/ghost notes" starting at 2:22 into the file, while "If I leave the instrument selection empty (or disable the option), the entire file converts correctly" — [issue #98](https://github.com/muscriptor/muscriptor/issues/98)
- All velocities are written at a constant value — open issue "Velocity of all notes at 100" — [issue #103](https://github.com/muscriptor/muscriptor/issues/103)

### Inferences
- **Per-voice separation cannot be requested. There is no mechanism for it.** The only axis of track separation is the 36-group instrument taxonomy, and all singers in a close-harmony ensemble belong to one group (`voice`). Voice-splitting must be done downstream — either by a separate voice-assignment pass on the resulting polyphonic track, or by transcribing per-singer stems separately and merging (not possible for a stereo commercial recording like a Swingle Singers track, where demucs gives you *one* vocal stem, not four).
- **The same-pitch/same-instrument limitation is the most severe structural problem for your material.** Close harmony is defined by voices in the same narrow register; unisons, octave doublings and voice crossings are routine. Every such event is *representationally impossible* when all voices carry program 17. The paper's 60.4→51.8 onset drop is measured on general multi-instrument music, where same-pitch collisions are comparatively rare — on a-cappella close harmony the collision rate is far higher, so the real penalty is plausibly worse.
- **A perverse upside of running on the full mix**: if the model scatters the singers across several programs (`voice`, `string_ensemble`, `cello`, `synth_pad`…), simultaneous same-pitch notes become *representable* because they land on different programs. Conversely, forcing `--instruments voice` on a stem maximises intelligibility of the instrument label while maximising same-pitch collisions. **This is a real, testable trade-off and the two configurations should be compared head to head on your excerpt** — it may be worth running the stem both with and without `--instruments voice`, and even trying a deliberately over-specified list (e.g. `voice,string_ensemble,cello,flutes`) to give the model several "slots" to spread overlapping voices across.
- The +1.6 onset F1 from instrument conditioning is an *oracle* number and is small; do not expect `--instruments` alone to move your metric much. Its real value for a cappella is suppressing spurious percussion/bass/guitar tracks, which is a precision gain, not a recall gain.
- Because velocity is constant and not predicted, no dynamics information is available for voice assignment heuristics downstream.

### Gaps
- No documented recommendation anywhere for which groups to pass for choral/a-cappella material.
- The "many invalid notes with instrument restriction" bug (#98) is open and uncharacterised — its interaction with `voice` specifically is untested by anyone.

---

## Q4. Chunk boundaries: artefacts and mitigation

### Takeaway
MuScriptor processes **strictly adjacent, non-overlapping, hard-coded 5.0-second windows with zero overlap**, and bridges them with teacher-forced "prelude" (tie-section) tokens. Maintainers confirm on the record that this trades instrument-label flapping for **compounding error**, including a documented mode where the model "becomes silent and stays this way". Overlapping windows exist only as an unmerged, default-off PR (#58). `--quantize` is not a mitigation.

### Cited Findings
- `_SEGMENT_DURATION = 5.0` in `transcription_model.py`, with the comment "**Must match the segment duration used during training / evaluation.**" — [transcription_model.py](https://github.com/muscriptor/muscriptor/blob/main/muscriptor/transcription_model.py)
- The window layout is non-overlapping and zero-padded at the end: `segment_samples = int(_SEGMENT_DURATION * _SAMPLE_RATE)`, `num_chunks = math.ceil(total_samples / segment_samples)`, `start = i * segment_samples`, `chunk = wav[:, start : start + segment_samples]`, then `F.pad` for the final short chunk — [transcription_model.py](https://github.com/muscriptor/muscriptor/blob/main/muscriptor/transcription_model.py)
- Prelude forcing mechanics: "With `prelude_forcing` (and `batch_size == 1`, so chunks generate strictly in order), every chunk after the first has its tie prologue [teacher-forced] as `(program, pitch)…tie` tokens and passed to `generate` as a [prompt]"; a "previous chunk that never emitted its tie token drops all [open notes]" — [transcription_model.py](https://github.com/muscriptor/muscriptor/blob/main/muscriptor/transcription_model.py)
- Runtime warning explicitly names the trade: `batch_size={n} disables prelude forcing, which lowers quality at chunk boundaries` — [transcription_model.py](https://github.com/muscriptor/muscriptor/blob/main/muscriptor/transcription_model.py)
- Original bug report of the seam artefact (issue #3, "Sequential decoding mode"): "the model sometimes decides to change the instrument even though the underlying audio instrument is the same, which I guess mostly happens because the model has to independently guess the prologues TIE parts too and has no method to access the previous predictions" — [issue #3](https://github.com/muscriptor/muscriptor/issues/3)
- Maintainer `adefossez` on the downside of the fix: "I think one of the down side is that **if the model becomes silent it will stay this way** but its true we could advertise it as an option to the user. It would be a lot slower but probably worth it from time to time!" — [issue #3](https://github.com/muscriptor/muscriptor/issues/3)
- Maintainer `ahnonay`: "Unfortunately this can cause the model to **accumulate errors and break on long transcriptions**. OK to include this as a default-off option" — [issue #3](https://github.com/muscriptor/muscriptor/issues/3)
- Maintainer `gabrieldemarmiesse` on the design rationale for making forcing the default: "I believe it's better to use consistently the wrong instrument, rather than being wrong sometimes, because it's easier to edit the midi later on." Also: "We currently don't batch anyway, notably because the speedup gain were small in our experiment" — [issue #3](https://github.com/muscriptor/muscriptor/issues/3)
- Maintainer explanation on a later report: "I'm pretty sure the source of this issue is 'teacher-forcing', which means the model tries to make its transcription consistent with the notes it predicted before. Otherwise it would just transcribe 5-second chunks independently. The good thing about teacher-forcing is that the model has much fewer switches between instrument labels, but the downside is **this compounding error** you describe. We might be able to find a good middle ground, #58 has a proposal." — [muscriptor issue tracker](https://github.com/muscriptor/muscriptor/issues)
- **PR #58 "Overlapping-window transcription + gzip restart criterion"** (open, author `ahnonay`): adds `--overlap` (float seconds, default 0, must be in [0,5), stride = 5 − overlap) — "Each chunk after the first is teacher-forced to replay the previous chunk's predictions over the overlap region, so notes crossing a boundary continue with **real left-context instead of being re-decoded blind**. Requires prelude forcing (hence batch_size=1)" — and `--allow-reset`, a gzip-ratio restart criterion: "Each overlapping chunk is generated twice — with and without the overlap prompt — and the un-prompted continuation is kept whenever the prompted one **collapses into degenerate/repetitive output**" — [PR #58](https://github.com/muscriptor/muscriptor/pull/58)
- PR #58 cost and author's verdict: "overlap=2.5 roughly doubles the number of windows and allow_reset doubles generation per overlapping chunk (~4× combined at 2.5 s + restart)"; "Enabling overlap+restarts **often improves coherence of transcriptions across chunk boundaries**, but it makes inference much slower… So would leave it as a default-off option" — [PR #58](https://github.com/muscriptor/muscriptor/pull/58)
- PR #58 ports an internal method: "Ports the **long-form transcription strategy explored during model development**" — i.e. the authors used overlapping windows themselves and did not ship it — [PR #58](https://github.com/muscriptor/muscriptor/pull/58)
- Documented *note-omission* failure that prelude forcing does **not** fix, reproduced on the official CLI (v0.3.0, commit `d73147e75e5b9b0c0a79ebe154587db4fd603e0c`, Windows 10, RTX 4070 Ti SUPER, `cuda:0`, float32, 240.98 s track): "exit code 0; 49/49 five-second chunks completed; generation took 339.77 s; no strict-EOS failure; output contains 6,560 notes in 8 instrument tracks. This rules out a chunk silently reaching the 2,000-token ceiling without EOS." Reporter adds the omission affects "[harm]onic parts despite strong source content", that it "may be related to the adjacent non-overlapping five-second-window behavior discussed in #58", and that "Prelude forcing from #24 was enabled and the omission still reproduced" — [muscriptor issue tracker](https://github.com/muscriptor/muscriptor/issues)
- Per-chunk generation budget is a **2,000-token ceiling**, surfaced by `--strict-eos`; failures otherwise log as `chunk {i} (seek={t}s) …` warnings — [muscriptor issue tracker](https://github.com/muscriptor/muscriptor/issues), [transcription_model.py](https://github.com/muscriptor/muscriptor/blob/main/muscriptor/transcription_model.py)

### Inferences
- **Your observed 5-second chunking is exactly right and is not configurable at HEAD.** 5.0 s is tied to the training segment length, so simply enlarging the window is not an option — it would be out of distribution. "Longer windows" is not a usable mitigation.
- **The available mitigations, in order of expected value:**
  1. Keep `--prelude-forcing` (default) and `--batch-size 1` (default). Never pass `--batch-size > 1` on accuracy-critical runs — it is purely a throughput trade and the code says it lowers boundary quality.
  2. Pass `--strict-eos` on every run as a *diagnostic*: it converts silent chunk failures into hard errors, so you learn whether a seam dropout was a budget failure or a model failure. Cheap, no accuracy cost.
  3. Install PR #58 from source and use `--overlap 2.5 --allow-reset`. This is the authors' own long-form method, it is the only documented fix for seam artefacts, and the restart criterion specifically targets the "model goes degenerate/silent and stays that way" mode that maintainers named. Cost ~4× inference time. For a short a-cappella excerpt on a 1.3B model this is likely affordable and is the highest-leverage experiment available after stem separation.
  4. Deliberately re-run with a time offset (e.g. pad 2.5 s of silence at the head) and merge/vote across the two runs. This is a poor-man's overlap that needs no patched code, since the window grid is a fixed `i * 5 s` from sample zero. Not documented by the project — my own suggestion.
- **Silence-induced collapse is a specific risk for close-harmony recordings** with breath gaps and fermata releases: a chunk that lands on a rest can emit nothing, and the maintainer-confirmed mode is that forced decoding then stays silent. This is a plausible second-order explanation for a drop in matched notes that is *not* fixed by better audio, and `--allow-reset` is the designed countermeasure.
- The "harmonic parts omitted despite strong source content" report, reproduced on the official CLI with prelude forcing on, is the closest published analogue to a close-harmony failure — sustained harmony parts are exactly what goes missing.

### Gaps
- No quantitative measurement of seam artefact rate, and no measured accuracy gain from PR #58's overlap (author reports only "often improves coherence").
- Whether `--overlap` in PR #58 has since been merged or renamed after my sources were read — verify at HEAD before relying on the flag name.

---

## Q5. Determinism, seed, temperature

### Takeaway
With default settings MuScriptor is **deterministic**: greedy argmax decoding, no sampling, and independent user verification of bit-identical note output across two code paths. There is **no `--seed` flag**, and the sampling code path is *not* seedable in practice — so `--sampling` makes runs irreproducible. Determinism is also conditional on device and dtype.

### Cited Findings
- Paper: "Inference uses **argmax decoding** over the autoregressive token output" — [arXiv:2607.08168v2](https://arxiv.org/html/2607.08168v2)
- Model card: "Decoding is **greedy (argmax) by default**, with optional classifier-free guidance (CFG)" — [muscriptor-large model card](https://huggingface.co/MuScriptor/muscriptor-large/blob/main/README.md)
- CLI: `--sampling` is opt-in and off by default; `--temperature` default 1.0 "only with `--sampling`"; `--beam-size` default 1 — [main.py](https://github.com/muscriptor/muscriptor/blob/main/muscriptor/main.py)
- **There is no `--seed` option** anywhere in the CLI's flag list — [main.py](https://github.com/muscriptor/muscriptor/blob/main/muscriptor/main.py)
- In `utils/sampling.py`, `multinomial()` accepts an optional `generator=None`, but `sample_from_probs`, `sample_top_k` and `sample_top_p` all call it **without** passing a generator, and `sample_stratified` draws with `torch.rand_like(probs_special_temp)` — neither is seeded from a user-controllable generator — [utils/sampling.py](https://github.com/muscriptor/muscriptor/blob/main/muscriptor/utils/sampling.py)
- Independent empirical determinism check: a user compared the official CLI output against a second path consuming `model.transcribe(...)` with "greedy decoding, `batch_size=1`, `beam_size=1`, and `prelude_forcing=True`". Result: "The application output **also has 6,560 notes in the same 8 tracks**. A note-by-note comparison found **identical instrument name, MIDI program, drum flag, pitch, and ordering**. Timing differs only by a uniform [offset]" — [muscriptor issue tracker](https://github.com/muscriptor/muscriptor/issues)
- Dtype changes results: issue #3's reporter noted "I used fp16 for both, so it could differ slightly from the fp32 result" — [issue #3](https://github.com/muscriptor/muscriptor/issues/3)
- `--dtype` default is float32 off MPS, so the default CPU/CUDA path is the higher-precision one — [main.py](https://github.com/muscriptor/muscriptor/blob/main/muscriptor/main.py)

### Inferences
- **For reproducible A/B testing of your preprocessing variants, do nothing special** — the defaults (greedy, batch 1, prelude forcing, float32) are deterministic, so any difference you measure between mix and stem is signal, not sampling noise. Your 83% vs 37% result is therefore not attributable to run-to-run variance.
- **Pin `--dtype float32` and `--device` explicitly** in any comparison run, since both change numerics. Comparing a float16 GPU run against a float32 CPU run is not a clean A/B.
- **Do not use `--sampling` for accuracy work**: it is unseedable in the current code, so results are neither reproducible nor comparable. If you ever want sampling-based ensembling (e.g. decode N times at τ≈0.75, the paper's RL sampling temperature, and keep notes that appear in a majority), you would have to patch a generator through `sample_from_probs` yourself.
- Residual nondeterminism risk on GPU comes from nondeterministic CUDA/ROCm kernel reductions, not from the model's decoding policy. On CPU this is not a concern.

### Gaps
- No author statement anywhere explicitly claiming determinism — the finding is assembled from the decoding method plus one user's bit-comparison.
- No test of run-to-run determinism on the same hardware across repeated identical invocations (the cited comparison was across two *code paths*, same machine).

---

## Q6. Known failure modes: sustained notes, vibrato, portamento, ornaments, octave errors

### Takeaway
**Offsets are the model's documented weak point** (offset F1 49.0 vs frame 72.4), note *fragmentation* of sustained material is a reported community artefact, and the model card names choral music specifically as having degraded onset/offset precision. **Vibrato, portamento, ornaments and octave errors are not discussed in any source I found** — a real documentation gap, not an absence of the problem.

### Cited Findings
- Model card limitations, verbatim themes: "Onset and offset precision is lower for some styles, such as **choral music**. Offsets are inherently harder than onsets." Also: "Rare instruments and underrepresented genres may be less reliable"; "Expect errors on dense mixes, unusual timbres, and heavily processed audio"; "The 36-group taxonomy limits instrument granularity" — [muscriptor-large model card](https://huggingface.co/MuScriptor/muscriptor-large/blob/main/README.md)
- Paper: "Offset F1 is consistently the weakest note-level metric (for example, 49.0 offset vs 73.3 frame in the full model)" — [arXiv:2607.08168v2](https://arxiv.org/html/2607.08168v2)
- Paper on choral onsets/offsets: the authors attribute the low Dagstuhl ChoirSet onset (14.4) and offset (11.5) scores to "the difficulty of annotating precise note boundaries in choral music" — [arXiv:2607.08168v2](https://arxiv.org/html/2607.08168v2)
- Paper on sustained/overlapping notes: "Notes that overlap with another note of the same instrument and pitch are a problem. The tokenization cannot represent them." Including them costs onset F1 60.4→51.8, multi 48.2→42.0 — [arXiv:2607.08168v2](https://arxiv.org/html/2607.08168v2)
- Community artefact on sustained material: an isolated stem gives "**less note 'fragmentation'**" than the mix — i.e. on mixes, held notes are broken into multiple shorter notes — [muscriptor issue tracker](https://github.com/muscriptor/muscriptor/issues)
- The `--fill-gaps` flag exists specifically to repair this at the notation level: "Hold notes on until the next note of their instrument when the silence in between is at most this many beats, **to avoid spurious rests in notation software**" — [main.py](https://github.com/muscriptor/muscriptor/blob/main/muscriptor/main.py)
- Instrument-label flapping on sustained identical timbre (issue #3): "the model sometimes decides to change the instrument even though the underlying audio instrument is the same" — [issue #3](https://github.com/muscriptor/muscriptor/issues/3)
- Documented whole-passage omission: harmonic parts omitted "despite strong source content", reproduced on the official CLI with prelude forcing enabled and all 49 chunks completing without EOS failure — [muscriptor issue tracker](https://github.com/muscriptor/muscriptor/issues)
- Tempo/notation caveat: README states "rubato recordings will still work noticeably worse" for sheet music — [README](https://github.com/muscriptor/muscriptor)
- Open issues reflecting other quality complaints: "acoustic piano not sounding!" (#118), "Velocity of all notes at 100" (#103), "Wrong trap" / "wrong trap 2" (#106, #107), "website bug - too many instruments playback" (#126) — [muscriptor issues](https://github.com/muscriptor/muscriptor/issues)
- `--beat-scale` exists precisely because the *tempo* is prone to octave-type (double/half) errors: "2 if the detected tempo is half what it should be, 0.5 if double" — [main.py](https://github.com/muscriptor/muscriptor/blob/main/muscriptor/main.py)

### Inferences
- **The dominant failure shape for your material is "right pitches, wrong boundaries."** Dagstuhl ChoirSet frame F1 80.7 against onset F1 14.4 is a ~66-point gap: the model knows which pitches are sounding and when approximately, but segments them into notes badly. Practical consequences: (a) an interval-sequence metric computed from *onset-ordered note lists* will be penalised heavily by spurious splits and merges, so part of your 17% residual error on the stem may be segmentation rather than pitch error; (b) consider scoring your output on a frame/pitch-set basis as well, to separate the two error classes — you may find MuScriptor's pitch content on the stem is considerably better than 83%.
- **Fragmentation is the specific mechanism to attack.** Sustained close-harmony notes are the model's hardest case *and* the case `--fill-gaps` repairs. Try `--fill-gaps 0.25` and `0.5`. Caveat from Q1: on a single merged `voice` track, fill-gaps extends a note until the *next note of the same program*, which on dense harmony can over-sustain; evaluate, don't assume.
- **Vibrato and portamento are untested in public.** Mechanistically, the 100 Hz-frame / 512-bin mel front end at 16 kHz gives ±~1 semitone resolution in the relevant register, so wide operatic vibrato is a plausible source of spurious note splits or pitch jitter — but I found **no source** confirming this for MuScriptor, and it should be labelled a hypothesis. The Swingle Singers' comparatively straight, instrumental vocal style is probably favourable here, which may be part of why your stem result was as high as 83%.
- **Octave errors: no evidence either way.** The only documented octave-type error in the project is in *tempo* detection, not pitch. I searched the issue tracker for octave reports and found none.

### Gaps
- **No source discusses pitch octave errors, vibrato, portamento, or ornaments** (trills, mordents, slides) for MuScriptor. These questions are genuinely unanswered in the literature and community material.
- No breakdown of whether choral onset errors are splits, merges, or shifts.
- No ablation of `--fill-gaps` effect on measured accuracy.

---

## Q7. Published benchmark numbers

### Takeaway
The paper publishes instrument-agnostic mir_eval F1 on a 372-track held-out set plus six per-dataset benchmarks, including **two directly relevant to you: Dagstuhl ChoirSet (choir) and Bach10 (4-part Bach)**. The headline result is a large win over YourMT3+ overall, but MuScriptor is *beaten* by YourMT3+ on choral and Bach onsets. Model-size scaling is worth only ~2 F1 points from small to large.

### Cited Findings
- Headline, D_Test (372 held-out multi-instrument tracks, mir_eval instrument-agnostic F1): YourMT3+ (YPTF.MoE+Multi, noPS) onset 32.52 / frame 45.54 / offset 17.79 / drums 41.4 / multi 21.9, vs **MuScriptor 1.3B onset 60.4 / frame 72.4 / offset 48.6 / drums 49.6 / multi 47.8** — [muscriptor-large model card](https://huggingface.co/MuScriptor/muscriptor-large/blob/main/README.md), [arXiv:2607.08168v2](https://arxiv.org/html/2607.08168v2)
- Training-stage ablation (paper Table 1, 1.3B): Synth only α=1 → onset 26.1 / frame 51.3 / offset 14.2 / drums 23.1 / multi 15.2; Synth only α=2 → 34.5 / 48.9 / 16.1 / 21.0 / 16.2; Synth+Real α=1 → 52.5 / 69.4 / 42.0 / 44.7 / 41.7; Synth+Real α=2 → 54.4 / 69.3 / 42.3 / 43.3 / 41.6; **Synth+Real+RL α=1 → 60.4 / 73.3 / 49.0 / 50.2 / 48.2**; Synth+Real+RL α=2 → 60.4 / 72.4 / 48.6 / 49.6 / 47.8 — [arXiv:2607.08168v2](https://arxiv.org/html/2607.08168v2)
- **Per-dataset (paper Table 2, MuScriptor 1.3B all stages, α=1), the two vocal/polyphonic-counterpoint rows:**
  - **Dagstuhl ChoirSet** — YourMT3+: onset 22.3 / frame 51.0 / offset 10.8 / multi 2.6. **MuScriptor: onset 14.4 / frame 80.7 / offset 11.5 / multi 11.5** — [arXiv:2607.08168v2](https://arxiv.org/html/2607.08168v2)
  - **Bach10** — YourMT3+: onset 59.8 / frame 66.0 / offset 48.0 / multi 26.4. **MuScriptor: onset 43.1 / frame 85.0 / offset 36.0 / multi 34.7** — [arXiv:2607.08168v2](https://arxiv.org/html/2607.08168v2)
- Other per-dataset rows (YourMT3+ vs MuScriptor, onset/frame/offset/drums/multi): PHENICX-Anechoic 56.7/58.9/18.7/–/12.2 vs 56.1/74.6/32.6/–/25.7; RWC-P 36.1/51.6/20.6/36.5/19.1 vs 46.1/61.2/25.6/42.1/25.6; RWC-C (classical) 71.7/71.3/44.3/8.7/40.5 vs 67.7/70.5/36.9/23.7/36.0; RWC-G 36.9/49.4/20.5/25.6/17.2 vs 44.7/58.7/24.4/29.2/23.7; RWC-J (jazz) 52.9/57.2/31.1/30.6/26.4 vs 59.4/62.7/33.9/31.3/31.8; RWC-R 46.1/61.5/28.6/51.3/23.1 vs 47.1/68.6/24.8/36.5/20.3 — [arXiv:2607.08168v2](https://arxiv.org/html/2607.08168v2)
- **Model-size scaling (paper Table 4, trained on real data only, α=2 — so absolute numbers are below the shipped full-pipeline models):** 60M → onset 47.7 / frame 65.7 / offset 35.3 / drums 39.8 / multi 35.2; **100M (small) → 51.2 / 67.2 / 38.7 / 41.5 / 38.2; 300M (medium) → 52.4 / 68.0 / 40.3 / 42.0 / 39.7; 1.3B (large) → 53.2 / 68.7 / 41.0 / 42.5 / 40.5** — [arXiv:2607.08168v2](https://arxiv.org/html/2607.08168v2), also reproduced on the [model card](https://huggingface.co/MuScriptor/muscriptor-large/blob/main/README.md)
- Instrument-conditioning ablation (Table 3, real-data-only, α=2): off → 51.6/66.5/40.1/40.6/38.7; on → 53.2/68.7/41.0/42.5/40.5 — [arXiv:2607.08168v2](https://arxiv.org/html/2607.08168v2)
- Input-representation ablation (Table 5, 300M, real-data-only, α=2): mel-spectrogram 52.4/68.0/40.3/42.0/39.7; magnitude CQT 51.7/67.5/39.8/37.2/38.2; Encodec 39.7/58.0/27.5/37.9/28.9; MERT 48.5/63.9/36.4/43.1/36.8 — [arXiv:2607.08168v2](https://arxiv.org/html/2607.08168v2)
- Training pipeline: synthetic pre-training (D_Synth), fine-tuning on real audio (D_Real), RL post-training (D_RL); 170k songs "spanning classical music to heavy metal" per the web FAQ — [arXiv:2607.08168](https://arxiv.org/abs/2607.08168), [Faq.tsx](https://github.com/muscriptor/muscriptor/blob/main/web/src/components/Faq.tsx)
- Model dimensions: small 103M (14 layers, dim 768), medium 307M (24 layers, dim 1024), large 1.4B (48 layers, dim 1536, 24 heads). README: small "Practical on CPU-only machines", medium "Default speed/accuracy trade-off", large "Most accurate; really wants a GPU" — [README](https://github.com/muscriptor/muscriptor), [model card](https://huggingface.co/MuScriptor/muscriptor-large/blob/main/README.md)

### Inferences
- **The scaling table is the quantitative answer to "why did stem separation beat model size".** Small→large buys 2.0 onset F1 points and 1.5 frame points (51.2→53.2, 67.2→68.7) — roughly 4% relative. No plausible reading of these numbers supports model size moving a metric from 37% to 83%. Your conclusion that preprocessing dominates is fully consistent with the authors' own ablations.
- **Dagstuhl ChoirSet is the single best proxy for your task, and it is MuScriptor's worst published dataset.** Onset F1 14.4 is the lowest number in the entire paper, and MuScriptor is *worse than the YourMT3+ baseline* there (22.3). Simultaneously its frame F1 (80.7) is the second-highest in the table. Calibration: expect excellent pitch content and poor note segmentation on a cappella, and set expectations for any onset-sensitive metric accordingly.
- **Bach10 is the second-best proxy** (4-part Bach chorale counterpoint) and shows the same signature: frame 85.0 but onset 43.1, with YourMT3+ ahead on both onset (59.8) and offset (48.0). For *authentic Bach notes* specifically — your evaluation target — this is the most directly relevant published number in existence, and it suggests a ceiling well below general-purpose performance on onset-aligned comparison.
- **Consider YourMT3+ as a complementary second opinion** for your specific material: it beats MuScriptor on choral onsets and on Bach10 onsets/offsets, so an ensemble or cross-check is defensible. This is a direct reading of Table 2, not a tested recommendation.
- **Nothing in the benchmarks is run on separated stems**, so all published numbers are full-mix numbers. Your stem-based 83% is outside the regime the paper measures, which is why no published figure predicts it.

### Gaps
- No note-level F1 published for any a-cappella or close-harmony vocal-ensemble recording (Dagstuhl ChoirSet is multi-track choir recordings, and the paper gives no detail on how it was mixed for input).
- No benchmark of the three released (full-pipeline) checkpoints against each other — the scaling table uses real-data-only variants, so the shipped small/medium/large gap is unmeasured.
- No published onset-tolerance window used by the mir_eval scoring (standard is 50 ms, but not stated in the sources I read).

---

## Q8. Hardware: Windows + WSL, CPU, Radeon RX 580 8 GB (no fp16/coopmat)

### Takeaway
MuScriptor's device auto-detection recognises **only CUDA and Apple MPS** — there is no ROCm/Vulkan path, so an RX 580 is reachable only via a torch build that presents itself as `cuda`. Expect to run **CPU, float32**, where decode is host-bound rather than GPU-bound anyway. A documented `--dtype` bug means float16 does *not* reduce peak load-time memory.

### Cited Findings
- `muscriptor/accelerator.py` auto-detection is CUDA-then-MPS only: `return torch.cuda.is_available() or _mps_available()`, and MPS is gated on `platform.machine() == "arm64"`. The comment notes torch ≤2.2 "also reports MPS as available on Intel Macs with AMD GPUs, a backend that was never solid and has since been abandoned" — [accelerator.py](https://github.com/muscriptor/muscriptor/blob/main/muscriptor/accelerator.py)
- `--device` accepts arbitrary strings ("'auto', 'cpu', 'cuda', 'cuda:0', 'mps', …"), so an explicit device can be forced past auto-detection — [main.py](https://github.com/muscriptor/muscriptor/blob/main/muscriptor/main.py)
- Default dtype is **float32** on anything that is not MPS — [main.py](https://github.com/muscriptor/muscriptor/blob/main/muscriptor/main.py)
- **Open memory bug #122**: "The large model can't load on a 10GB RTX 3080 because `--dtype` is applied after loading the model on gpu" — "I cant load the model beacuse the F32 -> F16 transformation is applied on the gpu", reproduced with `uvx muscriptor serve --model large --dtype float16` — [issue #122](https://github.com/muscriptor/muscriptor/issues/122)
- Decode is host-bound, not GPU-bound. From a detailed profiling report: "GPU utilization averaged 33.1% and reached only 45% at maximum; average GPU power was 48.9 W against a 450 W limit, and **peak CUDA memory allocation was about 2.21 GiB**." One warmed 5-second chunk (~100 autoregressive tokens) recorded 27,203 `cudaLaunchKernel`, 5,167 `cudaMemcpyAsync` and 209 `cudaStreamSynchronize` calls; "the GPU repeatedly waits for Python/PyTorch eager-mode autoregressive scheduling, kernel launches, and synchronization on the host" — [muscriptor issue tracker](https://github.com/muscriptor/muscriptor/issues)
- Consequence reported by the same user: "the same application, song, and Medium configuration completes in about 40 s on an i9-13900HX / DDR5 / RTX 4060 Laptop system: **the weaker GPU can outperform the RTX 4090** when the per-token host path is the limiting resource" — [muscriptor issue tracker](https://github.com/muscriptor/muscriptor/issues)
- Measured wall time for the large model: 240.98 s of audio = 49 chunks, `--model large --device cuda:0 --dtype float32 --batch-size 1 --beam-size 1 --prelude-forcing --strict-eos --detect-tempo false` → "generation took 339.77 s" — [muscriptor issue tracker](https://github.com/muscriptor/muscriptor/issues)
- README install/runtime notes: `uvx muscriptor serve`; **Windows with GPU needs `uvx --torch-backend=cu128 muscriptor serve`**; sheet-music export requires MuseScore 4+ with `$MUSCRIPTOR_MUSESCORE` for non-standard locations; "if you install with pip/uv instead, use Python 3.10–3.12" — [README](https://github.com/muscriptor/muscriptor)
- Web FAQ on supported hardware: "It runs on NVIDIA GPUs, on Apple Silicon via Metal, and **on CPU with the small model**" — [Faq.tsx](https://github.com/muscriptor/muscriptor/blob/main/web/src/components/Faq.tsx)
- Weights cache in the HuggingFace cache (`hub`, or `HF_HOME`); plain `http(s)://` weights go to `muscriptor`. Access is gated — accept the licence then `uvx hf auth login` or set `HF_TOKEN` — [model card](https://huggingface.co/MuScriptor/muscriptor-large/blob/main/README.md), [README](https://github.com/muscriptor/muscriptor)
- Alternative if local inference is impractical: a community HF Space exists, recommended by a user in the issue tracker — `huggingface.co/spaces/hugging-apps/muscriptor-music-transcription` — [muscriptor issue tracker](https://github.com/muscriptor/muscriptor/issues)

### Inferences
- **The RX 580 is effectively unusable for MuScriptor and you lose very little by ignoring it.** No ROCm path exists in `accelerator.py`; gfx803 is in any case long out of official ROCm support (my own knowledge, not a cited MuScriptor source); and the profiling data shows decode is dominated by host-side Python/eager overhead at ~33% GPU utilisation, so even a working GPU path would deliver far less than the FLOPS ratio suggests. **Run `--device cpu --dtype float32`.**
- **The absence of fp16 is not a real loss**: float32 is already the non-MPS default, the project's own accuracy numbers are float32, and issue #122 shows `--dtype float16` does not even reduce peak load memory because the cast happens after the move to device. On CPU, float32 is also the fast path.
- **Memory budget for CPU**: large is 1.4B parameters ≈ 5.6 GB at float32 plus activations and KV cache — tight but feasible in system RAM (not the 8 GB of VRAM, which is irrelevant on the CPU path). Since you already got large running, this is confirmed empirically on your side.
- **Expect roughly 1.4× real-time or worse for large even on a fast CUDA GPU** (339.77 s of generation for 241 s of audio), so budget CPU runs at several times that. This makes the ~4× cost of PR #58's `--overlap 2.5 --allow-reset` painful on a full track — apply it to a short excerpt first, or to the stem only.
- Practical consequence for experiment design: since you are CPU-bound and deterministic, run the A/B matrix on a **30–60 s excerpt** of the Swingle Singers track rather than the whole piece, and only confirm the winner on the full track.

### Gaps
- No report anywhere of anyone running MuScriptor on ROCm or on an AMD GPU; no benchmark of CPU-only wall time for medium or large.
- Issue #122 is open with no fix or workaround posted; whether a pre-load dtype cast workaround exists is undocumented.

---

## Consolidated recommended configuration (synthesis, not a cited recipe)

Baseline accuracy-first command for a demucs vocal stem on CPU:

```
muscriptor transcribe vocals.wav \
  --model large \
  --device cpu --dtype float32 \
  --batch-size 1 --prelude-forcing \
  --cfg-coef 1.0 \
  --strict-eos \
  --detect-tempo false \
  --no-quantize \
  -o out.mid
```

Then the ranked list of levers still untested on your material, highest expected value first:
1. **PR #58 `--overlap 2.5 --allow-reset`** (install from the PR branch) — the authors' own long-form method; targets the one documented seam/collapse mechanism; ~4× slower.
2. **`--instruments voice` vs unrestricted vs over-specified list** (`voice,string_ensemble,cello,flutes`) — tests the same-pitch-collision vs instrument-label trade-off identified in Q3. Watch for issue #98's ghost notes.
3. **`--beam-size 2`/`4`** — undocumented, untested, free of the CFG caveat.
4. **`--fill-gaps 0.25`/`0.5`** — targets the documented fragmentation artefact on sustained notes.
5. **Half-window offset re-run and merge** — poor-man's overlap, no patching needed.
6. **Score on frame/pitch-set as well as interval sequence** — the Dagstuhl/Bach10 onset-vs-frame gap suggests your residual error is partly segmentation, which changes what you should optimise.
7. **Cross-check with YourMT3+**, which beats MuScriptor on choral and Bach10 onsets.
