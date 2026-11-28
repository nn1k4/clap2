# Official prompting guidance: NVIDIA Music Flamingo and Audio Flamingo Next (AF-Next)

Research date: 2026-11-05. Sources were read from raw files: model-card README.md, chat_template.jinja, generation_config.json, the Space app.py files, the arXiv HTML pages, and the dataset cards. Dates come from the HF API (createdAt / lastModified).

Source versions:
- `nvidia/music-flamingo-hf`: MF v1. Created 2025-11-10, last modified 2026-10-05. The card says "🚨 Note: We have released a new and more powerful checkpoint" and points to 2601.
- `nvidia/music-flamingo-2601-hf`: created 2026-01-01, last modified 2026-04-09. The card says "Model Version: v1.0".
- `nvidia/music-flamingo-think-2601-hf`: created 2026-02-15, last modified 2026-04-07. **This is a Music Flamingo thinking checkpoint that was not on the original source list.**
- `nvidia/audio-flamingo-next-hf`, `-think-hf`, `-captioner-hf`: created 2026-04-05, last modified 2026-05-13.
- HF Spaces `nvidia/music-flamingo` and `nvidia/audio-flamingo-next{,-think,-captioner}`: last modified 2026-07-20.
- Papers: Music Flamingo, arXiv 2511.10289 (Nov 2025). AF-Next, arXiv 2604.10905 (Apr 2026).
- GitHub NVIDIA/audio-flamingo: the `main` README covers MF and AF3. AF-Next is not in the main README, so the AF-Next guidance lives on HF.

---

## 1. Officially recommended prompt templates for music (captioning, QA, structure, instruments, vocals, lyrics, timestamps)

### Takeaway
NVIDIA gives a small set of verbatim prompts. Music Flamingo uses long, multi-aspect caption prompts that name genre, tempo/BPM, key, chords, instruments, production, mood and structure. AF-Next uses one "Music Captioning" prompt plus a lyrics prompt. Neither model family has an official music-specific timestamp prompt. Timestamp prompts exist only in generic form (AF-Next Captioner and Think).

