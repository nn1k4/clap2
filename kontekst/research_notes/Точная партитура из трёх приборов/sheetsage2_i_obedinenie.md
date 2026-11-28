# SheetSage2: real per-output accuracy, limits, and recipes for merging its harmony/key/beat with an external MIDI transcription

Scope note: all numbers below are from the official SheetSage2 model card and its technical report
(arXiv 2610.05336), the original Sheet Sage paper (Donahue/Thickstun/Liang, ISMIR 2022, arXiv 2212.01884),
the sheetsage GitHub README, and the Harte et al. 2005 chord-syntax paper. Where a claim is my reasoning
rather than a source statement, it is in **Inferences**.

## Q1. Exactly which outputs does SheetSage2 produce, and what is the benchmarked accuracy of each?

### Takeaway
SheetSage2 is strong on key (≈76–78), downbeats (80–93 F1), beats (86–93 F1) and structure (≈80), moderate on
melody (67–83 F1 with offsets *and octaves ignored*), and highly genre-dependent on chords: 90.1 maj/min on pop
but only 64.5 maj/min on the jazz benchmark (JAAH). Melody is the weakest output in absolute musical terms because
its metric is the most forgiving one in the table.

### Cited Findings
- Output files: `score.abc` (melody + chord accompaniment), `transcription.mid`, `melody_vocal.mid`,
  `melody_instrumental.mid`, `chords.mid`, `events.json` plus `*.lab` timed annotations (chord LAB + key labels),
  optional tensors (logits, scores, embeddings, all 24 MERT layers), optional renders (piano WAV; PDF/SVG/PNG sheet) — [SheetSage2 model card](https://huggingface.co/m-a-p/SheetSage2)
- Model is adapters on **MERT-v2-FullSong**; 57.2M params in the safetensors file (F32); benchmarks run in BF16;
  weights are **CC BY-NC 4.0**; requires Python 3.10/3.11 and FFmpeg 6.1 with shared libs; access gated behind
  sign-in to both the repo and the MERT-v2 parent — [SheetSage2 model card](https://huggingface.co/m-a-p/SheetSage2)
- Benchmark table, `SheetSage2-AR` vs `SheetSage1` vs best prior specialist (all %, higher better). Beat/downbeat
  F1 uses 70 ms tolerance; melody F1 uses 50 ms onset tolerance — [SheetSage2 model card](https://huggingface.co/m-a-p/SheetSage2):

  | Task | Dataset | Metric | SheetSage1 | specialist | SheetSage2-AR |
  |---|---|---|---|---|---|
  | Beat | GTZAN | F1 | 86.07 | 89.01 (Beat This!) | 86.27 |
  | Beat | osu2017 | F1 | 91.80 | 89.19 (Beat This!) | 93.01 |
  | Downbeat | GTZAN | F1 | 64.65 | 78.28 (Beat This!) | 80.45 |
  | Downbeat | osu2017 | F1 | 83.47 | 85.90 (Beat This!) | 92.90 |
  | **Key** | GiantSteps | Score | 43.89 | 72.09 (S-KEY) | **77.73** |
  | **Key** | GTZAN | Score | 54.56 | 74.43 (S-KEY) | **75.77** |
  | Chord | osu2017 | Maj/min | 79.82 | 86.55 (ChordFormer) | 90.08 |
  | Chord | Chords1217 | Maj/min | 72.98 | 83.94 (ChordFormer) | 83.81 |
  | **Chord** | **JAAH (jazz)** | Maj/min | 39.77 | 59.45 (ChordFormer) | **64.50** |
  | Structure | HarmonixSet | Accuracy | n/a | 80.03 (SongFormer) | 80.51 |
  | Structure | HarmonixSet | F1 @ 0.5 s | n/a | 70.63 (SongFormer) | 67.96 |
  | Structure | HarmonixSet | F1 @ 3 s | n/a | 79.50 (SongFormer) | 82.86 |
  | Melody | RWC-Pop | Vocal F1 | 62.71 | n/a | 82.51 |
  | Melody | RWC-Pop | Full F1 | 64.02 | n/a | 75.29 |
  | Melody | Rock Corpus | Vocal F1 | 49.19 | n/a | 67.08 |

- The card claims AR has the highest point estimate on 12 of 15 benchmark–metric pairs, and explicitly notes
  bold marks **point estimates, not statistical significance** — [SheetSage2 model card](https://huggingface.co/m-a-p/SheetSage2)
- On JAAH the intermediate variant scores: madmom 51.24, ChordFormer 59.45, SheetSage2-Prober 62.94,
  SheetSage2-AR 64.50 — [SheetSage2 technical report](https://arxiv.org/html/2610.05336v1)
- **Melody metric is doubly forgiving**: melody F1 "ignores offsets and octaves", and the report states reference
  octaves are unreliable so octave errors are not penalised — [SheetSage2 technical report](https://arxiv.org/html/2610.05336v1)
- Other evaluation caveats stated in the report: beat/downbeat scoring ignores events before 5 s; only the
  **longest key segment** is scored when the prediction contains key changes; Hooktheory overlaps the training
  data and is not held out; the madmom chord baseline overlaps Chords1217; ChordFormer was run with released
  ensemble/per-track models rather than one fixed model — [SheetSage2 technical report](https://arxiv.org/html/2610.05336v1)
- There is **no time-signature accuracy benchmark anywhere** in the card or the report. Meter is only evaluated
  indirectly, through downbeat F1 — [SheetSage2 model card](https://huggingface.co/m-a-p/SheetSage2); [technical report](https://arxiv.org/html/2610.05336v1)
- The model card has **no dedicated limitations section**; it only notes that long songs are processed in
  overlapping windows and that recent fixes changed chord and key spelling without changing weights — [SheetSage2 model card](https://huggingface.co/m-a-p/SheetSage2)

### Inferences
- Ranked by trustworthiness for a downstream score: **key > downbeats/beats > structure > chords (pop) >
  chords (jazz) > melody**. The user's field observation (harmony/key usable, melody not) is consistent with the
  published numbers once you adjust for the metric: 67–83 "melody F1" is measured with octave errors and all
  note offsets forgiven, so it does not bound interval or rhythm accuracy at all. A 37% interval match is not in
  contradiction with an 82.5 melody F1 — they measure almost disjoint things.
- Because chord scoring on *every* benchmark is **maj/min reduced** (sevenths, sixths, suspensions and
  inversions all collapsed to major or minor), the full-vocabulary accuracy is necessarily lower than the
  published figure on all datasets, including the 90.08 pop number.

### Gaps
- No published full-vocabulary (MIREX "sevenths" / "sevenths-inv") chord score for SheetSage2; only maj/min.
- No chord *segmentation* metric (e.g. under/over-segmentation) published, which matters for 115 chords.
- No per-output accuracy for `events.json` fields beyond the tasks tabulated above.

## Q2. Is SheetSage2 (and Sheet Sage) a lead-line-only system? Behaviour on a-cappella vocal ensembles?

### Takeaway
Yes, unambiguously single-line by design: the original paper defines the task as producing a **monophonic
(non-overlapping)** note sequence for the *dominant* melody, and SheetSage2 keeps one pitched onset per grid
step per track. Critically, the original paper names "**layered harmonies**" and "quieter vocals" as its specific
failure modes — which is a near-exact description of an a-cappella vocal ensemble.

### Cited Findings
- Task definition, verbatim: "melody transcription refers to the task of converting a music recording into a
  **monophonic (non-overlapping) sequence of notes** which constitute its **dominant melody**" — [Donahue et al. 2022, §3](https://arxiv.org/abs/2212.01884)
- Melody is formally an ordered sequence of onset–pitch pairs with strictly increasing onsets
  (`t_i < t_j if i < j`) — i.e. simultaneities are not representable — [Donahue et al. 2022, §3](https://arxiv.org/abs/2212.01884)
- Documented failure modes of the original Sheet Sage: "the system occasionally struggles, especially with
  **quieter vocals, layered harmonies, unusual time signatures, or poor intonation**" — [Donahue et al. 2022, §7](https://arxiv.org/abs/2212.01884)
- Sheet Sage is "limited to fixed time and key signatures due to limitations of its downbeat detection and key
  estimation modules" — [Donahue et al. 2022, §7](https://arxiv.org/abs/2212.01884)
- Training data is HookTheory TheoryTab: 50 h, artist-stratified 8:1:1 split, "skew towards pop and rock but
  many other genres are represented including EDM, jazz, and even classical" — [Donahue et al. 2022, §4](https://arxiv.org/abs/2212.01884)
- The HookTheory annotation interface uses a **relative octave system**, so "there is no way to reliably map
  annotations to a ground truth octave"; the released melodies therefore carry only relative octave information — [Donahue et al. 2022, §4](https://arxiv.org/abs/2212.01884)
- SheetSage2 melody decoding: each melody onset carries a MIDI pitch and a **source track** — Track 0 = vocal
  melody, Track 1 = instrumental melody; a vocal-or-full hint conditions the model, and decoding uses a single
  categorical distribution per grid position (one pitched onset per step, with an optional duration token in the
  next step; absent duration = one sixteenth) — [SheetSage2 technical report](https://arxiv.org/html/2610.05336v1)
- `melody_only=True` keeps vocal and instrumental melodies and omits chords from the ABC and playback MIDI — [SheetSage2 model card](https://huggingface.co/m-a-p/SheetSage2)
- SheetSage2's own stated target domain: "popular music with a steady beat"; explicitly **not** designed for
  classical music, "which often needs several voices and expressive tempo", nor for free-rhythm music;
  notes lie on a sixteenth-note grid so triplets and finer subdivisions are only approximated; 12-TET assumed — [SheetSage2 technical report](https://arxiv.org/html/2610.05336v1)
- The SheetSage2 report does **not** mention a cappella or vocal-ensemble recordings at all; polyphony is
  discussed only in the classical-music context — [SheetSage2 technical report](https://arxiv.org/html/2610.05336v1)

### Inferences
- An a-cappella vocal ensemble singing Bach is the intersection of four of Sheet Sage's named weaknesses:
  layered harmonies, several simultaneous voices, classical repertoire, and (for the Swingle Singers) no
  percussive onset cues for the beat tracker. The architecture cannot represent the material: there is one
  categorical slot per sixteenth, so a four-voice texture must be collapsed to one line, and the model has no
  training signal for which of four equally salient contrapuntal voices is "dominant". The 19 lost notes in 25 s
  and 37% interval match are the expected behaviour of a saliency-based single-line decoder on imitative
  counterpoint, not a bug.
- Because the melody training targets have no absolute octave, the output octave is arbitrary by construction.
  Any melody from SheetSage2 should be treated as octave-unspecified before comparison with a reference.
- The vocal/instrumental track split is a 2-class *source* hint, not a voice separator. On a-cappella material
  everything is vocal, so Track 1 (instrumental) is likely to be empty or to contain spurious content — which
  also means the `melody_only=True` cover workflow buys nothing here.

### Gaps
- I found **no study measuring chord recognition accuracy specifically on a-cappella vocal ensembles**. The
  closest resource is the [Dagstuhl ChoirSet](https://www.audiolabs-erlangen.com/content/resources/MIR/00_2020-DagstuhlChoirSet/2020_RosenzweigCWSGM_DagstuhlChoirSet_TISMIR_ePrint.pdf)
  multitrack a-cappella choral dataset, created precisely because research data for polyphonic vocal music was
  lacking — but no SheetSage-class evaluation on it exists that I could find.
- No published SheetSage2 numbers on any choral/a-cappella benchmark.

## Q3. Pipeline internals: Donahue's original vs what SheetSage2 changes

### Takeaway
Sheet Sage 1 was a pipeline of four independent parts (madmom beats → Jukebox-feature melody Transformer →
Jukebox-feature chord Transformer → Krumhansl-Schmuckler key → LilyPond engraving). SheetSage2 replaces Jukebox
with MERT-v2-FullSong, replaces madmom with its own rhythm decoder, adds structure analysis, and ties
everything into one event sequence with structured decoders and autoregressive distillation — but it **inherits
the monophonic-melody assumption unchanged**.

### Cited Findings
- Sheet Sage 1 components: Jukebox features averaged to the nearest sixteenth note, **madmom** (Böck et al.) for
  beat detection, a Transformer for melody onset detection; the lead sheet is engraved with **LilyPond** — [Donahue et al. 2022, Fig. 1 & §7](https://arxiv.org/abs/2212.01884)
- Sheet Sage 1's chord model: "we also train a Jukebox-based chord recognition model on the HookTheory data,
  using the same methodology that we propose for melody transcription (we simply replace the target vocabulary
  of onset pitches with one containing chord labels)" — [Donahue et al. 2022, §7](https://arxiv.org/abs/2212.01884)
- Sheet Sage 1's key estimation: **Krumhansl-Schmuckler**, applied to the *symbolic* melody and chord output
  (not to the audio); time signature from madmom — [Donahue et al. 2022, §7](https://arxiv.org/abs/2212.01884)
- Sheet Sage 1's melody gains: Jukebox features gave ~20% relative improvement over spectrogram features and
  ~77% over the strongest available baseline. Table 2 (octave-invariant note F1, HookTheory test split):
  Jukebox+Transformer 0.744 all / 0.786 vocal; MT3+Transformer 0.701/0.659; Mel+Transformer 0.631/0.621;
  DSP+HMM 0.420/0.381; Spleeter+Tony 0.341/0.462; Melodia+Segmentation 0.201/0.268; MT3 zero-shot 0.133/0.085 — [Donahue et al. 2022, §6](https://arxiv.org/abs/2212.01884)
- Sheet Sage 1 repo-level limitations: trained on short (~24 s) segments so shorter segments transcribe better;
  **"tempo may be detected as twice or half the actual tempo, making quarter notes render as half or eighth
  notes"**; downbeats may be wrong, producing poor transcriptions; beat detection described as "quite good" but
  downbeat detection "can be brittle", which affects bar lines; the authors give **no official recommendation for
  evaluating chord recognition**; reasonable results claimed for "most Western music (especially pop)" only;
  output is a PDF lead sheet + LilyPond file + an audio-aligned melody/harmony MIDI — [sheetsage README](https://github.com/chrisdonahue/sheetsage)
- Sheet Sage 1 beat-alignment reliability test: refined beat alignment improved 95 of 100 segments, and "the
  primary failure mode in the remaining 5 segments occurred when **madmom detected the wrong beat as the
  downbeat**" — [Donahue et al. 2022, §5.2](https://arxiv.org/abs/2212.01884)
- SheetSage2's stated method contributions: MIDI-derived synthetic supervision (automatically annotated MIDI
  rendered to audio), task-specific structured decoders, and autoregressive distillation; the model emits **one
  event sequence** which a **deterministic notation builder** converts to ABC or MIDI — [SheetSage2 technical report](https://arxiv.org/abs/2610.05336); [HTML full text](https://arxiv.org/html/2610.05336v1)
- SheetSage2 has two decoding variants reported: **Prober** (feed-forward probing heads + structured decoding)
  and **AR** (autoregressive distilled). AR is generally better on long-range coherence — [SheetSage2 technical report](https://arxiv.org/html/2610.05336v1)
- SheetSage2's deltas versus SheetSage1 as presented on the card: added structure analysis, key-aware chord and
  key spelling, melody-only ABC output, piano rendering and score export, optional tensor/embedding export — [SheetSage2 model card](https://huggingface.co/m-a-p/SheetSage2)

### Inferences
- The "melody = single line" assumption is inherited intact. SheetSage2 did not change the representation, only
  the backbone and the decoder; the single categorical distribution per sixteenth position is the same bottleneck
  Sheet Sage 1 had.
- SheetSage2's key estimation is a genuine architectural improvement rather than a tuning win: SheetSage1 used
  Krumhansl-Schmuckler over its own (error-prone) symbolic output, so key errors compounded melody errors.
  SheetSage2 decodes key with a 24-state dynamic program over MERT features. This explains why the user's
  Db-major result agrees with independent Essentia profiles while the melody does not agree with Bach: the key
  path no longer depends on the melody path.
- SheetSage2 no longer calls madmom at inference; madmom appears in the card only as a *baseline*. So repo-level
  advice written for Sheet Sage 1's madmom problems does not transfer verbatim — but the underlying metrical
  ambiguity does, as Q4 shows.

### Gaps
- The exact training corpus of SheetSage2 is not disclosed ("MIDI-derived synthetic supervision", no dataset
  list on the card).
- Whether the public checkpoint is Prober or AR by default is not stated clearly on the card; the card's headline
  numbers are AR.

## Q4. Metre and tempo: the half/double-tempo (metrical-level) error, and how to detect and correct it

### Takeaway
This is a documented, named failure mode in both generations, and SheetSage2's architecture makes your specific
case nearly unavoidable: its global tempo anchor is **hard-restricted to 60–240 BPM**. Music at quarter = 30
lies below the floor, so the decoder cannot represent the true level and must choose a multiple — which is
exactly how 4/4 at quarter = 30 becomes 2/4 at quarter ≈ 59.

### Cited Findings
- Sheet Sage 1, explicit: "tempo may be detected as twice or half the actual tempo, making quarter notes render
  as half or eighth notes" — [sheetsage README](https://github.com/chrisdonahue/sheetsage)
- SheetSage2 rhythm decoding is three-stage: (a) select **one global tempo anchor** from pooled median-tempo
  activations, **restricted to 60–240 BPM**; (b) decode eighth-note pulses and local tempo relative to that
  anchor; (c) decode downbeats and meter on the fixed pulse grid — [SheetSage2 technical report](https://arxiv.org/html/2610.05336v1)
- SheetSage2 names the error class: long-term rhythm inconsistency "often appears as **switching between half-
  and double-tempo interpretations**"; the shared global anchor is the designed mitigation — [SheetSage2 technical report](https://arxiv.org/html/2610.05336v1)
- SheetSage2 quantifies it with a **"mixing ratio"** metric (lower is better), i.e. how often a system mixes
  metrical levels within one piece. osu2017: Beat This! 20.74%, Prober 2.96%, P-DBN 3.70%, AR **1.48%**.
  Hooktheory: 17.30%, 0.34%, 1.36%, 0.51% — [SheetSage2 technical report](https://arxiv.org/html/2610.05336v1)
- Meter inventory is closed: the meter model covers **3/4, 4/4, 2/4, 3/8, 6/8** only; the denominator (4 or 8) is
  predicted and the numerator is inferred during decoding; a downbeat marks each bar; local meter changes
  (e.g. incomplete bars) and global ones are allowed — [SheetSage2 technical report](https://arxiv.org/html/2610.05336v1)
- Stated limitation: a single tempo anchor "suits songs with one prevailing tempo, not pieces with large tempo
  changes", and "the meter inventory is also limited" — [SheetSage2 technical report](https://arxiv.org/html/2610.05336v1)
- Key changes are restricted to downbeats; chord boundaries align to beats — [SheetSage2 technical report](https://arxiv.org/html/2610.05336v1)
- ABC emission detail: the builder tracks accidentals by note letter within each measure and resets that state
  at barlines and key changes; a section beginning with a vocal pickup starts at the following barline — [SheetSage2 technical report](https://arxiv.org/html/2610.05336v1)
- The general MIR framing of this error as a "tempo octave" problem is recognised outside Sheet Sage too, e.g. an
  open proposal in a beat-tracking library to reconcile 1x, 2x and 1.5x tempo candidates so the tracker settles
  on a single level — [Beat-and-Tempo-Tracking issues](https://github.com/michaelkrzyzaniak/Beat-and-Tempo-Tracking/issues)

### Inferences
- **Your case is a textbook floor violation, not a random error.** True level: 21 bars of 4/4 at quarter = 30 →
  84 quarter-note beats, ≈168 s. SheetSage2's output: 90 bars of 2/4 at quarter ≈ 59 → ≈180 quarter beats,
  ≈183 s. 59 ≈ 2 × 30 and 180 ≈ 2 × 84 (the ~12-beat surplus is lead-in/trailing material plus the final
  incomplete bar). So the output is a clean ×2 metrical-level reading, with the bar grouping halved (2/4 instead
  of 4/4) because the downbeat decoder put a barline on every *other* doubled beat. Given the anchor is clamped
  to ≥60 BPM, 30 BPM is outside the representable range: the decoder *had* to double.
- The correction is therefore purely a notational rewrite with no re-inference needed, and it is exact:
  `tempo /= 2`, `M:2/4 → M:4/4`, and **double every note and chord duration** (each 2/4 bar becomes a half bar
  of 4/4; pairs of consecutive 2/4 bars merge into one 4/4 bar). Equivalently in ABC, change `L:` by a factor of
  two rather than editing every note length. Because chord boundaries are beat-aligned and beats are preserved
  under the rewrite, chord placement survives the transform unchanged — only barlines move.
- **Detection recipe** (ordered, cheapest first):
  1. Compare `Q:` against your own independent tempo estimate (e.g. librosa/Essentia/Beat This! on the same
     audio). A ratio within 3% of 2.0 or 0.5 is the diagnostic.
  2. Check whether `Q:` sits suspiciously close to the 60 BPM floor or the 240 ceiling; anything in 55–65 or
     230–245 should be treated as suspect for a halved/doubled true tempo.
  3. Compare bar count against hand-counted bars. A ratio of 2 (same meter) or 4 (2/4 vs 4/4) is conclusive.
  4. Look at the note-length histogram in the ABC: if the modal duration is an eighth where you hear quarters,
     the level is doubled. This is exactly the symptom Donahue's README describes.
  5. Check harmonic rhythm: if nearly every chord change lands on a barline *and* chords change only on
     alternate bars, the bars are half-length.
- Do **not** try to fix this by re-running with different settings. The 60–240 BPM clamp is in the decoder, so
  very slow music will always be doubled (and very fast music halved). Treat the beat grid as correct *up to a
  power of two* and fix the level yourself.

### Gaps
- No documented user-facing option to override the tempo anchor or the 60–240 range; the report describes it as
  an architectural restriction, and I found no CLI flag for it in the card's `infer.py` description.
- I found no Sheet Sage GitHub issue thread discussing the double-tempo problem; searches returned only
  unrelated projects. The README statement is the primary source.
- Non-member meters (5/4, 7/8, 12/8, cut time) are simply outside the inventory; the report does not say what
  the decoder does when the true meter is absent from the list.

## Q5. chord.lab format, chord vocabulary, and correct conversion to ABC chord symbols

### Takeaway
`chord.lab` is a Harte-syntax label file: three whitespace-separated columns `start_seconds end_seconds label`.
SheetSage2's vocabulary is a closed set of 361 states (N + 12 roots × 30 quality–bass combinations) covering
triads, sus2/sus4, sixths and sevenths with /2, /3, /5 basses — and **explicitly cannot express ninths or any
altered/extended chord**, which matters a great deal for jazz. `harte-library` is the existing converter; it
targets music21, not ABC, so the last hop to ABC chord symbols has to be written.

### Cited Findings
- `.lab` format: "The transcription files contain a list of chord symbols, each with an associated **start time
  and end time**", in `.lab` transcription file format compatible with the WaveSurfer audio editor — [Harte et al. 2005, ISMIR](https://archives.ismir.net/ismir2005/paper/000080.pdf)
- Harte syntax BNF — [Harte et al. 2005, Table 1](https://archives.ismir.net/ismir2005/paper/000080.pdf):
  ```
  <chord>       ::= <note> ":" <shorthand> ["(" <degree-list> ")"] ["/" <degree>]
                  | <note> ":" "(" <degree-list> ")" ["/" <degree>]
                  | <note> ["/" <degree>]
                  | "N"
  <note>        ::= <natural> | <note> <modifier>
  <natural>     ::= A|B|C|D|E|F|G
  <modifier>    ::= b|#
  <degree-list> ::= ["*"] <degree> ["," <degree-list>]
  <degree>      ::= <interval> | <modifier> <degree>
  <interval>    ::= 1..13
  ```
- Harte shorthand table, with component intervals — [Harte et al. 2005, Table 2](https://archives.ismir.net/ismir2005/paper/000080.pdf):

  | Shorthand | Components | | Shorthand | Components |
  |---|---|---|---|---|
  | `maj` | (3,5) | | `dim7` | (b3,b5,bb7) |
  | `min` | (b3,5) | | `hdim7` | (b3,b5,b7) |
  | `dim` | (b3,b5) | | `minmaj7` | (b3,5,7) |
  | `aug` | (3,#5) | | `maj6` | (3,5,6) |
  | `maj7` | (3,5,7) | | `min6` | (b3,5,6) |
  | `min7` | (b3,5,b7) | | `9` | (3,5,b7,9) |
  | `7` | (3,5,b7) | | `maj9` | (3,5,7,9) |
  | | | | `min9` | (b3,5,b7,9) |
  | | | | `sus4` | (4,5) |

- Semantics you must honour — [Harte et al. 2005, §4](https://archives.ismir.net/ismir2005/paper/000080.pdf):
  - the slash bass is a **degree relative to the root**, not an absolute note name: `C:min7/b3` is a
    first-inversion C minor seventh whose bass is E♭. `A/3` ≡ `A:maj/3` ≡ `A:(3,5)/3`.
  - note modifiers come **after** the natural (`Ab`); degree modifiers come **before** the interval (`b7`).
  - the notation is **case sensitive**, specifically to disambiguate the note `B` from the flat modifier `b`.
  - `N` = no chord (silence, or untuned/percussive material).
  - a bare root means major: `C` ≡ `C:maj` ≡ `C:(3,5)`.
  - `*` omits a degree from a shorthand: `C:min7(*5,11)` ≡ `C:(b3,b7,11)`.
  - added notes must be labelled explicitly major or minor: `C:maj(4)` ≡ `C:(3,4,5)`.
  - the diminished seventh is spelled `bb7` (doubly-flattened seventh) deliberately: enharmonically a major
    sixth, but "it has a different musical function".
- SheetSage2's chord decoder vocabulary: "a fixed vocabulary of **361 states**" = no-chord (N) plus 12 roots for
  each of **30 quality–bass combinations**. Qualities: `maj, min, dim, aug, maj7, min7, 7, hdim7, dim7, sus2,
  sus4, maj6, min6`. Bass options include `/2, /3, /5` for some qualities. The **extension head is unused**.
  "Extended and altered chords such as ninths cannot be represented." Chord boundaries align to beats; the
  **local key determines enharmonic spelling** — [SheetSage2 technical report](https://arxiv.org/html/2610.05336v1)
- A maj/min-only alternative vocabulary of 25 states is also defined (used for the benchmark metric) — [SheetSage2 technical report](https://arxiv.org/html/2610.05336v1)
- Key vocabulary: 24 tonic–mode combinations (12 major + 12 minor); each key has a fixed tonic name that sets
  the key signature, e.g. D♭ major or C♯ minor; chord and melody spellings follow deterministic key-dependent
  rules — [SheetSage2 technical report](https://arxiv.org/html/2610.05336v1)
- `harte-library` (v0.4.5, MIT, Python 3.7+, depends on music21 and **Lark**) is the existing Harte parser. It
  provides `HarteInterval` and a `Harte` class that subclasses music21's `Chord`, so `bass()`, `root()` and
  `fullName` work directly; Harte-specific methods are `get_degrees()`, `get_midi_pitches()`, `get_root()`,
  `get_bass()`, `contains_shorthand()`, `get_shorthand()`, `unwrap_shorthand()`, and `prettify()`. Example:
  `Harte('D:(b3,5,7,9)').prettify()` → `D:minmaj7(9)`. It accepts labels like `C#:maj7(b6)/b3`. It is part of
  the **ChoCo** chord-annotation dataset project — [harte-library on PyPI](https://pypi.org/project/harte-library/)
- A HarmTrace Harte parser additionally accepts Billboard-dataset extras such as bare `maj`, `min`, `9`, and
  notes that suspended chords need separate handling because they have no triad — [HarmTrace-Base ChordParser docs](https://hackage-origin.haskell.org/package/HarmTrace-Base-1.5.3.1/docs/HarmTrace-Base-Parse-ChordParser.html)

### Inferences
- **Harte → ABC chord-symbol mapping table** (ABC puts chord symbols in double quotes immediately before the
  note they attach to, e.g. `"Dbmaj7"F2`). The quality maps are:
  `maj`→`""` (bare letter), `min`→`m`, `dim`→`dim` (or `o`), `aug`→`+` (or `aug`), `maj7`→`maj7`,
  `min7`→`m7`, `7`→`7`, `dim7`→`dim7` (or `o7`), `hdim7`→`m7b5` (half-diminished; **never** write `dim7`),
  `minmaj7`→`mmaj7`, `maj6`→`6`, `min6`→`m6`, `sus2`→`sus2`, `sus4`→`sus4`,
  `9`→`9`, `maj9`→`maj9`, `min9`→`m9` (the last three cannot occur in SheetSage2 output but may occur in
  hand-edited or third-party `.lab` files).
- **The slash bass is the single most common conversion bug.** Harte `/3`, `/5`, `/b3` are *degrees*; ABC slash
  chords are *absolute note names*. You must resolve the degree against the root before writing it:
  `Db:maj/3` → `"Db/F"`, `Ab:7/5` → `"Ab7/Eb"`, `Bb:min7/b3` → `"Bbm7/Db"`. Resolve it with
  `harte-library`'s `get_bass()` / `get_midi_pitches()` rather than by hand, and then **re-spell the resulting
  pitch using the key from `key.lab`** so you don't emit `A#` inside a D♭-major score. `harte-library` is the
  right dependency precisely because it already does degree arithmetic and inherits music21's enharmonic logic.
- Handle `N` explicitly: ABC has no standard no-chord symbol. The usual choices are to emit `"N.C."` or to emit
  nothing and let the previous symbol persist. Do not emit an empty `""`.
- Collapse runs: SheetSage2 emits one label per beat-aligned segment, so 115 chords over ~21 bars means many
  repeats. Merge adjacent identical labels before engraving, and emit a symbol only where the chord *changes*,
  which is also the lead-sheet convention.
- Because SheetSage2's vocabulary has no ninths, elevenths, thirteenths or alterations, **every jazz extension in
  the source will be truncated to its nearest triad/seventh/sixth**. On a Swingle Singers Bach reharmonisation,
  expect the labels to be structurally plausible but systematically plainer than the actual voicings — a
  `Db:maj7` where the ensemble sings a Db6/9, and so on. Treat the labels as a harmonic *skeleton*, not a
  voicing.

### Gaps
- I found **no ready-made Harte-`.lab` → ABC converter script**, in `harte-library` or elsewhere.
  `harte-library` stops at music21 objects; the music21 → ABC chord-symbol hop is not covered by any source I
  found, and music21's ABC *writer* support is weaker than its reader. Writing ~60 lines of mapping code is the
  realistic path.
- The full Harte shorthand set does not include `sus2`, `11`, `13` or `aug7`; SheetSage2 nonetheless emits
  `sus2`. So SheetSage2's labels are Harte-*like* with at least one extension beyond the 2005 table. Parsers
  pinned to strict Harte 2005 may reject `sus2`; `harte-library` and HarmTrace both accept extended sets, but I
  could not verify `sus2` acceptance specifically.

## Q6. Merging recipes: combining chord/key/beat from one tool with note data from another

### Takeaway
There is **no documented, off-the-shelf tool that merges a `chord.lab` + `key.lab` + beat grid with a separate
polyphonic MIDI transcription into one score**. The practical route is music21 (or partitura) as the assembly
layer: load the external MIDI as the note data, quantise it against SheetSage2's beat grid, and insert
`harmony.ChordSymbol` objects parsed via `harte-library` at beat offsets. I found no community write-up of this
exact pipeline — this is a gap the user will have to fill with their own code.

### Cited Findings
- `harte-library` exists specifically to make Harte labels interoperable with music21, including shorthand
  expansion and `prettify()` simplification — [harte-library on PyPI](https://pypi.org/project/harte-library/)
- music21's chord-symbol convention: "a `ChordSymbol` lasts until a new one is found"; the issue also warns that
  applying `music21.harmony.realizeChordSymbolDurations(piece)` "would break the durations" if you have already
  set chord durations by hand — [music21 issue #309](https://github.com/cuthbertLab/music21/issues/309)
- `partitura` (CPJKU, current version 1.6.0) loads scores from **MusicXML, MIDI, MEI and Humdrum \*\*kern** via
  `load_score`, and also loads MIDI *performances* and **score-to-performance alignments**; `part.note_array`
  exposes note attributes, and `partitura.midi_to_notearray` returns a structured NumPy array with onset and
  duration **in seconds**, plus pitch, velocity and id — [partitura on GitHub](https://github.com/CPJKU/partitura); [partitura docs](https://partitura.readthedocs.io/en/latest/_sources/introduction.rst.txt); [PyPI](https://pypi.org/project/partitura/)
- partitura's docs recommend **beat-based timing** over MusicXML `divisions` units, because the divisions value
  can change within a file — [partitura v0.4.0 usage docs](https://github.com/CPJKU/partitura/blob/v0.4.0/docs/usage.rst)
- SheetSage2 itself exports both `events.json` (timed annotations) and `score.abc` from the *same* internal event
  sequence via a deterministic notation builder — so the beat grid, chord boundaries and the ABC barlines are all
  derived from one shared structure — [SheetSage2 technical report](https://arxiv.org/html/2610.05336v1); [model card](https://huggingface.co/m-a-p/SheetSage2)
- An ISMIR 2024 late-breaking demo describes a tool that "takes in a MusicXML file and uses Music21 to generate
  chord symbols for it" — the inverse direction, but confirms music21 as the standard chord-symbol assembly
  layer — [ISMIR 2024 LBD: Chord Naming for Analysis](https://ismir2024program.ismir.net/lbd_452.html)

### Inferences
- **Recommended division of labour** given the measured accuracies: take **notes** from the external polyphonic
  transcriber (SheetSage2's melody is unusable on this material), and take **key, beat grid, downbeats, bar
  structure and chord labels** from SheetSage2 — after correcting the metrical level (Q4). Discard
  `score.abc`'s melody staff entirely; keep its `K:` and its chord sequence.
- **Concrete pipeline:**
  1. Read `events.json` for the beat/downbeat list in seconds. Apply the ×1/2 metrical-level correction: keep
     every beat timestamp, but regroup downbeats so a barline falls every 4 corrected beats instead of every 2.
  2. Build a monotone piecewise-linear map `seconds → beat_index` from that beat list (see Q7).
  3. Load the external MIDI with `partitura.midi_to_notearray` (or `music21.converter.parse`), convert every
     onset/offset from seconds to beats through that map, then quantise to the sixteenth (or thirty-second, if
     the external transcriber resolves triplets you want to keep).
  4. Parse each `chord.lab` label with `harte_library.Harte`, resolve the slash degree to an absolute pitch,
     re-spell per `key.lab`, and attach it to the beat index its start time maps to.
  5. Assemble in music21: a `Part` per voice from the MIDI, `ChordSymbol` objects inserted at measure offsets,
     `KeySignature` from `key.lab`, `TimeSignature('4/4')`. Remember the issue-#309 rule — a ChordSymbol runs
     until the next one, so insert only at changes and do **not** call `realizeChordSymbolDurations` if you have
     set durations yourself.
  6. Export MusicXML from music21 (the mature path) and convert MusicXML → ABC separately if ABC is the target,
     rather than writing ABC from music21 directly.
- **Choose music21 over partitura** for this job: you need `harmony.ChordSymbol`, which partitura does not
  emphasise, and `harte-library` is already a music21 extension. Use partitura only if you need its
  score-to-performance alignment machinery, or MEI/kern I/O.
- Use `mir_eval`'s chord module if you want to score SheetSage2's chords against your own reference — it
  implements the standard MIREX comparison vocabularies (root, majmin, sevenths, with and without inversions),
  which is how you would get the full-vocabulary number the card does not publish.

### Gaps
- **No existing script or community recipe** for `.lab` + external MIDI → one score was found. Searches for
  music21 `.lab`-to-measures workflows returned nothing relevant; the closest results were manual chord entry in
  MuseScore and Cubase, which do not apply.
- No Humdrum/Verovio toolchain recipe for this merge was found either; Verovio is a renderer, so it would sit at
  the end of a MEI path, not in the merge itself.
- `chorder` was in the suggested-sources list but I found no authoritative documentation for it in my searches;
  I am not able to confirm its API or suitability, so it should be treated as unverified. (It is generally a
  symbolic chord-*inference* library for MIDI, i.e. a possible cross-check on SheetSage2's labels from your
  external MIDI, not a merge tool.)

## Q7. Alignment: mapping chord.lab seconds onto bars of an independently-tempoed score without drift

### Takeaway
Do not align in seconds. SheetSage2 already quantises chord boundaries to **beats** and restricts key changes to
**downbeats**, so the drift-free approach is to convert both streams into **beat indices** using SheetSage2's own
beat list from `events.json` as the common clock, and only then choose a notated tempo.

### Cited Findings
- SheetSage2: "Chord boundaries align to beats" and key changes are "restricted to downbeats" — [SheetSage2 technical report](https://arxiv.org/html/2610.05336v1)
- SheetSage2's rhythm decoder emits an **eighth-note pulse grid with local tempo** relative to one global anchor,
  i.e. the grid is explicitly non-isochronous — [SheetSage2 technical report](https://arxiv.org/html/2610.05336v1)
- Sheet Sage 1 used precisely this strategy internally: features are "resampled to be uniformly spaced in
  **beats** (rather than time)" to overcome alignment jitter, which "has a secondary benefit of enabling simple
  conversion from raw model outputs to human-readable scores"; formally an alignment function
  `Align : [0, B) → [0, T)` assigns each of B beats to a time in the audio — [Donahue et al. 2022, §5.2–5.3](https://arxiv.org/abs/2212.01884)
- That beat-wise resampling improved alignment for 95 of 100 segments in an informal listening test — [Donahue et al. 2022, §5.2](https://arxiv.org/abs/2212.01884)
- partitura's docs recommend beat-based timing rather than raw division/tick units because division values can
  change within a file — [partitura v0.4.0 usage docs](https://github.com/CPJKU/partitura/blob/v0.4.0/docs/usage.rst)

### Inferences
- **The standard, drift-free recipe** is a two-stage change of clock, not a single tempo division:
  1. Build the inverse of Sheet Sage's `Align` function: from the beat timestamps in `events.json`, construct a
     strictly increasing piecewise-linear map `t → b` where beat *k* maps to its timestamp, and times between
     beats interpolate linearly within that beat. This is exact at every beat by construction, so error cannot
     accumulate — it is bounded by the within-beat interpolation error, which is at most the local tempo
     deviation over one beat.
  2. Convert `chord.lab` start times and the external MIDI's onsets through the *same* map. Both streams are now
     in beats. Bars follow from the corrected downbeat list, not from any tempo value.
  3. Only at engraving time do you pick the notated `Q:` (here, quarter = 30). A single `Q:` cannot by
     definition cause drift, because note positions are already in beats — the tempo is now metadata, not a
     conversion factor.
- **Never** compute `bar = seconds × BPM / 60 / beats_per_bar`. That assumes an isochronous grid, which
  SheetSage2 explicitly does not produce (it decodes *local* tempo per pulse), so error accumulates linearly and
  by bar 21 of a 168-second piece a 1% tempo mismatch is already ~1.7 s ≈ most of a beat.
- Snap chord starts to the nearest beat index after conversion, with a sanity assertion: because SheetSage2
  quantises chords to beats upstream, every converted chord start should land within a small fraction of a beat
  of an integer. Any chord that does not is a sign that you are reading the wrong beat list (e.g. the eighth-note
  pulse grid rather than the beat grid, which would make every chord land on a half-integer) — this is a cheap
  and decisive self-check.
- For the external MIDI, prefer a MIDI that is **audio-aligned in seconds** (as both Sheet Sage generations
  produce) over one already quantised by the other tool to its own grid. If the external transcriber has already
  imposed its own tempo map, you must first undo it back to seconds, or you will be composing two independent
  quantisations and the result will not be reconcilable.

### Gaps
- The exact field names and units inside SheetSage2's `events.json` are not documented in either the card or the
  report; the user will need to inspect their own file to find the beat list, the downbeat flags, and whether
  times are seconds or pulse indices.
- Whether `events.json` exposes the *beat* grid, the *eighth-pulse* grid, or both is not stated in the sources.
  This determines whether chord starts should land on integers or half-integers after conversion, so it must be
  checked empirically.
- No published guidance on reconciling SheetSage2's sixteenth-note grid with an external transcriber that emits
  triplets; SheetSage2 only approximates triplets, so a merged score will need the triplets to come entirely
  from the external MIDI, outside SheetSage2's grid.
