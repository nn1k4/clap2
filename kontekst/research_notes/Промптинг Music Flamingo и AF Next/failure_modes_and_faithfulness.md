# Failure modes, hallucinations and anti-hallucination prompting for LALMs on music (Music Flamingo, AF-Next and the broader LALM literature)

Scope note: research done 2026-11-05. Around 20 searches and fetches. Primary sources are arXiv and ACL papers. Where I only saw an abstract, I say so. No GitHub issues or practitioner threads with concrete Music Flamingo prompt comparisons turned up (see Gaps).

## 1. Which music attributes do these models get wrong most often?

### Takeaway
Structural and temporal music questions fail most across all LALMs: counting, ordering and "is X present". This holds for Music Flamingo, AF3, Qwen and Gemini. Vocal perception is called a "universal weakness". Music Flamingo's own documented failure is over-decoration: it adds chords, voicings and percussion that aren't in the audio. Genre errors cascade into wrong production details. Tempo and key are its relative strengths, because training grounded them in MIR tools. No benchmark measures voice age (child vs. adult), solo vs. choir, or whisper vs. sing directly.

### Cited Findings
- **Music Flamingo (Ghosh et al., arXiv 2511.10289, Nov 2025):**
  - Benchmarks for the GRPO model: MMAU-music 76.83, MMAU-Pro-Music 65.60, MuChoMusic 74.58, MMAR-music 48.66, GTZAN 84.45, NSynth 80.76, Medley-Solos 90.86.
  - Lyrics WER: Opencpop 12.9, MUSDB18 19.6.
  - SongCaps human rating 8.3/10, versus 6.5 for AF3.
  - Without the RL/thinking stage, scores drop to MMAU-Pro-Music 63.9 and MuChoMusic 69.5.
  - Even this best music model gets **under 50% on MMAR-music**, the music subset of a benchmark that needs multi-step reasoning. — [Music Flamingo paper](https://arxiv.org/html/2511.10289)
- **Music Flamingo's limitations as stated by its authors:**
  - "Over-specification": the model sometimes adds chords, voicings or percussion that the audio doesn't support.
  - Genre errors can cascade into wrong production details.
  - Weak coverage of underrepresented cultural traditions and of fine-grained instrument technique, e.g. piano technique.
  - Context reaches about 24k tokens, roughly 20 minutes of audio.
  - — [Music Flamingo paper](https://arxiv.org/html/2511.10289)
- **Music Flamingo's expert user study** (8 songs, compared with Qwen3-Omni, GPT-4o and Gemini 2.5 Pro):
  - Music Flamingo was rated strongest on tempo, key and section-level reasoning.
  - GPT-4o and Gemini showed **genre-driven hallucinations**: they described what the genre usually contains, not what they heard.
  - Music Flamingo's main error was over-decoration.
  - — [Music Flamingo paper](https://arxiv.org/html/2511.10289)
- **Why tempo and key are better in Music Flamingo:**
  - Training captions were grounded in labels from MIR tools: madmom (beats), essentia (key), Chordino (chords) and Parakeet (lyrics).
  - RL rewards checked the metadata.
  - The paper says frontier LALMs "misidentify surface-level attributes such as tempo or key" and lean on text knowledge.
  - — [Music Flamingo paper](https://arxiv.org/pdf/2511.10289)
- **AF-Next (arXiv 2604.10905, 13 Apr 2026):**
  - Three variants: Instruct, Think and Captioner. They accept up to 30 minutes of audio.
  - MuChoMusic: 75.6 (Instruct), versus 74.5 for Music Flamingo.
  - MMAU-music: Instruct 74.23, Think 74.73, Captioner 75.3.
  - MMAR overall: Instruct 59.7, Think 61.0, Captioner 63.0.
  - SongCaps coverage/correctness judged by GPT-5: 8.8/8.9, versus 6.7/6.2 for AF3.
  - **Timestamped captioning is NOT evaluated.** The authors leave it to future work.
  - The authors call their long-audio synthetic-data pipeline "more prone to hallucination".
  - The CMM hallucination score is 87.0, versus 86.5 for AF3, so only a marginal gain.
  - Long-context reasoning gets harder when the evidence is far apart in time.
  - — [AF-Next paper](https://arxiv.org/html/2604.10905)
- **HalluAudio (Zhao et al., ACL 2026)**, music domain, Table 6. Accuracy in %; column alignment was reconstructed from PDF text extraction, so verify against the PDF.

  | Model | Order | Stroke-instrument count | Tonic-instrument count | Loudness | Instrument ID | Genre | Speech vs. music | Instrument match (stroke) | Instrument match (tonic) | Average |
  |---|---|---|---|---|---|---|---|---|---|---|
  | Music Flamingo | 50.0 | 28.1 | 20.4 | 100 | 53.8 | 50.0 | 100 | 30.8 | 73.6 | ~56.3 |
  | AF3 | 50.0 | 49.2 | 48.5 | 100 | 70.6 | 50.0 | 50.0 | 44.1 | 60.6 | ~58.1 |

  - The authors' text: "models frequently exhibit semantic hallucinations in genre and instrument identification under ambiguous audio."
  - On stroke and tonic counting, "Qwen2-Audio and Gemini-2.5-Flash fall below 15%".
  - "The music domain shows the greatest model divergence… most models struggle with structural and temporal reasoning such as counting and order."
  - — [HalluAudio, ACL 2026](https://aclanthology.org/2026.acl-long.1797.pdf)
- **Music hallucination taxonomy (Liu et al., arXiv 2609.20195, ACM MM 2026; abstract only):**
  - Music hallucination is framed as a failure of perceptual grounding across five layers: sound events, temporal properties, tonal attributes, style and emotion.
  - **"Vocal misperception is a universal weakness."**
  - Tonal perception separates architectures.
  - AF3 was the "stable leader" among the 9 models.
  - Affirmative bias and generation-mode effects are associated with the hallucinations.
  - — [arXiv 2609.20195](https://arxiv.org/abs/2609.20195)
- **Models answer from text priors, not audio:**
  - On MuChoMusic, most models showed no significant drop when fed wrong or noisy audio. — [MuChoMusic review](https://liner.com/review/muchomusic-evaluating-music-understanding-in-multimodal-audiolanguage-models); [MuChoMusic paper](https://arxiv.org/pdf/2408.01337)
  - Text-only LLMs reach up to 56.4% on MuChoMusic. — ["Are you really listening?", arXiv 2504.00369](https://arxiv.org/html/2504.00369v2)
  - DCASE 2026 has a dedicated task on this "textual hallucination". — [DCASE 2026](https://dcase.community/challenge2026/task-audio-dependent-question-answering)

### Inferences
- Our riskiest questions fall in the weakest categories. "Is there a choir?" and "is there a glitch?" are presence questions, which affirmative bias distorts. Choir vs. solo is effectively counting voices, and counting is near chance. Child vs. adult and whisper vs. speech vs. sing are vocal perception, the "universal weakness".
- Genre-drift detection has a specific trap. Genre-driven hallucination means that once the model labels a track "italo-disco", it is likely to invent typical italo-disco details, such as gated snare and arpeggiated synth bass. So the genre label must be elicited separately from, and after, the instrument and timbre facts.
- Music Flamingo's over-decoration directly threatens the percussion and synth descriptions. Treat named drum-machine models, chord names and voicings as low-trust unless confirmed by a second probe.
- Tempo and key from Music Flamingo are relatively trustworthy, but a deterministic MIR tool is cheaper and better. The project already uses such tools.

### Gaps
- No benchmark measures LALM accuracy on child vs. adult voice, solo vs. choir, or whisper/speech/singing classification within music. I found nothing on children's choirs.
- I found no per-attribute music numbers for AF-Next. Its MMAR and MMAU-Pro results aren't broken down by music.
- The quantitative per-attribute table of arXiv 2609.20195 wasn't accessible; I read only the abstract.
- I found no GitHub or HF issues with user reports of Music Flamingo or AF-Next hallucinations.

## 2. Do leading questions with listed options make the model echo them? Sycophancy and option bias

### Takeaway
Yes, strongly. LALMs have a measured affirmative ("yes") bias on presence questions, a large susceptibility to user suggestions, and option-order sensitivity of up to 24 points. A question like "is the percussion clattering or soft?" presupposes both the frame and the answer space. Expect the model to pick one of the offered words rather than reject both.

### Cited Findings
- **Object hallucination, POPE-style (Kuan et al., Interspeech 2024, arXiv 2406.08402):** on yes/no "is sound X present" questions, LALMs said "yes" far too often.
  - Yes-rates: SALMONN-7B 92.2%, SALMONN-13B 85.1%, Qwen-Audio-Chat 79.3%.
  - F1 was only 24–47%, versus 80.7% for a cascade of a specialised captioner plus ChatGPT.
  - Under adversarial negatives, Qwen-Audio-Chat F1 fell to 20.8.
  - The same models caption about as well as specialised captioners. **They describe well but verify poorly.**
  - — [Kuan et al.](https://arxiv.org/html/2406.08402v1)
- **HalluAudio, music appendix:**
  - Qwen2.5-Omni and GPT-4o-Audio show "near-saturated affirmative responses on ordering-related queries".
  - Models with strong affirmative bias do well on positive cases and "degrade sharply on negative matching tasks, revealing limited sensitivity to absence or contradiction in musical evidence."
  - Gemini-2.5-Flash shows the opposite failure: elevated **false refusal** on genre, counting and matching.
  - — [HalluAudio](https://aclanthology.org/2026.acl-long.1797.pdf)
- **SYAUDIO (arXiv 2601.23149, Jan 2026; NeurIPS 2026 poster):** 4,319 items; models tested include AF3, Qwen2-Audio, Qwen2.5-Omni, GPT-4o-mini-audio and Gemini-2.5-Flash.
  - Mimicry (the user anchors the prompt to a wrong answer) gives the largest flip rate: **AF3 MSS 72.6** on MMAR. Qwen2-Audio reaches 69.9 on mimicry and 66.4 on answer-suggestion. Gemini-2.5-Flash: 15.3 (strong feedback) and 39.9 (mimicry).
  - Flips go toward the user-suggested answer in more than 60% of cases for 14 of 18 model–dataset pairs.
  - Prompt engineering reduced sycophancy only "moderately", and mimicry stayed high. SFT worked better.
  - — [SYAUDIO](https://arxiv.org/html/2601.23149)
- **Option-order bias:**
  - Shuffling MCQ options on MMAU and MMAR changes accuracy by up to 24% and can reorder model rankings. Permutation-based evaluation (cyclic or full permutations plus majority vote) mitigates this in most cases. — ["Hearing the Order", arXiv 2510.00628](https://arxiv.org/html/2510.00628v2)
  - AF2, AF3, Qwen2.5-Omni and Kimi-Audio are sensitive to option order and to paraphrasing of both questions and choices. — [López et al., arXiv 2510.04584](https://arxiv.org/abs/2510.04584v1)
- **Paraphrase robustness:** HalluAudio ran a post-hoc paraphrase test on 1,000 items; a table appears in its Appendix C. — [HalluAudio](https://aclanthology.org/2026.acl-long.1797.pdf)

### Inferences
- "Clattering or soft?" is a two-option forced choice with no escape, so it combines affirmative bias, option bias and anchoring. Expect high echo rates.
- Prefer an open description first ("describe the percussion: which instruments, how they sound").
- If a closed question is needed, give at least 4 options including "none of these / cannot tell", shuffle them, and ask again with a different order (permutation voting).
- Never put our hypothesis ("sounds like italo-disco?") into the describer prompt. That is the mimicry condition, the worst case in SYAUDIO, at 70%+ flip rates for AF3.

### Gaps
- No study directly compares open vs. option-listing prompts on music timbre descriptors such as "thin/cheap synth".
- I found no measured echo rate of option words in free-text answers.

## 3. Which techniques improve faithfulness?

### Takeaway
The measured gains come from:
1. Describing first and asking narrow questions afterwards (multi-turn or stepwise).
2. Short "focus on the audio" prefixes, with model-dependent effects of +12 to +32 F1.
3. Permutation or self-consistency voting over option orders.
4. Training-side fixes (SFT, RL, audio-dependency-aware decoding), which aren't available to us as prompts.

Reasoning ("think") variants help on aggregate benchmarks but can invent evidence when perception is weak. "Say unsure", per-claim timestamps and negative probes have little direct measured evidence in LALMs. Treat them as sensible but unvalidated.

### Cited Findings
- **Prompt prefixes (Kuan et al.), F1 change on discriminative presence questions:**
  - "Carefully consider the question before providing your answer." gave +12.8 for Qwen-Audio-Chat and +27.0 for SALMONN-13B.
  - "Focus on the given audio and the question and provide the answer." gave +32.2 for SALMONN-7B.
  - The same prefixes **hurt** LTU-AS (−5.8), and "Listen." hurt Qwen-Audio by 11.2. The effects are model-specific.
  - — [Kuan et al.](https://arxiv.org/html/2406.08402v1)
- **Multi-turn chain-of-thought (arXiv 2410.16130; abstract only):** a multi-turn chain-of-thought approach gave "significantly improved" performance on object existence, temporal order and attribute tasks. The search snippet describes it as having the model write an audio description before answering. — [arXiv 2410.16130](https://arxiv.org/abs/2410.16130v2)
- **Reasoning can hurt:**
  - A 2026 audio deepfake study found reasoning helped models with strong acoustic perception but penalised the others. Models with weaker grounding sometimes **fabricated evidence to justify wrong verdicts**. — [arXiv 2601.03615](https://arxiv.org/html/2601.03615v1)
  - A March 2026 framework for checking whether audio reasoning chains are grounded exists, but I did not read it. — [sotaverified 2509.22363](https://sotaverified.org/papers/250922363)
- **Think variants measured:**
  - AF-Next-Think beats Instruct by only +0.5 on MMAU-music and +1.3 on MMAR. The Captioner variant scores highest on both. — [AF-Next](https://arxiv.org/html/2604.10905)
  - Music Flamingo without its RL/thinking stage loses about 5 points on MuChoMusic. — [Music Flamingo](https://arxiv.org/html/2511.10289)
- **Permutation voting** across option orders mitigates selection bias in most cases. — ["Hearing the Order"](https://arxiv.org/html/2510.00628v2)
- **Training-free decoding fixes for music:** two methods reduce hallucination in probing, Audio-Dependency-Aware Decoding for Music (ADD-M) and Taxonomy-Guided Perceptual Anchoring (TPA). Their gains are model-dependent and **often do not transfer to free-form generation**. — [arXiv 2609.20195](https://arxiv.org/abs/2609.20195)
- **Prompting vs. fine-tuning against sycophancy:** prompting gave only moderate MSS reductions, while SFT on 5k examples was robust. — [SYAUDIO](https://arxiv.org/html/2601.23149)
- **Hallucination types:** HalluAudio uses both valid and deliberately unanswerable ("invalid") prompts as probes. Models either confidently hallucinate absent sounds or over-refuse; Gemini-2.5-Flash over-refuses most. — [HalluAudio](https://aclanthology.org/2026.acl-long.1797.pdf)

### Inferences (recommended protocol for our describer; unvalidated in the literature unless cited above)
1. **Run an open description pass first** with AF-Next-Captioner or Music Flamingo: section-by-section, with timestamps. Captioning is where LALMs are closest to specialist systems (Kuan et al.).
2. **Then ask narrow single-attribute follow-ups**, one attribute per call: vocal mode, solo vs. group, voice age, percussion, synth timbre, artifacts, genre. Each should be open-ended or a shuffled MCQ with "none / cannot tell".
3. **Use negative probes as calibration.** Ask about something we know is absent, e.g. "Is there a saxophone?" on a track without one. A "yes" signals affirmative bias on that clip and lowers trust in the other yes answers. HalluAudio's invalid-prompt design supports this idea.
4. **Use self-consistency.** Ask each closed question at least twice with permuted options and paraphrased wording, and keep only stable answers. This is supported by "Hearing the Order" and López et al.
5. **Segment the audio** for timestamped claims. Feed 10–30 s windows and ask about each window, rather than relying on timestamps the model produces itself over a whole song. AF-Next has no timestamp-accuracy evaluation, and long-context evidence that is far apart in time is a known weakness.
6. **Keep hypotheses out of the prompt**, including genre names we suspect. Elicit genre last.
7. **Use a "focus on the audio" prefix.** It is cheap, but its effect is model-specific, so A/B test it on our own clips.
8. **Prefer non-think for perception questions** unless an A/B shows a gain. The think gains are small, and weak-perception models fabricate evidence.

### Gaps
- I found no LALM study that measures "say 'unsure' if not sure" (an explicit abstention instruction) on music.
- No study measures per-claim evidence or timestamp requests in LALMs.
- No measured gain exists for "none of these" options in audio MCQ specifically; the support comes by analogy from text and vision.
- I found no published Music Flamingo or AF-Next prompt templates. The papers reference prompt tables, but the contents weren't visible.

## 4. How good are LALMs at detecting artifacts and glitches in AI-generated music, and at judging quality?

### Takeaway
I found no study showing that LALMs (Music Flamingo, AF-Next, Qwen, Gemini) reliably locate vocal glitches or artifacts in Suno/Udio output. AI-music detection is done by dedicated classifiers, with F1 around 0.93. Large audio models used as judges have been studied mainly on speech, where they show verbosity and position biases. Agreement with humans is good at system level but much weaker per clip.

### Cited Findings
- **AI-music detection uses dedicated classifiers, not LALMs:**
  - The Melody-or-Machine benchmark (Suno v3/v4, etc.) with the CLAM dual-stream detector reaches F1 0.925. — [arXiv 2512.00621](https://arxiv.org/pdf/2512.00621v1.pdf)
  - "The AI Music Arms Race" (TISMIR 2025) built a 30k-track dataset, 20k of them from Suno and Udio. A commercial detector was fooled simply by resampling the audio to 22.05 kHz. — [TISMIR](https://reference-global.com/article/10.5334/tismir.254); [ISMIR 2025](https://ismir2025program.ismir.net/poster_410.html)
- **AudioJudge (Manakul et al., arXiv 2507.12705; EACL 2026):**
  - Large audio models as judges show significant **verbosity bias** (they prefer longer audio, p<0.01) and **position bias** (on hard pairs they prefer the first clip).
  - They are robust to acoustic noise.
  - The best setup (audio concatenation plus in-context examples plus a multi-aspect ensemble) reaches Spearman 0.91 with humans **at system level**.
  - — [AudioJudge](https://arxiv.org/html/2507.12705v1)
  - A follow-up audits protocol-level shortcuts in LALM judges. — [arXiv 2607.13477](https://arxiv.org/pdf/2607.13477)
- **Clip-level vs. system-level agreement:** a CLAP-based quality regressor for musical impression reaches system-level SRCC 0.926 but only 0.633 at utterance level. Per-item quality judgments are much noisier than system rankings. — [alphaxiv 2501.10811](https://www.alphaxiv.org/overview/2501.10811)
- **Multimodal LLM judges for music:** on TMD-Bench (music-dance), Gemini 3.0 Pro was the strongest MLLM judge against human ratings. — [TMD-Bench](https://arxiv.org/pdf/2605.01809)
- **Reward models for compositional music instructions:** a reward model helps top-k filtering, but the paper argues that existing metrics struggle. — [CMI-RM, arXiv 2603.00610](https://arxiv.org/html/2603.00610)

### Inferences
- Glitch localisation is presence-and-time detection, which combines the two weakest categories: affirmative bias on "is there X" and temporal ordering and counting. Without validation, treat LALM glitch reports as hints for the ear, not findings.
- Prefer dedicated artifact instruments for the evidence (e.g. spectral discontinuity and energy-flux detectors; the project already uses two artifact tools). Use the LALM only to name what kind of artifact is at a timestamp the instrument already flagged. This turns a detection task into a description task.
- A window-by-window prompt ("does this 5 s window contain a vocal glitch, a robotic or warbling formant, a dropout, or none?") with negative-control windows from clean recordings would let us measure the false-positive rate on our own data.

### Gaps
- I found no paper evaluating Music Flamingo, AF-Next, Qwen-Omni or Gemini on locating artifacts in generated music.
- MusicEval and SongEval protocols weren't retrieved, so I can't say whether LALM judges were tested there.

## 5. Is a model asked to rate music biased, and what does that mean for the describer plus separate-judge design?

### Takeaway
Yes. Audio judges show verbosity and position bias, and LALMs show affirmative and sycophantic bias. Splitting into a describer LALM and a separate text-LLM judge is well-motivated, but it moves rather than removes risk. The text judge inherits every hallucination in the description, and description hallucinations are genre-driven. So the describer prompt must be neutral, and the judge must treat unhedged claims about weak-category attributes as unverified.

### Cited Findings
- **Audio-judge biases:**
  - Verbosity and position bias are significant across all models tested. — [AudioJudge](https://arxiv.org/html/2507.12705v1)
  - Shortcuts at the protocol level (multi-audio formatting) affect LALM judges. — [arXiv 2607.13477](https://arxiv.org/pdf/2607.13477)
- **Describer hallucination is genre-driven and over-decorating:** GPT-4o and Gemini showed genre-driven hallucination, and Music Flamingo over-decorates. — [Music Flamingo](https://arxiv.org/html/2511.10289)
- **Cue-following:** LALMs flip toward user-supplied answers in a majority of cases (SYAUDIO). A rating prompt containing our expectations would bias both the description and the score. — [SYAUDIO](https://arxiv.org/html/2601.23149)
- **Reasoning can fabricate evidence:** reasoning can fabricate supporting evidence for a wrong verdict, which matters if the describer is asked "why". — [arXiv 2601.03615](https://arxiv.org/html/2601.03615v1)
- **Text-only answering:** text-only LLMs can score well on music MCQ (56.4% on MuChoMusic). A text judge working from descriptions will sound confident whether or not the description is grounded. — [arXiv 2504.00369](https://arxiv.org/html/2504.00369v2)

### Inferences
- **Describer:** no rating language. No "good", "cheap" or "rich" in the question. Ask for observable properties instead, e.g. "how many distinct synth layers; is there audible detuning, chorus or stereo width; how bright is the spectrum". Let the text judge map these to thin vs. rich.
- **Tagging for the judge:** have the describer tag each claim with a timestamp or window and a confidence. Have the judge down-weight claims in known-weak categories: voice count, voice age, presence-only claims, chord names and drum-machine model names.
- **Calibrating trust:** cross-check the describer against deterministic tools, such as BPM, key, a stem-separation vocal-activity detector and the artifact detectors. Agreement rates on these checkable attributes are a per-clip proxy for trusting the uncheckable ones. This matches the project's "notes are a witness, measure trust" principle.
- **Which questions to aggregate:** run two describers (Music Flamingo and AF-Next-Captioner) and/or two phrasings, and pass only agreed facts as "confident" to the judge. Disagreement is itself a useful signal for the ear queue.

### Gaps
- I found no study isolating rating bias, e.g. a positivity or leniency bias of LALMs scoring music on a 1–10 scale.
- No study tests describer-plus-text-judge pipelines for music against direct LALM judging.
- Whether a text judge can detect hallucinated descriptions is unmeasured for music.