### Cited Findings
**Music Flamingo (2601 and Think-2601 cards, MF Space). Exact strings:**
- Default and main caption prompt: `Describe this track in full detail - tell me the genre, tempo, and key, then dive into the instruments, production style, and overall mood it creates.` It appears in the card examples and as the default `value=` of the Prompt field in the MF Space. — [MF-2601 card](https://huggingface.co/nvidia/music-flamingo-2601-hf); [MF Space app.py](https://huggingface.co/spaces/nvidia/music-flamingo/blob/main/app.py)
- Technical plus emotional caption: `Write a rich caption that blends the technical details (genre, BPM, key, chords, mix) with how the song feels emotionally and dynamically as it unfolds.` — [MF-2601 card](https://huggingface.co/nvidia/music-flamingo-2601-hf)
- Lyrics, structured with sections: `Generate a structured lyric sheet from the input music.` — [MF-2601 card](https://huggingface.co/nvidia/music-flamingo-2601-hf); [MF Space app.py](https://huggingface.co/spaces/nvidia/music-flamingo/blob/main/app.py)
- Lyrics-structure QA from the Space examples: `Which line directly precedes the chorus?` — [MF Space app.py](https://huggingface.co/spaces/nvidia/music-flamingo/blob/main/app.py)
- Follow-up turn in multi-turn: `What instruments stand out the most?` — [MF-2601 card](https://huggingface.co/nvidia/music-flamingo-2601-hf)
- Training-example prompts, which show the style of the training targets:
  - `Break the track down like a critic - list its tempo, key, and chordal motion, then explain the textures, dynamics, and emotional impact of the performance.`
  - `Describe this song from both a technical and artistic lens: mention tempo, harmony, and instrumentation, but also mood, lyrical themes, and structure.`

  The target answer has this shape: "This Eurodance track operates at 150 BPM in E major, with harmonic movement centering on the I-vi-IV-V family. The production features layered synth arpeggios, a four-on-the-floor kick pattern, and a mezzo-soprano lead vocal with bright timbre. Dynamically, the track builds through verses into an anthemic chorus…" — [MF-2601 card](https://huggingface.co/nvidia/music-flamingo-2601-hf)
- Short factual QA in the MF v1 card's training example: `What's the key of this song?` → `D major`; `What's the bpm of this song?` → `87`. The answers are one short value. — [MF v1 card](https://huggingface.co/nvidia/music-flamingo-hf)
- Audio only, with no text: the card shows an "audio only" example, a conversation with only `{"type": "audio", ...}` in it. — [MF-2601 card](https://huggingface.co/nvidia/music-flamingo-2601-hf)

**AF-Next (the Prompt Guide table is identical on all three cards):**
- Music Captioning: `Summarize the track with precision: mention its musical style, BPM, key, arrangement, production choices, and the emotions or story it conveys.` Recommended checkpoints: `Captioner`, `Instruct`, `Think`. — [AF-Next card](https://huggingface.co/nvidia/audio-flamingo-next-hf)
- Lyrics: `Generate a lyrics transcription from the input song.` Recommended: `Instruct`, `Captioner`, `Think`. — [AF-Next card](https://huggingface.co/nvidia/audio-flamingo-next-hf)
- Short Audio Captioning: `Generate a caption for the input audio.` Long Audio Captioning: `Generate a detailed caption for the input audio. In the caption, transcribe all spoken content by all speakers in the audio precisely.` Both recommend Captioner and Think. — [AF-Next card](https://huggingface.co/nvidia/audio-flamingo-next-hf)
- Instruct card example with timestamps (generic, not music): `Transcribe the speech, identify important background sounds, and mention approximate timestamps for key events.` — [AF-Next card](https://huggingface.co/nvidia/audio-flamingo-next-hf)
- Default prompt in the AF-Next Instruct Space: `Describe everything audible in this clip, including speech, environmental sounds, music, pacing, and overall structure.` Its examples include the music captioning and lyrics prompts above. — [AF-Next Space app.py](https://huggingface.co/spaces/nvidia/audio-flamingo-next/blob/main/app.py)
- Captioner Space, timestamps: `timestamp_question = "Describe all events in the audio with start and end times."` — [AF-Next-Captioner Space app.py](https://huggingface.co/spaces/nvidia/audio-flamingo-next-captioner/blob/main/app.py)
- Captioner card, "Prompting Tip": "AF-Next-Captioner responds best to prompts like:"
  - "Write a rich caption of the full audio."
  - "Describe how the audio scene evolves over time."
  - "Give a timestamped summary with speaker and sound-event details."

  The card example: `Write a detailed caption of this audio. Cover the speakers, background sounds, major events, and how the scene changes over time.` — [AF-Next-Captioner card](https://huggingface.co/nvidia/audio-flamingo-next-captioner-hf)
- Think Space, timestamped structure (the closest thing to an official prompt for song sections): `Reason with timestamps before answering. What are the major transitions in this recording, and when do they happen?` The Space default is `Reason step by step with timestamps before answering. Explain the most important events in order and cite the audio evidence for each step.` — [AF-Next-Think Space app.py](https://huggingface.co/spaces/nvidia/audio-flamingo-next-think/blob/main/app.py)
- The authors state a general principle: "Prompting matters: this checkpoint is strongest when the task and output format are explicit. Ask directly for QA, ASR, AST, timestamps, or speaker labels instead of using a generic prompt." (Instruct). The Captioner equivalent: "strongest when you ask explicitly for a dense caption, timestamped scene summary, lyrics, or a speaker-aware breakdown." — [AF-Next card](https://huggingface.co/nvidia/audio-flamingo-next-hf); [Captioner card](https://huggingface.co/nvidia/audio-flamingo-next-captioner-hf)

### Inferences
- The official MF prompts list aspects explicitly, in this order: technical parameters first (genre, tempo, key), then instruments and production, then mood, structure and lyrics. This order matches the order of aspects in the MF-Skills captions (see section 2), so the prompt "recalls" the format of the training targets.
- For song sections with timestamps, the nearest official building blocks are the Captioner prompt `Describe all events in the audio with start and end times.` and the Think prompt `Reason with timestamps before answering. What are the major transitions...`. A music-specific wording such as "list the sections (intro/verse/chorus…) with start and end times" would be our own extrapolation, not an author recommendation.

### Gaps
- The exact prompt texts in MF paper Appendix H (Figures 21–26) are images in the arXiv HTML and could not be extracted as text. These are the prompts used to generate MF-Skills/MF-Think, not inference prompts.
- I did not check the project pages (research.nvidia.com/labs/adlr/MF/, musicflamingo-nv-umd.github.io, afnext-umd-nvidia.github.io) or the transformers docs for the MusicFlamingo / AudioFlamingo3 classes. They may hold more demo prompts.
- I found no official MF prompt for timestamped sections.

---

## 2. What the training data reveals about which question styles work best

### Takeaway
MF is trained on very long, multi-aspect captions (about 452 words on average) and on QA across five or more "skills". Multiple-choice questions were deliberately rebuilt with many distractors to reduce guessing. AF-Next adds MF-Skills, long captions of real-world long audio (5–30 min), and a temporal chain of thought averaging 446 words. Both families therefore suit open, detailed requests better than one-word questions. MF was additionally trained on short numeric answers about key and BPM.

### Cited Findings
- MF-Skills captions cover these aspects, in this order: "a) low-level information (tempo, BPM, keys), b) instrumentation & production, c) lyrics, and lyrical themes (including structural segmentations such as verses, choruses, and bridges), d) song structure & dynamics e) theoretical insight (e.g., chord transitions and harmonic movements) and f) overall mood & context. Our final captions have an average of 451.65 words." — [MF paper, §3.2](https://arxiv.org/html/2511.10289)
- The MF-Skills metadata came from MIR tools rather than an LLM: "madmom (beat), essentia (key), Chordino (chords), Parakeet (lyrics)". About 5.2M examples (about 3.4M captions and 1.8M QA) over about 3M full-length songs from many cultures. — [MF paper](https://arxiv.org/html/2511.10289); [MF-Skills card](https://huggingface.co/datasets/nvidia/MF-Skills) (creation date 2025/07/10)
- The QA covers five skills: "a) Temporal understanding, b) Attribute identification, c) Harmonic & theoretical analysis, d) Lyric and vocal grounding, e) Comparative and structural reasoning". The dataset card lists more: Mood & Affective Understanding, Production & Stylistic Analysis, and Captions. — [MF paper](https://arxiv.org/html/2511.10289); [MF-Skills card](https://huggingface.co/datasets/nvidia/MF-Skills)
- MCQ questions were rebuilt: "reframe MCQ-style questions to reduce language priors and guessing". Up to 10 options were added, for example (A)…(J) for a genre question. Existing captions were corrected for tempo, key and timbre against metadata, and lyrical themes were added. — [MF paper](https://arxiv.org/html/2511.10289)
- The training record format puts the question after the `<sound>` token: `"value": "<sound>\nThe Question."`. — [MF-Skills card](https://huggingface.co/datasets/nvidia/MF-Skills)
- MF-Think contains about 176k CoT examples (about 117k QA and 59k captions). The reasoning is "long, theory-grounded", and each step was checked against the audio; chains with more than 30% wrong steps were discarded. — [MF paper, §3.3](https://arxiv.org/html/2511.10289)
- The GRPO reward for captions is a "Structured Thinking Reward". It checks the caption against ground-truth metadata fields: `Genre, BPM, Key, Meter, Structure (Intro, Verse, Verse, Bridge, Solo, Chorus, Outro), Instruments, Vocal Character, Lyric Themes…`. — [MF paper](https://arxiv.org/html/2511.10289)
- AF-Think (AF3) has 500K "multiple-choice and open-ended audio QA triplets, where each answer is augmented with a short thought prefix … and a special suffix to trigger thinking only when requested". — [AF-Think card](https://huggingface.co/datasets/nvidia/AF-Think)
- AF-Next long data: more than 200K internet videos of 5–30 minutes. Segment captions were made per 10-second window and merged into a single caption. The synthesized QA is mainly "needle-in-the-haystack QA, temporal understanding QA, and subscene QA". The authors state: "We do not synthesize other QA types for long audio, as we found our current pipeline less robust for those settings and more prone to hallucination." — [AF-Next paper, §2.2](https://arxiv.org/html/2604.10905)
- AF-Next music data: "We incorporate data from Music Flamingo into the training mixture, including captioning and QA data from MF-Skills. In addition, we expand our music-to-lyrics data, particularly for non-English songs". — [AF-Next paper](https://arxiv.org/html/2604.10905)
- AF-Think-Time has about 43K question–answer–thought-chain triplets, averaging 446.3 words of reasoning. Sources are trailers, movie recaps, mystery stories and multi-party conversations. These are not music. — [AF-Next paper](https://arxiv.org/html/2604.10905); [AF-Next-Think card](https://huggingface.co/nvidia/audio-flamingo-next-think-hf)
- AF-Next multi-turn chat: about 30K samples. Safety and instruction following: about 386K. — [AF-Next paper](https://arxiv.org/html/2604.10905)

### Inferences
- MF's caption targets are a long narrative of about 450 words in a fixed order of aspects. A multi-aspect caption request (the official MF prompts) is therefore closest to the training distribution. Narrow point questions about key and BPM are also covered, both by the short QA and by the reward fields.
- The Structured Thinking Reward fields (Genre, BPM, Key, Meter, Structure, Instruments, Vocal Character, Lyric Themes) form a natural checklist. A prompt that asks for these fields explicitly will probably push the model toward what RL rewarded. This is an inference: no source says that such a prompt raises accuracy.
- AF-Next's temporal CoT was trained on non-music material. For section timestamps in songs, its strength is the general RoTE timestamp grounding, not music-specific training.

### Gaps
- MF-Skills and AF-Think are gated (access requested with an institutional email), so I could not see the actual question wordings. The question styles are known only from the paper's description and the card examples.
- I found no data on which wording gives MF the best key/BPM accuracy.

---

## 3. Instruct vs Think vs Captioner (AF-Next) and MF vs MF-Think: purpose, and which suits a dense timestamped description

### Takeaway
Per the authors, Captioner is the most verbose and descriptive, and is recommended for "dense long-form captions, timestamped scene breakdowns". Instruct is the default for direct answers. Think produces long reasoning with timestamps before the answer. For a dense timestamped track description, the official tables point to Captioner first, then Think. For music captioning, the table lists all three variants.

### Cited Findings
- The variants table, verbatim: Instruct "default QA, chat, ASR / AST, and direct assistant-style answers"; Think "explicit multi-step reasoning, timestamp-grounded evidence, and longer reasoning traces"; Captioner "dense long-form captions, timestamped scene breakdowns, and more descriptive outputs". — [AF-Next card](https://huggingface.co/nvidia/audio-flamingo-next-hf)
- Instruct is "best for … music captioning and broad audio description when you want a direct answer instead of a dense long-form caption". — [AF-Next card](https://huggingface.co/nvidia/audio-flamingo-next-hf)
- Captioner: "Because this checkpoint comes before the RL-based assistant alignment stage, it is often more verbose and more caption-like than `nvidia/audio-flamingo-next-hf`. If you want chat-oriented or safer assistant-style behavior, use the instruct checkpoint instead." Captioner is the end of mid-training (with long-audio captioning and QA added). Instruct is Captioner plus GRPO. Think is Instruct plus SFT on AF-Think-Time plus GRPO. — [Captioner card](https://huggingface.co/nvidia/audio-flamingo-next-captioner-hf); [AF-Next paper §2.2.2](https://arxiv.org/html/2604.10905)
- Benchmarks: MMAU v05.15.25 averages are Instruct 74.20, Think 75.01, Captioner 75.76. MMAR: 59.7, 61.0 and 63.0 respectively. The Captioner result is a pipeline: "we use the model to generate a caption for the audio and prompt GPT-5.2 in text-only mode with the caption and the associated question." — [AF-Next paper](https://arxiv.org/html/2604.10905); [Captioner card](https://huggingface.co/nvidia/audio-flamingo-next-captioner-hf)
- Think-mode music: the MMAU music subcategory with Captioner is 75.3. MuchoMusic: AF-Next 75.6 vs Music Flamingo 74.5. SongCaps (GPT5 judge): AF-Next coverage 8.8 and correctness 8.9, vs Music Flamingo 8.8 and 8.0 in the MF paper. — [AF-Next paper](https://arxiv.org/html/2604.10905); [MF paper](https://arxiv.org/html/2511.10289)
- The authors note a limitation: evaluation "does not yet fully cover all AF-Next capabilities, including diarization, timestamped captioning, and voice-to-voice interaction". — [Captioner card](https://huggingface.co/nvidia/audio-flamingo-next-captioner-hf); [AF-Next paper, Limitations](https://arxiv.org/html/2604.10905)
- MF-Think-2601: "is the Chain-of-Thought version of the original Music Flamingo … It may first generate reasoning traces enclosed in `<think> ... </think>`, then output the final answer afterwards. Use sufficiently large `max_new_tokens` to avoid truncating reasoning + answer." — [MF-Think-2601 card](https://huggingface.co/nvidia/music-flamingo-think-2601-hf)

### Inferences
- The SongCaps comparison (8.9 correctness for AF-Next vs 8.0 for MF) comes from two different papers. The MF score is likely v1 rather than 2601, and the judge may differ ("GPT5" in both). The comparison is indicative only.
- Captioner was not RL-aligned, so it is prone to verbosity and probably to more "decoration". Instruct is more concise. Think spends tokens on reasoning, and its reasoning was trained on non-music material.

### Gaps
- There is no official comparison of the three AF-Next variants on timestamp accuracy for music sections.
- The authors give no metrics for MF-Think-2601 vs MF-2601.

---

## 4. System prompt, chat template, special tokens, and the "think" switch

### Takeaway
The chat templates are ChatML (`<|im_start|>`/`<|im_end|>`), and the audio becomes a `<sound>` token at the start of the user turn. If you do not pass a system message, the template inserts a built-in system prompt automatically. That prompt is "You are Music Flamingo…" for MF-2601/Think, "You are Audio Flamingo-Next…" for AF-Next, and "You are a helpful assistant." for MF v1 and AF3. If you pass your own system message, the built-in one is replaced. The cards never recommend changing the system prompt. "Think" is controlled by the choice of checkpoint (Think vs non-Think) and by an explicit request in the prompt. There is no documented flag such as `enable_thinking`.

### Cited Findings
- The built-in system prompt of AF-Next (Instruct, Think and Captioner are identical), verbatim: `You are Audio Flamingo-Next, a multimodal assistant for language and audio. On each turn you receive an optional audio clip which may contain speech, music, or ambient sounds and optional text, you will receive at least one or both; use your world knowledge and reasoning to help the user with any task. Interpret the entirety of the content of any input audio—regardless of whether the user calls it audio, speech, music, or sound.` — [AF-Next chat_template.jinja](https://huggingface.co/nvidia/audio-flamingo-next-hf/blob/main/chat_template.jinja)
- The built-in system prompt of MF-2601 and MF-Think-2601 (the templates are byte-identical), verbatim, typos included: `You are Music Flamingo, a multimodal assistant for language and music. On each turn you receive an audio clip which contains music and optional text, you will receive at least one or both; use your world knowledge and reasoning to help the user with any task. Interpret the entirety of the content any input music--regardlenss of whether the user calls it audio, music, or sound.` — [MF-2601 chat_template.jinja](https://huggingface.co/nvidia/music-flamingo-2601-hf/blob/main/chat_template.jinja); [MF-Think-2601 chat_template.jinja](https://huggingface.co/nvidia/music-flamingo-think-2601-hf/blob/main/chat_template.jinja)
- MF v1 (`music-flamingo-hf`) and AF3-hf use `You are a helpful assistant.` — [MF v1 chat_template.jinja](https://huggingface.co/nvidia/music-flamingo-hf/blob/main/chat_template.jinja); [AF3-hf chat_template.jinja](https://huggingface.co/nvidia/audio-flamingo-3-hf/blob/main/chat_template.jinja)
- Template logic, all variants: `{% if messages[0]['role'] != 'system' %}<|im_start|>system ...<|im_end|>{% endif %}`. For each message, if there is audio, `<sound>` is emitted first, followed by all text parts joined together. The order of text and audio inside `content` does not matter: `<sound>` always comes first. `add_generation_prompt` → `<|im_start|>assistant`. — [AF-Next chat_template.jinja](https://huggingface.co/nvidia/audio-flamingo-next-hf/blob/main/chat_template.jinja)
- The model cards show no examples with a custom system message. — [AF-Next card](https://huggingface.co/nvidia/audio-flamingo-next-hf); [MF-2601 card](https://huggingface.co/nvidia/music-flamingo-2601-hf)
- AF-Next-Think "may emit reasoning traces enclosed in `<think> ... </think>` before giving the final answer". On triggering: "this checkpoint is strongest when you explicitly request step-by-step, timestamp-grounded reasoning and then a final answer". Suggested phrases: "Reason step by step with timestamps, then give the final answer.", "Ground your explanation in moments from the audio.", "Identify the relevant events first, then answer." — [AF-Next-Think card](https://huggingface.co/nvidia/audio-flamingo-next-think-hf)
- The MF paper's think mode was trained with a suffix appended to the question during SFT on MF-Think: `Output the thinking process in <think> </think> and final answer in <answer> </answer>`. The GRPO format reward checks the structure `<think>…</think><answer>…</answer>`. — [MF paper §3.3](https://arxiv.org/html/2511.10289)
- AF3 (background): think mode via the `think` PEFT adapter and a suffix in the prompt: `Generate a detailed caption for the input audio, describing all notable speech, sound, and musical events comprehensively. In the caption, transcribe all spoken content by all speakers in the audio precisely.\nPlease think and reason about the input music before you respond.` — [AF3-hf card](https://huggingface.co/nvidia/audio-flamingo-3-hf)
- The MF-Think-2601 card examples use ordinary prompts (`Describe this track in full detail - ...`) with no special suffix, and say it "may first generate reasoning traces enclosed in `<think> ... </think>`". — [MF-Think-2601 card](https://huggingface.co/nvidia/music-flamingo-think-2601-hf)

### Inferences
- If you write your own system message, you lose the built-in prompt the model was apparently trained or aligned with. That prompt includes "use your world knowledge and reasoning" and "Interpret the entirety of the content". The safe default is to pass no system message. This is an inference: the authors do not discuss the effect of the system prompt.
- For MF-Think-2601, appending the training suffix `Output the thinking process in <think> </think> and final answer in <answer> </answer>` probably reproduces the paper's training format most faithfully. The 2601 card does not require it, though, and this needs checking by ear or by experiment.
- Downstream, strip `<think>…</think>` (and `<answer>` tags if they appear). The AF-Next-Think card says so explicitly: "downstream systems may need to strip the `<think>` blocks".

### Gaps
- It is not documented whether MF-Think-2601 always emits `<think>` or only on request, or whether it emits `<answer>` tags.
- There is no official evaluation of the effect of a custom system prompt.

---

## 5. Generation settings

### Takeaway
The authors' own demos (all HF Spaces) use greedy decoding (the default `do_sample=False`) with `max_new_tokens=4096` and `repetition_penalty=1.2`. The AF-Next cards use `repetition_penalty=1.2`, with `max_new_tokens` of 1024 for Instruct, 2048 for Captioner and 4096 for Think. The MF cards also mention a sampling option, `temperature 0.7, top_p 0.9`, presented as "you can tune", not as a recommendation. No source uses `num_beams`.

### Cited Findings
- MF Space: `MODEL_ID = "nvidia/music-flamingo-2601-hf"`, `model.generate(**batch, max_new_tokens=4096, repetition_penalty=1.2)`, `skip_special_tokens=True, clean_up_tokenization_spaces=False`, bf16 on GPU. — [MF Space app.py](https://huggingface.co/spaces/nvidia/music-flamingo/blob/main/app.py)
- All three AF-Next Spaces: `max_new_tokens=4096, repetition_penalty=1.2`. — [AF-Next Space](https://huggingface.co/spaces/nvidia/audio-flamingo-next/blob/main/app.py); [Think Space](https://huggingface.co/spaces/nvidia/audio-flamingo-next-think/blob/main/app.py); [Captioner Space](https://huggingface.co/spaces/nvidia/audio-flamingo-next-captioner/blob/main/app.py)
- AF-Next cards: Instruct `max_new_tokens=1024, repetition_penalty=1.2`. Captioner `max_new_tokens=2048, repetition_penalty=1.2`. Think `max_new_tokens=4096, repetition_penalty=1.2`, with the note "Use a larger `max_new_tokens` budget than the instruct model because reasoning traces can be long." All load in `torch_dtype=torch.bfloat16`. — [AF-Next](https://huggingface.co/nvidia/audio-flamingo-next-hf); [Captioner](https://huggingface.co/nvidia/audio-flamingo-next-captioner-hf); [Think](https://huggingface.co/nvidia/audio-flamingo-next-think-hf)
- MF-2601 card: examples use `max_new_tokens=500`. The "Generation options" section shows `{"max_new_tokens": 256, "do_sample": True, "temperature": 0.7, "top_p": 0.9}` under the heading "You can tune decoding similar to other text-generation models". MF v1 examples use `max_new_tokens=1024`. MF-Think-2601 examples use `max_new_tokens=2048`, and its options section shows the same 0.7/0.9 with 2048. — [MF-2601](https://huggingface.co/nvidia/music-flamingo-2601-hf); [MF v1](https://huggingface.co/nvidia/music-flamingo-hf); [MF-Think-2601](https://huggingface.co/nvidia/music-flamingo-think-2601-hf)
- `generation_config.json` for all MF, AF-Next and AF3-hf checkpoints: `max_new_tokens: 2048`, with no sampling parameters, so decoding is greedy by default. — [AF-Next generation_config.json](https://huggingface.co/nvidia/audio-flamingo-next-hf/blob/main/generation_config.json); [MF-2601 generation_config.json](https://huggingface.co/nvidia/music-flamingo-2601-hf/blob/main/generation_config.json)
- MF card limit: "Output … Max Text Length: 2048 tokens". Input: up to 24,000 text tokens. Audio up to 20 minutes for 2601, processed in 30-second windows. The MF v1 card contradicts itself, giving both 10 and 20 minutes. — [MF-2601 card](https://huggingface.co/nvidia/music-flamingo-2601-hf); [MF v1 card](https://huggingface.co/nvidia/music-flamingo-hf)
- AF-Next audio: "The processor expects mono `16 kHz` audio", 30-second windows, up to 1800 s (30 min). LLM context extended to 128k. — [AF-Next card](https://huggingface.co/nvidia/audio-flamingo-next-hf); [AF-Next paper](https://arxiv.org/html/2604.10905)
- AF3 vLLM example (background): `SamplingParams(max_tokens=4096, temperature=0.0, repetition_penalty=1.2)`. — [AF3-hf card](https://huggingface.co/nvidia/audio-flamingo-3-hf)
- The MF Space code comment says audio is decoded "to MONO float32 at 16 kHz by default … Processor assumes mono 1-D audio". — [MF Space app.py](https://huggingface.co/spaces/nvidia/music-flamingo/blob/main/app.py)

### Inferences
- The de facto author recipe for accurate factual answers is greedy decoding plus `repetition_penalty=1.2` plus a large token budget (2048–4096). Sampling at 0.7/0.9 is offered as an option, probably for variety rather than accuracy.
- MF's card limit of 2048 output tokens conflicts with the Spaces' `max_new_tokens=4096`. In practice, a budget above 2048 is safe as a ceiling, but the training targets are much shorter (about 450 words in captions).

### Gaps
- There are no ablations of temperature or repetition_penalty against accuracy. The value 1.2 is simply what all the official examples use.

---

## 6. Language: Russian versus English plus translation

### Takeaway
All MF and AF-Next model cards are tagged `language: en`. The training texts (captions, QA, CoT) were generated in English. Multilingual content enters only on the audio side: multilingual ASR/AST, non-English lyrics, and songs from many cultures. The authors make no claim that the models answer reliably in Russian. Prompting in English and translating the answer afterwards matches the training distribution.

### Cited Findings
- `language: - en` appears in the metadata of the MF-2601, MF v1, AF-Next and MF-Skills cards. — [MF-2601 card](https://huggingface.co/nvidia/music-flamingo-2601-hf); [AF-Next card](https://huggingface.co/nvidia/audio-flamingo-next-hf); [MF-Skills card](https://huggingface.co/datasets/nvidia/MF-Skills)
- MF added "large-scale multilingual ASR data (sources Emilia, CoVoST, MUST, Amazon-SIFT)" to "capture global vocal diversity". MF has lower lyrics WER "on Chinese and English lyrics transcription". The paper's qualitative analysis covers Spanish, French, Portuguese, Russian ("Trava u doma") and other songs. — [MF paper](https://arxiv.org/html/2511.10289)
- AF-Next expanded "music-to-lyrics data, particularly for non-English songs". It added multilingual ASR/AST (Emilia, CoVoST, MUST, Amazon-SIFT, ALI meeting, aidatatang, aishell, Granary). The AST prompt template is `Translate any speech you hear from <src_lang> into <tgt_lang>.` — [AF-Next paper](https://arxiv.org/html/2604.10905); [AF-Next card](https://huggingface.co/nvidia/audio-flamingo-next-hf)
- AF-Next limitation: "low-resource languages, rare sound events, and specialized domains remain underrepresented". — [AF-Next card](https://huggingface.co/nvidia/audio-flamingo-next-hf)
- The backbone is Qwen2.5-7B, a multilingual text LLM. — [AF-Next paper](https://arxiv.org/html/2604.10905); [MF-2601 card](https://huggingface.co/nvidia/music-flamingo-2601-hf)

### Inferences
- The music skills (key, BPM, chords, structure, the caption narrative) were learned only from English-language targets. A prompt in Russian moves the model away from the trained format, and its answer quality has not been measured by anyone. The safer approach is to give the instruction in English and translate the answer separately.
- Russian-language lyrics transcription (audio→text in Russian) may work because of the multilingual ASR and lyrics data. Accuracy for Russian is not reported. MF reports WER only for Chinese and English.

### Gaps
- I found no official measurements or statements about answering in Russian or in other non-English output languages for music tasks.

---

## 7. What Music Flamingo does that AF-Next does not, and the reverse

### Takeaway
MF is a music specialist. It has MIR metadata in its training targets (madmom, essentia, Chordino, Parakeet), music-theory CoT (MF-Think), and RL with a reward on the fields Genre, BPM, Key, Meter, Structure, Instruments, Vocal Character and Lyric Themes. Its authors claim strength in tempo, key and section-level harmonic analysis, and admit over-specification of chords. AF-Next is a generalist that includes MF-Skills in its mix. It adds 30-minute audio, a 128k context, timestamped captioning, temporal CoT and multi-turn chat, and it reports music metrics at or above MF's (MuchoMusic, SongCaps). AF-Next has no music-theory CoT.

### Cited Findings
- MF, from the authors' qualitative analysis: "Strongest on measurable facts (tempo/key) and the only model to consistently reconcile metadata major vs. relative-minor centers … Best overall at section-level reasoning and harmonic intent, but occasionally over-decorates with color chords or speculative percussion." — [MF paper, Appendix](https://arxiv.org/html/2511.10289)
- MF's failure modes: "Mistakes usually in relative major/minor"; "sometimes inaccurate with chords/voicings/structure. Sometimes hallucinates genre-related elements"; "Its main failure mode was over-specification: occasionally asserting colorful altered/extended chords or percussion layers not supported by public charts". Also: "genre misclassification leads to production hallucinations". On tempo, MF sometimes gives double time (for example about 158 BPM where the felt pulse is about 79). — [MF paper, Appendix](https://arxiv.org/html/2511.10289)
- MF's encoder is weak on key. Whisper-based encoders (including AF3's, which MF uses) have "high accuracy for genre classification but comparatively low accuracy for the key classification task" compared with MERT. — [MF paper, Appendix G](https://arxiv.org/html/2511.10289)
- MF limitations: "(i) limited understanding of underrepresented or skewed cultural traditions … (ii) gaps in specialized tasks, such as fine-grained piano technique recognition and other instrument-specific skills". — [MF paper, §5](https://arxiv.org/html/2511.10289)
- MF uses RoTE (timestamp-based) "to capture these transitions … chord progressions, tempo, key changes, and vocal dynamics". Context is about 24k tokens and audio up to 20 minutes. — [MF paper §3.2](https://arxiv.org/html/2511.10289); [MF-2601 card](https://huggingface.co/nvidia/music-flamingo-2601-hf)
- MF metrics: MMAU-Music 76.83, MMAU-Pro-Music 65.6, MuchoMusic 74.58, NSynth 80.76, Medley-Solos 90.86, SongCaps human 8.3, LLM-judge correctness 8.0 and coverage 8.8. — [MF paper](https://arxiv.org/html/2511.10289)
- AF-Next music metrics: NSynth instrument 81.7, Medley-Solos 92.13, MuchoMusic 75.6 ("compared to Music Flamingo's 74.5"), SongCaps coverage 8.8 and correctness 8.9. — [AF-Next paper](https://arxiv.org/html/2604.10905)
- AF-Next adds: audio up to 30 minutes and 128k context, RoTE, long-form captioning of real-world audio, multi-talker ASR and diarization, multi-audio input, multi-turn chat, and AF-Think-Time (temporal CoT on non-music material). — [AF-Next paper](https://arxiv.org/html/2604.10905); [AF-Next card](https://huggingface.co/nvidia/audio-flamingo-next-hf)
- AF-Next lacks a music-specific CoT or a music reward. Its CoT stage uses AF-Think-Time ("trailers, movie recaps, mystery stories, and long-form multi-party conversations"). — [AF-Next paper](https://arxiv.org/html/2604.10905)
- MF prompts, by the authors' description, "recast conventional tasks … into comprehensive formulations that demand deliberate, step-by-step reasoning". Example: a caption that "progressively connect[s] surface properties (tempo, key) with higher-level structures (harmony, form, production, lyrics)". — [MF paper](https://arxiv.org/html/2511.10289)

### Inferences
- For key, tempo, chords and section-by-section harmonic analysis, MF and MF-Think-2601 are the authors' intended tool. Their documented risks are invented colour chords and percussion, relative major/minor confusion, and double tempo. These answers need cross-checking against MIR tools, which are the same tools MF-Skills was built from.
- For temporal grounding (when a section starts or ends) on long tracks, and for lyrics in non-English songs, AF-Next (Captioner or Think) is the likelier candidate. That follows from the authors' emphasis, not from a direct music comparison.
- Both families share the same encoder heritage (AF-Whisper), so the key weakness noted for MF probably carries over to AF-Next. This is an inference: AF-Next does not measure key.

### Gaps
- I found no official head-to-head comparison of MF-2601 or MF-Think-2601 against AF-Next on key, BPM, chords or section timestamps.
- MF-2601 differs from MF v1 by an unknown amount. The card says only "new and more powerful checkpoint", with no metrics.
