# Лирика и партитура в каверах YuE2 (m-a-p/YuE2-3B, рантайм yue2.cpp)

Состояние на ноябрь 2026. Пометки надёжности: **[DOC]** — прямо документировано в
первичном источнике; **[INFER]** — вывод из документированных фактов; **[ANECDOTE]** —
сообщество / вторичный источник.

Первичные источники, прочитанные целиком (raw-файлы):
`engival/yue2.cpp` — `README.md`, `SPEC.md`, `SPEC_AR.md`, `SPEC_SECTIONS.md`,
`src/STATUS_SECTIONS.md`, `docs/SCORE_RECIPES.md`, `docs/examples/README.md`,
`docs/examples/song.abc`; `m-a-p/YuE2-3B` → `examples/tonight-awake.json`;
`Ornn8/yue2-cover` → `README.md`.

---

## 1. `[Section]`-теги в лирике: какие имена, принимаются ли неизвестные, обязано ли совпадать со структурой партитуры, что делает `--no-tags`

### Takeaway

Лирика попадает в промпт **как сырой текст** между маркерами `[Tags]` и `[Lyrics]` —
никакой валидации тегов в yue2.cpp нет, любой `[маркер]` работает как обобщённый
разделитель секций. «Официальный» словарь — 8 имён (Intro, Verse, Pre-Chorus, Chorus,
Bridge, Interlude, Instrumental, Outro), но **соответствие `[Verse]` ↔ `% verse`
в партитуре статистически не выполняется** (измерено на 278 партитурах). И главное:
`--no-tags` **не имеет отношения к `[Section]`-тегам** — это подавление Vorbis-комментариев
в выходном FLAC/Opus.

### Cited Findings

- **[DOC] Точный формат промпта.** Лирика не парсится, а конкатенируется в текст:
  ```
  text = INSTRUCTIONS[cot] + "\n[Tags]\n" + style + "\n[Lyrics]\n" + lyrics + "\n"
  INSTRUCTIONS:
    off:    "Generate music with codec tokens from the given conditions."
    melody: "Generate a melody-only ABC transcription without chord symbols, then generate music with codec tokens from the given conditions."
    full:   "Generate a chord-annotated ABC transcription, then generate music with codec tokens from the given conditions."
  prefix_abc      = [EOD] + tokenize(NFC(text)) + [ABC_START]          (cot != off)
  prefix_semantic = prefix_abc + abc_ids + [ABC_END, MUSIC_START]
  cot == off:       [EOD] + tokenize(text) + [ABC_START, ABC_END, MUSIC_START]
  ```
  Константы: `EOD 151643, ABC_START 151847, ABC_END 151848, MUSIC_START 151851,
  MUSIC_END 151852, CODEC_OFFSET 151853, CODEC_SIZE 32768, CONTEXT 24576`.
  — [SPEC_AR.md §3](https://github.com/engival/yue2.cpp/blob/HEAD/SPEC_AR.md)
- **[DOC] В README требование к лирике только одно:** «`style` and `lyrics` are required
  strings … Lyrics carry `[Section]` tags on their own lines» — теги **на отдельных строках**,
  список имён не задан.
  — [yue2.cpp README §4](https://github.com/engival/yue2.cpp/blob/HEAD/README.md)
- **[DOC] Пример из README:**
  ```json
  {
    "style": "slow dream pop, reverb guitar, brushed drums, breathy female vocal",
    "lyrics": "[Verse]\nThe kettle sings a flat blue note\n\n[Chorus]\nStay a while, the rain is warm\n",
    "cot": "full",
    "seed": 1
  }
  ```
  — [yue2.cpp README](https://github.com/engival/yue2.cpp/blob/HEAD/README.md)
- **[DOC] Официальный пример от авторов модели** (`examples/tonight-awake.json`, City Pop,
  китайский) использует именно эти теги и в этом порядке:
  `[Intro]` (пустая) → `[Verse]` → `[Pre-Chorus]` → `[Chorus]` → `[Interlude]` (пустая) →
  `[Pre-Chorus]` → `[Chorus]` → `[Bridge]` → `[Chorus]` → `[Outro]`. Title-case, каждый тег
  на своей строке, между блоками пустая строка; внутри `[Chorus]` два повтора разделены
  пустой строкой. `[Intro]` и `[Interlude]` — **пустые блоки** (тег, затем сразу следующий тег).
  — [m-a-p/YuE2-3B examples/tonight-awake.json](https://huggingface.co/m-a-p/YuE2-3B/raw/main/examples/tonight-awake.json)
- **[ANECDOTE/вторично] «Официальный» словарь из 8 тегов:** `[Intro]`, `[Verse]`,
  `[Pre-Chorus]`, `[Chorus]`, `[Bridge]`, `[Interlude]`, `[Instrumental]`, `[Outro]`.
  Там же: «YuE2 treats any `[marker]` as a generic section marker», так что
  community-варианты (`[Verse 2]`, `Post-Chorus`, `Solo`, `Hook`, `Drop`, `Breakdown`,
  `Final Chorus`, свободные `[custom]`) тоже работают, но помечаются как non-official.
  — [comfy.icu node XB_YuE2Lyrics](https://comfy.icu/node/XB_YuE2Lyrics) (сторонний агрегатор;
  7 из 8 имён подтверждаются официальным `tonight-awake.json`, `[Instrumental]` — нет)
- **[ANECDOTE] Круглые скобки не распознаются:** «Round-bracket labels like `(Singer)`
  aren't recognized as section markers and may be sung» — то есть будут **спеты как слова**.
  — [comfy.icu node XB_YuE2Lyrics](https://comfy.icu/node/XB_YuE2Lyrics)
- **[DOC] Только поющиеся слова в лирику.** «Put only the words intended to be sung in the
  lyrics field» / «Keep musical instructions in **Style** rather than in the lyrics».
  Официальная ComfyUI-документация называет теги «such as `[Verse]`, `[Chorus]`, `[Bridge]`,
  and `[Outro]`» (список не исчерпывающий).
  — [ComfyUI YuE2 guide](https://docs.comfy.org/tutorials/audio/yue2/yue2)
- **[DOC] Квалификатор после двоеточия разрешён:** «Lyrics tags may carry a qualifier after a
  colon, `[Verse: uneasy]`, and the qualifier can differ from the original render's. Keep the
  standard word first, and keep every non-tag line identical to the original.»
  — [docs/SCORE_RECIPES.md §6](https://github.com/engival/yue2.cpp/blob/HEAD/docs/SCORE_RECIPES.md)
- **[DOC] ВАЖНО: `--no-tags` — про метаданные файла, не про лирику.** FLAC/Opus из `song`/`batch`
  несёт Vorbis-комментарии; без запроса пишутся `LYRICS` (лирика запроса), `ENCODER=yue2.cpp`
  и `YUE2_ID` (первые 16 hex-цифр SHA-256 от `semantic.npy`). «`--no-tags` writes none: the
  file as earlier versions made it. The standalone `yue2 vae` has no request and writes none.»
  Никогда не пишутся: style, seed, `id`, пути.
  — [yue2.cpp README «Tags in the FLAC»](https://github.com/engival/yue2.cpp/blob/HEAD/README.md)
- **[DOC] Словарь меток *в партитуре* закрыт и состоит из 6 имён** (замер по 1610
  model-written метках в 278 партитурах): `verse` 579, `chorus` 419, `interlude` 274,
  `intro` 258, `outro` 77, `bridge` 3. Форма метки: строка целиком, `"% "` + голое имя,
  без хвостового текста, столбец 0. `% intro` — первая метка во **всех** 258 партитурах,
  где она есть. После метки идёт `V: Vocal` 1609 раз из 1610.
  — [src/STATUS_SECTIONS.md §1](https://github.com/engival/yue2.cpp/blob/HEAD/src/STATUS_SECTIONS.md)
- **[DOC] Соответствие «лирика → метка партитуры» НЕ работает** (прямая цитата):
  «**The lyric → label mapping is not reliable, and that is worth saying loudly.**»
  - `[Pre-chorus]` есть в лирике **150 из 278** запросов, и планировщик **никогда** не пишет
    `% pre-chorus` — у этой секции вообще нет метки в партитуре;
  - число `% verse` отличается от числа `[Verse]`-тегов в **162 из 254** случаев;
  - одна и та же лирика из 10 тегов (`intro verse pre-chorus verse chorus bridge verse chorus
    verse outro`) дала **13 различных** последовательностей меток; лирика из одного `[Verse]`
    дала партитуру с **девятью** метками;
  - вывод источника: «So "the kth `[Verse]` becomes the kth `% verse`" is **false**» и
    «**name the section against a score you have, not against your lyrics**».
  — [src/STATUS_SECTIONS.md §1](https://github.com/engival/yue2.cpp/blob/HEAD/src/STATUS_SECTIONS.md)
- **[DOC] Метки партитуры следуют тегам лирики «по порядку»** — так это сформулировано в
  SCORE_RECIPES: «`% name` lines are section labels. They follow the `[Section]` tags of the
  lyrics in order», и «section label, one per `[Section]` tag in the lyrics». Это **прямо
  противоречит** замеру в STATUS_SECTIONS.md выше. Конфликт источников внутри одного репозитория:
  SCORE_RECIPES описывает намерение, STATUS_SECTIONS — измеренное поведение.
  — [docs/SCORE_RECIPES.md §1](https://github.com/engival/yue2.cpp/blob/HEAD/docs/SCORE_RECIPES.md)
  vs [src/STATUS_SECTIONS.md §1](https://github.com/engival/yue2.cpp/blob/HEAD/src/STATUS_SECTIONS.md)
- **[DOC] Инструментальная песня требует трёх вещей одновременно** (не одного тега):
  лирика пустая или только из тегов; у Vocal-линии партитуры нет звучащих нот; style-узел
  выставлен в instrumental. «Style alone doesn't remove singing».
  — [comfy.icu node XB_YuE2Lyrics](https://comfy.icu/node/XB_YuE2Lyrics) **[ANECDOTE]**;
  косвенно подтверждается `song.abc`, где интро/интерлюдия/аутро — это `V: Vocal` из одних `z`/`Z`
  с аккордовыми символами — [docs/examples/song.abc](https://github.com/engival/yue2.cpp/blob/HEAD/docs/examples/song.abc)

### Inferences

- **[INFER]** Теги не «распознаются» в техническом смысле вообще: yue2.cpp не разбирает лирику
  ни на этапе запроса, ни при токенизации (`tokenize` с `add_special=false,
  parse_special=false`). Любой `[...]` — это просто текст, на который модель научилась
  реагировать на претрейне. Отсюда: неизвестный тег не вызовет ошибки никогда; он просто
  даст слабее выраженный сигнал, чем частотное имя из словаря претрейна.
- **[INFER]** Практический словарь для надёжности: используйте ровно те 7 имён, которые
  подтверждены официальным примером (`Intro`, `Verse`, `Pre-Chorus`, `Chorus`, `Interlude`,
  `Bridge`, `Outro`), title-case, тег на отдельной строке, пустая строка между блоками.
  `[Instrumental]` — вероятный, но не подтверждённый первичным источником вариант;
  безопаснее добиться того же **пустым** блоком `[Interlude]` / `[Intro]` / `[Outro]`,
  как делает официальный пример.
- **[INFER]** `[inst]` в нижнем регистре нигде в первичных источниках не встречается.
  Он сработает (любой маркер принимается), но это неподтверждённая форма — предпочтительнее
  пустой `[Interlude]`.
- **[INFER]** Обязательно ли совпадение с партитурой: **нет на уровне валидации, да на уровне
  качества**. При подаче готовой партитуры (`abc`) этап написания партитуры пропускается, и
  теги лирики ни с чем не сверяются — но именно рассогласование даёт дрейф (см. §3).

### Gaps

- Нет первичного подтверждения, что `[Instrumental]` — реальный официальный тег; единственный
  источник — сторонний агрегатор comfy.icu.
- Нет данных о чувствительности к регистру (`[verse]` vs `[Verse]`). Источники противоречат
  друг другу (ComfyUI-гайды показывают оба), экспериментов не найдено.
- Нет первичного источника про `(Singer)`-подписи в круглых скобках.

---

## 2. Выравнивание лирики и партитуры: как слоги ложатся на ноты; есть ли явный механизм (`w:`); что определяет ДЛИТЕЛЬНОСТЬ

### Takeaway

**Явного механизма нет.** В ABC, который потребляет YuE2, нет строк `w:` — выравнивание
полностью неявное, через внимание модели к тексту лирики и к Vocal-линии. Длительность
определяется **этапом семантики**, а не партитурой: модель сэмплирует кадры по 25 Гц до
токена `MUSIC_END` или до лимита; партитура — сильное условие, но не ограничитель.

### Cited Findings

- **[DOC] Формат партитуры — два голоса, ноль лирики.** Полный разбор из SCORE_RECIPES §1:
  ```
  X:1
  T:
  M:4/4                       meter
  L:1/32                      unit length: a bare number after a note counts 32nds
  Q:1/4=120                   tempo
  V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
  V: Ins clef=treble name="Ins Melody" snm="Inst."
  K:Em                        key
  % intro                     section label, one per [Section] tag in the lyrics
  V: Vocal
  z24z4"Em"z4|"Em"z32|"B"z32|"Em"z32|
  V: Ins
  Z|e4B4g4B4f4B4e4B4|^d4B4f4B4e4B4d4B4|e4B4g4B4f4B4e4B4|
  ```
  Правила: «Everything after `K:` is one timeline read top to bottom. A `V: Vocal` body line
  and the `V: Ins` body line under it cover the **same bars**: that pair is one system. Time
  advances system by system.» Такты через `|`; `e4` — нота E на 4 единицы (= восьмая при
  `L:1/32`), `z4` — пауза, `Z` — пауза на целый такт, `Z4` — четыре таких, `e32` — целый такт,
  `-` — лига, `^d` — D#, `=f` — бекар, `_b` — бемоль; `E`, `e`, `e'` — соседние октавы,
  `B,` — октавой ниже `B`. **Аккордовые символы стоят только на Vocal-линии**, включая её паузы.
  Заголовочные поля (`X: T: M: L: Q: V: K:`) начинаются с буквы и двоеточия; строки тела — никогда.
  — [docs/SCORE_RECIPES.md §1](https://github.com/engival/yue2.cpp/blob/HEAD/docs/SCORE_RECIPES.md)
- **[DOC] Никаких `w:` в реальной партитуре.** Полный файл `docs/examples/song.abc` (партитура
  4-минутной песни, как её написала модель) не содержит ни одной строки лирики — только `V: Vocal`
  и `V: Ins` с нотами/паузами/аккордами. Вокальная партия — это чистая последовательность нот:
  `"Em"z4e8B4e4B4e4B4|"B"^d8z24|"Em"z4e8B4e8B4B4-|"B"B4A8z16z4|`
  — [docs/examples/song.abc](https://github.com/engival/yue2.cpp/blob/HEAD/docs/examples/song.abc)
- **[ANECDOTE] Явный запрет на `w:`:** «Don't write `w:` fields or syllable/note alignment into
  the lyrics; the official tooling rejects them.»
  — [comfy.icu node XB_YuE2Lyrics](https://comfy.icu/node/XB_YuE2Lyrics)
- **[DOC] Длительность = бюджет семантических кадров, остановка по end-токену.**
  Лимиты сэмплирования (из `yue2_generation_config.json`, таблица SPEC_AR.md §3):

  | | abc-фаза | semantic-фаза |
  |---|---|---|
  | allowed ids | `< EOD` ∪ {ABC_END} | `[CODEC_OFFSET, CODEC_OFFSET+CODEC_SIZE)` ∪ {MUSIC_END} |
  | end token | ABC_END | MUSIC_END |
  | temperature / top_p / top_k | 0.7 / 0.9 / 30 | 1.0 / 0.95 / 100 |
  | repetition_penalty / penalty_window | 1.005 / 100 | **1.2 / 50** |
  | min_tokens / max_tokens | 32 / 4096 | **200 / 9000** |

  — [SPEC_AR.md §3](https://github.com/engival/yue2.cpp/blob/HEAD/SPEC_AR.md)
- **[DOC] 25 кадров = 1 секунда звука.** «`frame` is the semantic step the entry takes effect at
  — **25 frames = 1 s of** [audio]»; «Frames per bar come from the score's `M:` and `Q:` (25 Hz,
  so 4/4 at `Q:1/4=120` is 50 frames a bar)».
  — [yue2.cpp README](https://github.com/engival/yue2.cpp/blob/HEAD/README.md)
- **[DOC] Бюджет = 25 токенов на секунду запрошенной длительности; остановка по end-токену.**
  «Max Duration sets the maximum length of the generated song in seconds, up to 900»;
  бюджет — «25 semantic tokens per second of requested duration», и «sampling stops as soon as
  the model writes the song's end token», так что песня «can end well before the limit».
  — [ComfyUI YuE2 guide](https://docs.comfy.org/tutorials/audio/yue2/yue2)
- **[DOC] Предупреждения об упёртом бюджете.** «YuE2 semantic reached its token budget before the
  end token» → звук «can stop abruptly», лечится повышением Max Duration. «YuE2 abc reached its
  token budget before the end token» → партитура «is cut short», лечится повышением
  `max_abc_tokens`. Длинный промпт **урезает песню, а не валит прогон**: «A long prompt therefore
  shortens the song instead of failing the run», лог: «YuE2 music budget reduced to … tokens
  (… seconds) to fit the prompt»; если места не осталось — «YuE2 prompt leaves no room for music;
  shorten the style, lyrics, or ABC».
  — [ComfyUI YuE2 guide](https://docs.comfy.org/tutorials/audio/yue2/yue2)
- **[DOC] Партитура несёт тайминг, стиль — голос.** «The score carries the tune, the timing and
  much of the vocal delivery; the style decides the voice and the band. In our tests the
  re-skinned song came out within **0.3 %** of the original's length with the same melody and
  phrasing in another genre, and ~25 % faster (no score phase).» — при **неизменной** лирике.
  — [yue2.cpp README](https://github.com/engival/yue2.cpp/blob/HEAD/README.md)
- **[DOC] Полнометражная песня ≈ 13.8k контекста**, KV-кэш 112 KiB на токен на последовательность
  (28 слоёв × 8 kv-голов × 128 × K+V × 2 B) ≈ 1.5 GiB на слот. Контекст модели — 24576.
  — [yue2.cpp README](https://github.com/engival/yue2.cpp/blob/HEAD/README.md),
  [SPEC_AR.md §1](https://github.com/engival/yue2.cpp/blob/HEAD/SPEC_AR.md)
- **[DOC] В семантической фазе голос выбирает ПАРТИТУРА, а не теги.** «in the semantic phase the
  score decides who sings. A vocal line moved an octave down from one section on brought in a
  male singer at that bar on every seed tried, even with "female vocal" still in the tags — the
  tags then colour the voice the score has already chosen. So a tag change the score contradicts
  (a deep voice over a line written high) is a fight: coin-flip takeovers, wobble, garbled words
  under strong guidance.»
  — [yue2.cpp README](https://github.com/engival/yue2.cpp/blob/HEAD/README.md),
  [SPEC_SECTIONS.md §1](https://github.com/engival/yue2.cpp/blob/HEAD/SPEC_SECTIONS.md)
- **[DOC] Счёт слогов как санити-чек, а не как механизм.** Официальный check «estimates per-line
  syllables (one per CJK character, vowel groups for Latin words)» — «a sanity check, not
  linguistics».
  — [comfy.icu node XB_YuE2Lyrics](https://comfy.icu/node/XB_YuE2Lyrics) **[ANECDOTE]**
- **[DOC] Слоги считаются против НОТ, а не против времени** (практика cover-пайплайна):
  «For Chinese (one character = one syllable), a line with more notes than syllables gets its
  line-end same-pitch pair tied; nothing else is changed. Whisper word times run ~0.4 s early,
  so **notes are counted against syllables**, not decided from timing alone.»
  — [Ornn8/yue2-cover README «What we learned» §3](https://github.com/Ornn8/yue2-cover)

### Inferences

- **[INFER] Выравнивание — loose, «по строкам», с неявным счётом нот.** Нет ни `w:`, ни
  индексов, ни тайм-кодов. Модель видит (а) текст лирики с разбивкой на блоки и строки и
  (б) Vocal-линию партитуры, разделённую паузами на фразы, и сопоставляет **строку лирики
  с фразой нот**. Поэтому практически значимая единица выравнивания — это **строка**, а не слог:
  границы фраз в партитуре (длинные `z24`, `z16`) задают, где модель начинает следующую строку.
- **[INFER] Длительность определяют И партитура, И лирика — но через разные каналы.**
  Партитура задаёт «сколько музыки описано» (такты × кадры-на-такт из `M:`/`Q:`); лирика задаёт
  «сколько текста надо спеть». Жёстких ограничителей нет ни у того, ни у другого: семантическая
  фаза сэмплирует кадры свободно и останавливается, когда модель решит выдать `MUSIC_END`.
  Отсюда длина = решение модели, принятое под давлением обоих условий + лимит бюджета.
- **[INFER] Вокализ (бессмысленные слоги) — нормально поддерживается.** Поскольку в токенизатор
  уходит сырой текст без всякого лингвистического анализа, слоги вроде `la la la` / `na na na` /
  `ooh` / `ah` технически идентичны словам. Риск иной: повторяющийся однотипный текст плохо
  взаимодействует с `repetition_penalty 1.2` / `penalty_window 50` семантической фазы — окно
  в 50 кадров = 2 с, и штраф на повторяющиеся кодек-токены при длинной монотонной вокализе
  будет толкать модель в вариацию/дрейф. Это именно вывод, а не замер.

### Gaps

- Нет ни одного источника, который бы описывал внутренний механизм соотнесения слогов и нот
  (нет публичного разбора attention/токенизации лирики). Арxiv-статья
  «YuE2: Unifying Symbolic and Audio Music Generation at Frontier Quality»
  (arxiv.org/html/2609.33757v1) была возвращена поиском, но не прочитана в рамках этого
  задания — вероятно, самый ценный непрочитанный источник по этому вопросу.
- Нет замеров по вокализу/бессмысленным слогам вообще — ни в yue2.cpp, ни в yue2-cover,
  ни в ComfyUI-документации. Все рекомендации про вокализ — только `[INFER]`.
- Нет документированного числа «слогов на такт» или «нот на строку» как целевого ориентира.

---

## 3. Лирика ДЛИННЕЕ партитуры и КОРОЧЕ: что происходит, как подгонять

### Takeaway

Это **самое документированное место** во всей теме, и оно подтверждает локальное наблюдение
пользователя: при подаче `abc` партитура фиксирует длины фраз, но **не** фиксирует длину песни —
если лирики больше, модель продолжает петь, и партитура прокручивается заново. Рекомендация
источников однозначна: **один блок лирики на одну `% label`-секцию партитуры, по порядку, с
пустыми блоками для инструментальных секций.** «All lyrics in one block drift after the first
section.»

### Cited Findings

- **[DOC] Ключевое правило cover-пайплайна (прямая цитата):**
  «**Lyrics in YuE2's native section blocks.** One `[Verse]` / `[Chorus]` block per `% label`
  section of the score, in order, with empty blocks for instrumental sections.
  **All lyrics in one block drift after the first section.**»
  (Источник добавляет: «Each rule fixed a failure we heard» — то есть это эмпирическое правило
  из отладки реальных каверов, а не теория.)
  — [Ornn8/yue2-cover README «What we learned» §2](https://github.com/Ornn8/yue2-cover)
- **[DOC] Чужие слова на сохранённую партитуру = бормотание.** «Keep the lyrics as they were.
  A kept score fixes the phrase lengths, and other words sung to them come out garbled.
  Section tags may change (§6).»
  — [docs/SCORE_RECIPES.md §2](https://github.com/engival/yue2.cpp/blob/HEAD/docs/SCORE_RECIPES.md)
- **[DOC] Что бывает при грубом рассогласовании нот и слогов (реальный замер).** Whisper потерял
  целый куплет: «one pop song lost a whole verse, so **the model got 84 notes for 29 syllables
  there and stretched and rushed the words**». Лечение в проекте — дособирать пропущенные строки,
  а лучше подавать настоящую лирику файлом.
  — [Ornn8/yue2-cover README «What we learned» §4](https://github.com/Ornn8/yue2-cover)
- **[DOC] Лишние ноты в конце строки → модель перепевает последний слог.** «SheetSage splits a
  held line-final note into two same-pitch attacks and **YuE re-sings the last syllable**.»
  Лечение: связать лигой пару одинаковых по высоте нот в конце строки — «a line with more notes
  than syllables gets its line-end same-pitch pair tied; nothing else is changed».
  — [Ornn8/yue2-cover README «What we learned» §3](https://github.com/Ornn8/yue2-cover)
- **[DOC] Типичный результат при правильной подгонке:** «every line in order and on time; the
  model sometimes adds an echo in a long instrumental outro or ends it early.»
  — [Ornn8/yue2-cover README](https://github.com/Ornn8/yue2-cover)
- **[DOC] Длинный промпт сокращает песню.** «A long prompt therefore shortens the song instead of
  failing the run» (бюджет семантики = окно контекста минус промпт), лог «YuE2 music budget
  reduced to … tokens (… seconds) to fit the prompt».
  — [ComfyUI YuE2 guide](https://docs.comfy.org/tutorials/audio/yue2/yue2)
- **[DOC] Для каверов держите новую лирику близко к оригиналу по фразировке и числу слогов.**
  «Covers work best when the new lyrics stay reasonably close to the original phrasing and
  syllable count»; и отдельно — держать новые строки близкими по длине к оригинальным «for
  better melody matching».
  — [ComfyUI YuE2 guide](https://docs.comfy.org/tutorials/audio/yue2/yue2)
- **[DOC] Для кавера по готовой партитуре — `cot="melody"` и ABC без аккордов.** Карточка модели:
  для каверов мелодийный ABC сохранять «without chord symbols»; `cot="melody"` «does not remove
  chord symbols automatically»; лирику для кавера — «organize them into sections matching the
  recording». Режимы: `full` (мелодия + аккорды, дефолт), `melody` (только мелодия,
  **рекомендуется для каверов**), `off` (без символического плана).
  — [m-a-p/YuE2-3B model card](https://huggingface.co/m-a-p/YuE2-3B)
- **[DOC] SheetSage2 → YuE2 как официальный путь кавера.** «Reference Audio → SheetSage2
  (transcription) → Melody ABC score → YuE2 (generation with new Style and Lyrics)». Передавать
  `result["abc"]` или `cover-score/score.abc` в YuE2 как `abc` с `cot="melody"`. Транскрипция
  «preserve[s] the vocal and instrumental staves»; при `melody_only=True` остаются оба голоса
  (`Vocal` и `Ins`), аккордовые символы убираются. **Строк `w:` SheetSage2 не выдаёт** (карточка
  их не упоминает ни в каком виде).
  — [ComfyUI YuE2 guide](https://docs.comfy.org/tutorials/audio/yue2/yue2),
  [m-a-p/SheetSage2 model card](https://huggingface.co/m-a-p/SheetSage2)
- **[ANECDOTE] Противоречивое сообщение о роли партитуры как ограничителя длины.** Один
  вторичный источник утверждает, что при приложенной ABC «the written measure count strictly
  constrains the total duration, and … lyrics alone otherwise set the length». Это **расходится**
  с наблюдением пользователя (партитура 61 с → рендер 3:24 с ~3 прокрутками) и с механикой
  SPEC_AR (семантическая фаза не привязана к такту). Относиться с осторожностью.
  — выдача веб-поиска по yue2-cover / ComfyUI-обёрткам; первичного подтверждения нет
- **[ANECDOTE] Потолок длительности останавливает пение, а не партитуру;** и есть сообщение о
  прогоне, где «music continued much longer than the entered lyrics suggested», с max-duration
  как вероятной причиной.
  — вторичные ComfyUI-обёртки / обзор (первичного подтверждения нет)

### Inferences

- **[INFER] Механизм наблюдения пользователя (61 с партитура + полная лирика → 3:24, ~3 прокрутки).**
  При `"abc"` партитура подаётся как `abc_ids` в префикс и **на этом её роль кончается**:
  семантическая фаза свободно сэмплирует кадры с `max_tokens 9000` и останавливается только на
  `MUSIC_END`. Партитура ничем не «заканчивается» для семантической фазы — нет токена «конец
  партитуры = конец песни». Если текста лирики заметно больше, чем материала партитуры, модель
  продолжает петь, и единственная гармоническая/мелодическая канва, которую она знает, —
  та же партитура; поэтому она идёт по ней снова. 61 с × 3 ≈ 183 с, плюс интро/аутро ≈ 204 с (3:24) —
  согласуется.
- **[INFER] Почему подрезанная лирика дала 48 с вместо 61 с и лучшее качество.** Модель выдала
  `MUSIC_END`, когда текст закончился, не дойдя до конца партитуры (48 < 61). То есть **лирика
  доминирует над партитурой в вопросе момента остановки**, а партитура доминирует в вопросе
  «что именно поётся прямо сейчас». Качество выросло потому, что исчезла борьба двух условий:
  нет ни растягивания/спешки слов (как в кейсе «84 ноты на 29 слогов»), ни дрейфа после первой
  секции (кейс «all lyrics in one block»).
- **[INFER] Правило подгонки размера.** Считайте **строки лирики против фраз Vocal-линии**,
  а не секунды против секунд:
  1. вытащите метки секций и структуру: `grep -n '^%\|^V: Vocal' score.abc`;
  2. сделайте ровно один `[Tag]`-блок на каждую `% label`, в том же порядке;
  3. для секций, где Vocal-линия — одни паузы (`z`/`Z`), оставьте блок **пустым**
     (как `[Intro]` и `[Interlude]` в официальном `tonight-awake.json`);
  4. внутри блока число строк = число фраз Vocal-линии этой секции (фраза = отрезок нот между
     длинными паузами), число слогов в строке ≈ число нот во фразе;
  5. если лирики всё равно больше, чем партитуры — **режьте лирику**, а не наращивайте партитуру
     (наращивание требует нового прогона планировщика и потеряет уже понравившуюся мелодию).
- **[INFER] Если нужно наоборот удлинить песню под длинную лирику** — удлинять надо **партитуру**:
  склеить её секции (скопировать системы `V: Vocal` + `V: Ins`) так, чтобы меток хватило на все
  блоки лирики, и подать результат как `"abc"`. Прямого документированного рецепта для этого нет,
  но формат это позволяет: «Everything after `K:` is one timeline read top to bottom».

### Gaps

- **Нет ни одного документа или issue, который прямо описывал бы «лирика длиннее партитуры →
  партитура прокручивается N раз».** Расширенный веб-поиск дал явный отрицательный результат:
  «I found no source that addresses this exact case». Наблюдение пользователя — на сегодня,
  похоже, самое конкретное свидетельство по этому поводу; объяснение выше — `[INFER]`.
- Нет количественного правила вида «N слогов на такт» или «не больше X % расхождения».
- Issues в `engival/yue2.cpp` по слову «lyrics» — одна штука и не по теме (баг загрузки GGUF
  на Windows/NVIDIA). Обсуждений HF/Reddit по рассогласованию длины не найдено.

---

## 4. `abc`, `abc_file`, `abc_template`, `abc_template_file`, дырка `%%yue2-gen`: точная семантика

### Takeaway

`abc` = петь ровно эту партитуру (этап партитуры пропускается). `abc_template` = партитура с
дырками `%%yue2-gen`, которые модель заполняет, видя всё, что выше. Дырка обязана быть **строкой
тела с правильным числом тактов** — по умолчанию столько, сколько у ближайшей строки тела выше,
либо явно `%%yue2-gen bars=N`. Взаимоисключимы; `abc_template` требует `cot` `full` или `melody`.

### Cited Findings

- **[DOC] Поля запроса целиком.** «`style` and `lyrics` are required strings; `cot`
  (`off|melody|full`, default `full`), `seed` (integer in `[0, 2**63)`), `id`, `abc`,
  `abc_template` (or `lyrics_file` / `abc_file` / `abc_template_file`, below), `cfg_scale`,
  `negative_style`, `negative_lyrics`, `cfg_score`, `score_tempo`, `guidance`, `sections`,
  `semantic_keep`, `handover` and `base_take` are optional.»
  — [yue2.cpp README §4](https://github.com/engival/yue2.cpp/blob/HEAD/README.md)
- **[DOC] `*_file`-варианты.** «`"lyrics_file"`, `"abc_file"` and `"abc_template_file"` name a
  plain UTF-8 text file to read in place of `"lyrics"`, `"abc"` and `"abc_template"` — no `\n`
  escapes, edit it in any text editor. A relative path resolves **against the request file**
  (in a `--jobs` / `--requests` batch, against the batch file, as `semantic_keep` does); CRLF
  line ends and a UTF-8 BOM are dropped. **Giving both the text and its file is an error.**
  The text is read once, when the request loads: `request.json` and `ar_request.json` in the
  artifacts directory hold the text as read and no file name, so editing or deleting the file
  later never changes what an artifacts directory reproduces.»
  ```json
  { "style": "slow dream pop, reverb guitar, brushed drums, breathy female vocal", "lyrics_file": "my-song.txt", "seed": 1 }
  ```
  — [yue2.cpp README](https://github.com/engival/yue2.cpp/blob/HEAD/README.md)
- **[DOC] `abc` — ре-скин.** «Point a new request's `"abc_file"` at it (or put the text in
  `"abc"`) and the AR skips writing a score and sings the given one (**ignored with `cot: "off"`**)»:
  ```json
  { "style": "orchestral rock, distorted guitars, gravelly male vocal", "lyrics_file": "my-song.txt", "abc_file": "DIR/score.abc" }
  ```
  Также: «`yue2 ar --prefix-only` writes just `prefix.npy` for a request that carries its `"abc"`
  (tokenizer only, no GPU)». И «Nothing after the AR can do this: the NAR follows the semantic
  tokens and ignores both its noise seed and a changed style text, audibly.»
  — [yue2.cpp README](https://github.com/engival/yue2.cpp/blob/HEAD/README.md)
- **[DOC] `%%yue2-gen`: сколько тактов должна покрывать дырка.** «A hole must be written as a
  body line with the right number of bars — **by default the bar count of the nearest body line
  above it, or `%%yue2-gen bars=N`**. A line that comes out wrong is **rolled back and drawn
  again up to four times, then filled with rests (`ZN|`)**.»
  — [yue2.cpp README](https://github.com/engival/yue2.cpp/blob/HEAD/README.md)
- **[DOC] Почему дырки лучше, чем пустая партитура.** «Everything else is fed to it verbatim, so
  a written line is conditioned on every line above it — which is what makes the accompaniment
  answer the vocal it sits under instead of being improvised over bars of rests»:
  ```
  V: Vocal
  "C"c8e8g8e8|"G"d8B8G16|"Am"c8e8a8e8|"G"G32|
  V: Ins
  %%yue2-gen
  ```
  — [yue2.cpp README](https://github.com/engival/yue2.cpp/blob/HEAD/README.md)
- **[DOC] Дырка в Vocal-линии — особый случай счёта тактов.** «Replace each Vocal body line with
  `%%yue2-gen bars=N`, N counted from the line it replaces (**a hole's default count comes from
  the line above it, which for a Vocal hole is the previous system's Ins line, and section tails
  are often shorter**). The model then writes melody and chord symbols over the kept
  accompaniment. **A Vocal hole is written before the Ins line under it is fed**, so the harmony
  it picks is its own.»
  — [docs/SCORE_RECIPES.md §5](https://github.com/engival/yue2.cpp/blob/HEAD/docs/SCORE_RECIPES.md)
- **[DOC] Остальные директивы шаблона.**
  - `%%yue2-primer-begin` … `%%yue2-primer-end`: «fed as context and then dropped from the
    score: the model is causal, so that is how an intro gets to see the verse it introduces.
    In practice it then quotes that verse, and the intro sounds like an interlude; `yue2` warns
    when a template carries a primer.»
  - `%%yue2-continue` последней строкой: «an opening rather than a form: the lines above it are
    fed as the score's beginning and the model writes the rest freely, as it would with no score
    at all. The opening need not be well-formed.»
  - `%%yue2-chords` вместо Vocal-строки тела: «the model is shown the Ins line under it first,
    writes a line of rests carrying chord symbols, and that line is put back above the Ins line,
    as if it had been written in order.» Директива «must sit between a `V:` line and the other
    voice's `V:` line plus body line, one system at a time.»
  — [yue2.cpp README](https://github.com/engival/yue2.cpp/blob/HEAD/README.md),
  [docs/SCORE_RECIPES.md §5](https://github.com/engival/yue2.cpp/blob/HEAD/docs/SCORE_RECIPES.md)
- **[DOC] Артефакты шаблонного прогона.** «`score.abc` and the rest of the artifacts hold the
  finished score with no directives and no primer; `request.json` records the score the holes
  produced as a plain `"abc"`, so the artifacts directory is a request that reproduces the song,
  and the template as given is kept beside it as `template.abc`. `result.json` gains a
  `template` block counting the holes, retries and rest-fills.»
  Валидация шаблонных строк: «holds no note (`A`–`G`, `a`–`g`): rests, bar lines and lengths
  only. Else roll [back]» — то есть строка Vocal-дырки без нот откатывается. Длина такта
  (единицы против `M:`/`L:`) **измеряется и сообщается** как `offlength_bars`, но **не является
  ошибкой**: «is measured over the *written* lines and reported as a count of off-length bars in
  the result JSON, but is not a [failure]».
  — [yue2.cpp README](https://github.com/engival/yue2.cpp/blob/HEAD/README.md),
  [SPEC_TEMPLATE.md §§89,179-201](https://github.com/engival/yue2.cpp/blob/HEAD/SPEC_TEMPLATE.md)
- **[DOC] Как `cot` взаимодействует с поданной партитурой.** `abc` + `cot: "off"` → партитура
  **игнорируется** (в `off` нет abc-фазы вообще: префикс сразу
  `[ABC_START, ABC_END, MUSIC_START]`). `abc_template` «is mutually exclusive with `"abc"` and
  **needs `cot` `full` or `melody`**». Для partition без аккордов — `cot: "melody"`
  (инструкция модели: «Generate a melody-only ABC transcription **without chord symbols**»).
  — [yue2.cpp README](https://github.com/engival/yue2.cpp/blob/HEAD/README.md),
  [SPEC_AR.md §3](https://github.com/engival/yue2.cpp/blob/HEAD/SPEC_AR.md)
- **[DOC] Голоса `V: Vocal` / `V: Ins` — как используются.** Пара «Vocal body line + Ins body
  line под ней» = одна система, они покрывают **одни и те же такты**; время идёт система за
  системой. Аккордовые символы — только на Vocal-линии, включая её паузы, «so a section the
  singer sits out (intro, interlude, outro) still carries the harmony on the Vocal line».
  Тактовые часы движка «follows the voice literally named `Vocal`; a score whose voices are
  named otherwise **counts no bars** (and every entry clamps to frame 1). A score with no `V:`
  line at all counts all its body lines.» Все 278 обследованных партитур названы ровно
  `V: Vocal` и `V: Ins`.
  — [docs/SCORE_RECIPES.md §1](https://github.com/engival/yue2.cpp/blob/HEAD/docs/SCORE_RECIPES.md),
  [src/STATUS_SECTIONS.md S9](https://github.com/engival/yue2.cpp/blob/HEAD/src/STATUS_SECTIONS.md)
- **[DOC] Готовые примеры всех форм** (одна и та же партитура 4-минутной песни), с той же лирикой:

  | файл | поле запроса | как сделан из `song.abc` |
  |---|---|---|
  | `song.abc` | `abc` | оригинал из `--artifacts` |
  | `song_tr+5_vo-1.abc` | `abc` | `lua scripts/abc_transpose.lua song.abc 5 -1` (Em → Am, певец октавой ниже) |
  | `song_melody.abc` | `abc` + `"cot": "melody"` | аккорды убраны: `sed -E '/^[A-Za-z]:/! s/"[^"]*"//g'` |
  | `song_no_ins.abc` | `abc` | каждая Ins-строка заменена на целотактовые паузы той же длины (`Z4\|`) |
  | `song_new_ins.tpl.abc` | `abc_template` | каждая Ins-строка → `%%yue2-gen` |
  | `song_new_vocal.tpl.abc` | `abc_template` | каждая Vocal-строка → `%%yue2-gen bars=N` |
  | `song_rewrite_keep_intro.tpl.abc` | `abc_template` | дырки в обоих голосах, кроме `% intro` |
  | `song_new_ins_primer.tpl.abc` | `abc_template` | то же + первый куплет в primer-блоке (yue2 предупреждает) |
  | `song_continue.tpl.abc` | `abc_template` | заголовок + Ins-строки интро без Vocal + `%%yue2-continue` |
  | `song_intro_chords.tpl.abc` | `abc_template` | те же Ins-строки под `V: Vocal`/`%%yue2-chords`, затем `%%yue2-continue` |

  — [docs/examples/README.md](https://github.com/engival/yue2.cpp/blob/HEAD/docs/examples/README.md)

### Inferences

- **[INFER]** Для кавера с чужой партитурой минимальный и самый предсказуемый путь —
  `abc_file` + `cot: "melody"` + лирика, подогнанная по секциям. `abc_template` нужен только
  тогда, когда вы хотите, чтобы модель дописала аккомпанемент или гармонию.
- **[INFER]** «Сколько тактов должна покрывать дырка» — ровно столько, сколько покрывала
  заменённая строка; надёжнее всегда писать `bars=N` явно (дефолт «от строки выше» ломается
  на хвостах секций, что документация прямо отмечает).

### Gaps

- Нет документированного верхнего предела на число дырок в одном шаблоне (есть только
  «budgets summed are an order of magnitude more than any» written length per hole —
  SPEC_TEMPLATE.md §161, без конкретного числа).

---

## 5. `sections`, `semantic_keep`, `handover`, `base_take`: точные JSON-формы и возможность рендерить песню частями

### Takeaway

Ни один из четырёх механизмов **не является** chunked-рендерингом под VRAM: все они —
про стиль и про переиспользование уже готовых прогонов. Единственный механизм, который
реально «склеивает» части, — `handover`, но он **требует полноценного рендера целой песни
на каждый стиль**, то есть VRAM не экономит. `semantic_keep` экономит только **время**
сэмплирования, не память. Для 8 GB VRAM работающий рычаг — другой: `--parallel 1`
(KV-кэш 112 KiB/токен/последовательность, ~1.5 GiB на слот) и `--core-frames`/`--halo-frames`
на этапе VAE; плюс рендер по частям вручную через короткие песни.

### Cited Findings

- **[DOC] `sections` — стиль на секцию. Точная форма:**
  ```json
  "abc": "X:1\nM:3/4\n…the score…",
  "sections": [
    { "section": "verse", "nth": 2,
      "style": "uptempo ska, offbeat guitar, horn section, bright tenor vocal" },
    { "section": "chorus", "nth": 2, "style": "marching band, snare, brass",
      "lead_frames": 35,
      "against": { "previous": [[0, 5]], "blank": [[0, 2]] } }
  ]
  ```
  - `section` — метка как её пишет партитура после `% `. Закрытый словарь планировщика:
    «`intro`, `verse`, `chorus`, `interlude`, `bridge`, `outro`»; `nth` (1-based, default 1)
    выбирает вхождение, считая по меткам этого имени.
  - `style` — обязателен, **заменяет** (не дополняет) `style` запроса с этой метки и далее;
    собственный `style` запроса покрывает всё до первой записи.
  - `lead_frames` (default 35, `0..250`) — сдвиг семантической смены на столько кадров
    **раньше** тактовой черты секции: «the render runs ahead of the score clock by about a
    second, and the swap wants to land in the breath before the phrase».
  - `against` — в точности как у `guidance`. Без него — plain swap: «the new prefix is
    prefilled, the old sequence is dropped, and the song still owns one KV stream — so a
    plain-swap request decodes beside others at `--parallel > 1`, where `guidance` and an
    `against` do not».
  - «a label the score never writes is **reported, not an error**»: `sections.json` пишет для
    каждой записи `reached`, номер строки в `score.abc`, такт, начало такта в секундах и кадр.
  - Несовместимо с: `abc_template`, `cot: "off"`, `guidance`, `cfg_scale != 1`. Совместимо с
    `semantic_keep` (но запись внутрь сохранённых кадров — ошибка запроса).
  - Кадров на такт — из `M:` и `Q:` (25 Гц; 4/4 при `Q:1/4=120` → 50 кадров на такт);
    inline `[M:…]` учитывается; тактовые часы идут по голосу `V: Vocal`.
  — [yue2.cpp README](https://github.com/engival/yue2.cpp/blob/HEAD/README.md),
  [SPEC_SECTIONS.md §2](https://github.com/engival/yue2.cpp/blob/HEAD/SPEC_SECTIONS.md)
- **[DOC] `semantic_keep` — зафиксировать начало прежнего прогона. Точная форма:**
  ```json
  "abc": "X:1\nM:3/4\n…the score that render sang…",
  "semantic_keep": { "file": "earlier/semantic.npy", "frames": 3400 },
  "guidance": [
    { "frame": 3400,
      "style": "uptempo ska, offbeat guitar, horn section, bright tenor vocal",
      "against": { "previous": [[0, 11], [60, 11], [85, 3]], "blank": [[0, 2]] } }
  ]
  ```
  - `file` — `semantic.npy`, как его пишет `yue2 ar|song --artifacts`; относительный путь
    разрешается **относительно файла запроса** (для `--requests`/`--jobs` — относительно
    batch-файла).
  - `frames` — сколько ведущих кодов сохранить, **обязателен**: «there is no implicit
    "all of it"».
  - **Требует партитуру, под которую эти коды пелись, в `"abc"`**: «a freshly written score
    would not match them. `"abc_template"` is out for the same reason.»
  - Экономия — **времени, не памяти**: «Frames `0 .. N-1` are not sampled and cost one prefill
    instead (**1000 frames in 0.4 s on the Arc, against 7.3 s to sample them**). Everything
    else counts them as steps: the repetition window, the frame cap, the end token.»
  - «The run's `semantic.npy` is the kept codes followed by the sampled ones, so the NAR and
    VAE need nothing new, and `plan.json` records `frames` and a SHA-256 of what was kept
    (not the path — artifacts stay relocatable).»
  - `guidance`-запись **ниже** `N` — ошибка запроса.
  - Предупреждение: «It is not automatically the better way to restyle a render you like…
    A fresh guided take, whose own band suits both halves, often cuts cleaner.»
  — [yue2.cpp README](https://github.com/engival/yue2.cpp/blob/HEAD/README.md)
- **[DOC] `handover` + `base_take` — склейка полноценных прогонов. Точная форма:**
  ```json
  "base_take": "out/base",
  "handover": [
    { "section": "chorus", "nth": 1, "style": "…tags…" },
    { "section": "verse",  "nth": 3, "take": "takes/reggae", "seconds": 1 },
    { "section": "verse",  "nth": 4 }
  ]
  ```
  - Механика: «At each cut the incoming style's renderer is run over a forced history — its own
    take up to a few seconds before the cut, then the last few seconds of the song so far — and
    samples on from there… it recovers into its own style within a bar or two. Chains work
    (A→B→C→D→A).»
  - `"seconds"` (default 5, диапазон 0.2–30): «**5 s is a gradual blend** — the band changes
    first, the singer at the next natural entry. **1 s on a section boundary is a hard cut.**»
  - Где резать: `section` + `nth` (как в `sections`, те же метки, тот же `lead_frames`), либо
    `"frame": N` в таймлайне базового прогона, либо `"at"` — время в **аудио** базового прогона:
    `78.6`, `"78.6"`, `"1:18.6"` или `"1:18"` (25 кадров = 1 с, lead не вычитается). Ровно одно
    из трёх на запись; разрезы строго возрастающие.
  - Кто перехватывает: `style` (движок сам рендерит такой прогон, один раз на каждый
    различный стиль), `take` (каталог артефактов прежнего рендера — «its `score.abc` must be
    **byte-identical to the base score**, and its tags are read from its `request.json`»),
    либо ничего — возврат к собственному стилю запроса и базовому прогону.
  - `"base_take": "dir"` — «uses an earlier render as the base instead of rendering it, and
    **supplies the score when the request has no `"abc"`**. Without it the engine renders the
    base take first, as `take_0`.»
  - Рассинхрон прогонов: «**Two takes of one score do not run at the same pace** — one leads the
    other by up to a couple of seconds, and the lead drifts over the song». `"offset"` — на
    сколько кадров входящий прогон опережает на разрезе; default `"auto"` измеряет по токенам
    («at the right lag two takes of one score share 2–3 % *identical* tokens over a 30 s window
    and next to none at every other lag»). Если лага не видно — offset 0 с предупреждением,
    `handover.json` пишет `confident: false` и `measured`.
  - Несовместимо с: `guidance`, `sections`, `semantic_keep`, `abc_template`, `cot: "off"`,
    `cfg_scale != 1`, и с батчем больше одной песни.
  - **Стоимость:** «Expect a take to cost a full song's sampling time and a leg rather less
    (it starts from a forced history and stops after the next cut).» Модель загружается один
    раз, каждый прогон и каждая нога декодируются через неё.
  - «`--artifacts DIR` saves every take the engine renders as an ordinary artifacts directory
    `DIR/take_<k>/`, so it can be auditioned with `yue2 nar` + `yue2 vae` and reused later
    through `take`.»
  — [yue2.cpp README](https://github.com/engival/yue2.cpp/blob/HEAD/README.md),
  [SPEC_HANDOVER.md](https://github.com/engival/yue2.cpp/blob/HEAD/SPEC_HANDOVER.md)
- **[DOC] Рабочий пример `handover.json` и его правило разрешения путей.** «`base_take` and
  `take` are artifacts directories of earlier renders of **one** score, and — like a
  `semantic_keep` file — they resolve **against the request file**, not the working directory.
  So the request has to sit where those directories are»:
  ```bash
  cp docs/examples/handover.json .        # beside out/base and out/reggae
  build/yue2 song --request handover.json --out song.flac \
      --artifacts out/handover --gpu 0
  ```
  «every take's `score.abc` has to match the base's **to the byte**».
  — [docs/examples/README.md](https://github.com/engival/yue2.cpp/blob/HEAD/docs/examples/README.md)
- **[DOC] VRAM: где он на самом деле тратится.** «`--parallel` costs KV cache: **112 KiB per
  token per sequence** (28 layers × 8 kv heads × 128 × K+V × 2 B), **about 1.5 GiB per slot at a
  full-length song's ~13.8k context**, printed before anything is allocated. 4 is the default
  because that is roughly where the AR batch stops being cheaper than the NAR peak.»
  И: «The NAR and the VAE are already compute-bound, so they run per song, in file order, after
  the whole AR is done and its context is freed — **peak VRAM is `max(AR batch, one NAR)`, not
  the sum**.»
  — [yue2.cpp README](https://github.com/engival/yue2.cpp/blob/HEAD/README.md)
- **[DOC] VAE декодирует тайлами, размер тайла настраивается.** `--core-frames 256
  --halo-frames 16` по умолчанию; «smaller core than torch's 1024 keeps im2col buffers sane»;
  «output must be independent of `core`: bit-identical on the CPU backend»; «halo must be ≥ 16;
  reject smaller». Отдельно `yue2 vae -m yue2-vae-f32.gguf -i DIR/latent.npy -o X.flac`
  декодирует из сохранённого латента когда угодно.
  — [SPEC.md §3-4](https://github.com/engival/yue2.cpp/blob/HEAD/SPEC.md),
  [yue2.cpp README](https://github.com/engival/yue2.cpp/blob/HEAD/README.md)
- **[DOC] Предпросмотр партитуры без полного рендера** (экономит и время, и память):
  ```bash
  build/yue2 ar -m yue2-ar-q8_0.gguf --request plan.json --artifacts plan/s3 --max-semantic 32 --gpu 0
  ```
  «Writing the score is the AR's first phase and takes a few seconds; the semantic phase is the
  long one… `plan/s3/score.abc` is the finished score.»
  — [docs/SCORE_RECIPES.md §7](https://github.com/engival/yue2.cpp/blob/HEAD/docs/SCORE_RECIPES.md)

### Inferences

- **[INFER] Ни один из четырёх механизмов не решает задачу «3-минутная песня не влезает в 8 GB».**
  - `semantic_keep` экономит время сэмплирования, но «Everything else counts them as steps»,
    то есть контекст (и KV-кэш) остаётся тем же; плюс prefill 3400 кадров сам требует памяти.
  - `handover` **увеличивает** суммарную работу: по полному прогону на каждый стиль.
  - `sections` — одна последовательность (при plain swap), памяти не экономит.
  - `base_take` только позволяет не рендерить базу заново.
- **[INFER] Что реально помогает на 8 GB** (собрано из документированных фактов, не из
  рекомендации источника):
  1. `--parallel 1` — один KV-слот вместо 4 (≈1.5 GiB вместо ≈6 GiB на полной длине);
  2. `--max-semantic N` — жёсткий потолок кадров (N кадров = N/25 с), прямо ограничивает
     контекст AR;
  3. меньший `--core-frames` на VAE (вывод бит-идентичен на CPU, ≥60 дБ на Vulkan);
  4. разделить песню на несколько **коротких запросов** (по 1–1.5 мин каждый, своя партитура
     и свой кусок лирики), отрендерить по отдельности и склеить в редакторе. Это **не**
     поддерживаемый движком сценарий: документированной «бесшовной» склейки аудио нет,
     `handover` требует одной и той же партитуры во всех прогонах.
- **[INFER] Ближайшее к «чанкованию», что есть в движке**, — `semantic_keep` + `guidance`
  как способ *не пересэмплировать* уже готовое начало. Но поскольку он требует одной партитуры
  и сохраняет полный контекст, это инструмент итерации, а не экономии VRAM.

### Gaps

- В README/SPEC нет ни слова про «рендер по частям» или «stitching» как про поддерживаемый
  сценарий — поиск по `in parts`/`stitch` в README дал ноль совпадений. Явно отсутствующая
  функциональность, а не недокументированная.
- Нет документированной таблицы «VRAM vs длина песни» (есть только 112 KiB/токен и ~1.5 GiB
  на слот при 13.8k). Пик NAR в гигабайтах не назван; для сравнения, cover-пайплайн сообщает
  «a 228 s song took 230 s on an RTX 3090 with an **8.5 GB peak**» — на торч-реализации
  ([Ornn8/yue2-cover](https://github.com/Ornn8/yue2-cover)), что как раз и означает, что
  3 минуты в 8 GB не укладываются.

---

## 6. Практические рецепты: правка score.abc, транспозиция (`scripts/abc_transpose.lua`), темп через `score_tempo`

### Takeaway

Все правки партитуры документированы и композируются в фиксированном порядке:
транспозиция → снятие аккордов → паузы/дырки в Ins → выбор `abc` vs `abc_template` + `cot`.
Транспонирует Lua-скрипт без зависимостей; темп задаётся полем `score_tempo` (только когда
движок сам пишет заголовок).

### Cited Findings

- **[DOC] Транспозиция.** «`scripts/abc_transpose.lua` moves every note of both voices, the
  chord symbols and the `K:` field, respelling in the new key, and re-reads the result to check
  each pitch before printing it. A second number moves the **Vocal line a further number of
  octaves** on top, the Ins line staying where it is. Plain Lua 5.3+.»
  ```bash
  lua scripts/abc_transpose.lua DIR/score.abc  5     > up5.abc      # Em -> Am
  lua scripts/abc_transpose.lua DIR/score.abc  5 -1  > up5_low.abc  # Am, singer an octave down
  lua scripts/abc_transpose.lua DIR/score.abc -2     > down2.abc    # Em -> Dm
  ```
  Критично для выбора певца: «**Vocals sound an octave below the written pitch.** The written
  register of the Vocal line is part of what picks the singer, so a register move and a vocal
  tag in the style text work together.»
  Из Lua: `dofile("scripts/abc_transpose.lua")` → «returns `transpose(abc, semitones,
  vocal_octaves) -> abc, "Em -> Am"`».
  — [docs/SCORE_RECIPES.md §3](https://github.com/engival/yue2.cpp/blob/HEAD/docs/SCORE_RECIPES.md)
- **[DOC] Снять аккорды (только мелодия).** «Remove every chord symbol from the body lines and
  ask with `"cot": "melody"`»:
  ```bash
  sed -E '/^[A-Za-z]:/! s/"[^"]*"//g' DIR/score.abc > melody.abc
  ```
  «The `V:` header lines carry quoted names and must keep them; the `/^[A-Za-z]:/!` guard skips
  them.»
  — [docs/SCORE_RECIPES.md §4](https://github.com/engival/yue2.cpp/blob/HEAD/docs/SCORE_RECIPES.md)
- **[DOC] Другой аккомпанемент, два способа.**
  - *Unwritten:* «Replace each Ins body line with a whole-bar rest per bar it held (a four-bar
    line becomes `Z4|`). The score still goes as `"abc"`; the accompaniment is then whatever the
    semantic stage improvises under the kept vocal, differently per seed.»
  - *Rewritten:* «Replace each Ins body line with the directive `%%yue2-gen` and send the text as
    `"abc_template"` instead of `"abc"` (needs `cot` `full` or `melody`).» Скрипт на всю партитуру:
    ```bash
    awk '/^<путь> { voice = $2 }
         /^[A-Za-z]:/ || /^%/ || NF == 0 || voice != "Ins" { print; next }
         { print "%%yue2-gen" }' DIR/score.abc > template.abc
    ```
  — [docs/SCORE_RECIPES.md §5](https://github.com/engival/yue2.cpp/blob/HEAD/docs/SCORE_RECIPES.md)
- **[DOC] awk для подсчёта тактов в строке** (нужен для `bars=N` и для `ZN|`):
  ```awk
  function bars(line,  n, i, m, seg) {
  	n = 0; m = split(line, seg, "|")
  	for (i = 1; i <= m; i++) if (seg[i] != "")
  		n += (match(seg[i], /^Z[0-9]*$/) ? (length(seg[i]) > 1 ? substr(seg[i], 2) + 0 : 1) : 1)
  	return n
  }
  /^<путь> { voice = $2 }
  /^[A-Za-z]:/ || /^%/ || NF == 0 || voice != "Vocal" { print; next }
  { print "%%yue2-gen bars=" bars($0) }          # new_vocal; no_ins prints "Z" bars($0) "|" for voice == "Ins"
  ```
  — [docs/examples/README.md](https://github.com/engival/yue2.cpp/blob/HEAD/docs/examples/README.md)
- **[DOC] `score_tempo` — точная семантика.** «`"score_tempo": t` forces the score's tempo line to
  `Q:1/4=t` (quarter notes per minute, **`20 ≤ t ≤ 300`**): sampling stops at the header's `Q:`,
  and the rest of that line is fed as given text, the way a template line is — or a whole `Q:`
  line goes in ahead of `K:` if the model skips it. It works with or without guidance; **a request
  with no header to write (`abc`, `abc_template`, `semantic_keep`, `cot: "off"`) is an error**.»
  ```json
  { "style": "…", "lyrics": "…", "score_tempo": 90 }
  ```
  «`plan.json` records `score_tempo` and what the model had begun to write
  (`score_tempo_sampled`), and — for every job — `"score_header_ok": false` with a warning when a
  score, written or given, lacks a well-formed `M:`, `L:` or `K:`.»
  — [yue2.cpp README](https://github.com/engival/yue2.cpp/blob/HEAD/README.md)
- **[DOC] Порядок композиции правок.** «The edits compose, in this order: transpose (§3), strip
  chords (§4), rest out or hole the Ins line (§5), then decide `"abc"` versus `"abc_template"` and
  `cot`. Name the output after the edits (`song__style_tr+5_vo-1_newins_s3`) so an artifacts
  directory says how it was made; its `request.json` records the score it sang either way.»
  — [docs/SCORE_RECIPES.md §8](https://github.com/engival/yue2.cpp/blob/HEAD/docs/SCORE_RECIPES.md)
- **[DOC] Другие теги секций на те же слова.** «Lyrics tags may carry a qualifier after a colon,
  `[Verse: uneasy]`, and the qualifier can differ from the original render's. Keep the standard
  word first, and keep every non-tag line identical to the original (§2).»
  — [docs/SCORE_RECIPES.md §6](https://github.com/engival/yue2.cpp/blob/HEAD/docs/SCORE_RECIPES.md)

### Inferences

- **[INFER] Чтобы изменить темп у ГОТОВОЙ партитуры**, `score_tempo` не годится (ошибка запроса
  при наличии `abc`) — надо просто отредактировать строку `Q:1/4=N` в самом файле `.abc`.
  Это следует из того, что `score_tempo` описан как вмешательство в **написание** заголовка,
  а партитура подаётся дословно. Побочный эффект: изменение `Q:` меняет «кадров на такт»
  (25 Гц × 60/Q × доли в такте), а значит и все расчёты `sections`/`handover` по меткам.
- **[INFER] Транспозиция — главный рычаг смены певца.** Из двух документированных фактов
  («вокал звучит октавой ниже написанного» + «в семантической фазе певца выбирает партитура»)
  следует рабочая процедура: сначала `abc_transpose.lua score.abc 0 -1` (или `+1`), затем
  подогнать вокальный тег стиля под получившийся регистр — иначе «a tag change the score
  contradicts … is a fight».

### Gaps

- Содержимое `scripts/abc_transpose.lua` (8.8 KB) скачано, но не разобрано построчно; точного
  поведения на краевых случаях (двойные знаки альтерации, inline `[K:…]`) в документации нет.
- Нет документированного способа изменить размер (`M:`) или число тактов у готовой партитуры —
  только ручная правка текста.

---

## 7. Вокализ / бессмысленные слоги

### Takeaway

Прямых данных нет. Технически ничто не мешает (лирика — сырой текст), официальный пример
содержит одиночные слова-восклицания в `[Outro]` (`摇摆` / `闪耀` / `Yeah`), но ни одного
замера или предупреждения по вокализу в источниках не найдено.

### Cited Findings

- **[DOC] Короткие односложные строки в аутро работают** — официальный пример заканчивается
  блоком `[Outro]` из строк `霓虹色的风 吹向那梦` / `摇摆` / `闪耀` / `Yeah`, то есть
  одно-двухсловные выкрики как отдельные строки — нормальная практика авторов модели.
  — [m-a-p/YuE2-3B examples/tonight-awake.json](https://huggingface.co/m-a-p/YuE2-3B/raw/main/examples/tonight-awake.json)
- **[DOC] Лирика не парсится** (см. §1): в токенизатор уходит `tokenize(NFC(text))` с
  `add_special=false, parse_special=false` — никакой лингвистики, никакого словаря.
  — [SPEC_AR.md §3](https://github.com/engival/yue2.cpp/blob/HEAD/SPEC_AR.md)
- **[DOC] Повторы в семантической фазе штрафуются.** `repetition_penalty 1.2`,
  `penalty_window 50` (= 2 с при 25 Гц), применяется «window penalty over the last
  `penalty_window` **generated** ids: `freq[id]` = count in window, `alpha = penalty^freq`,
  `logit<0 ? logit*alpha : logit/alpha`».
  — [SPEC_AR.md §3](https://github.com/engival/yue2.cpp/blob/HEAD/SPEC_AR.md)
- **[DOC] Инструментальная секция делается пустым блоком, а не слогами** — `[Intro]` и
  `[Interlude]` в официальном примере пусты; в партитуре таким секциям соответствует Vocal-линия
  из одних пауз с аккордовыми символами.
  — [m-a-p/YuE2-3B examples/tonight-awake.json](https://huggingface.co/m-a-p/YuE2-3B/raw/main/examples/tonight-awake.json),
  [docs/examples/song.abc](https://github.com/engival/yue2.cpp/blob/HEAD/docs/examples/song.abc)
- **[DOC] Счёт слогов официального чека работает и для латиницы** («vowel groups for Latin
  words»), то есть `la`, `ooh`, `na` для него — обычные односложные слова. **[ANECDOTE]**
  — [comfy.icu node XB_YuE2Lyrics](https://comfy.icu/node/XB_YuE2Lyrics)

### Inferences

- **[INFER] Вокализ должен работать**, и правила выравнивания к нему применяются те же:
  одна строка слогов на одну фразу Vocal-линии, число слогов ≈ число нот. Преимущество вокализа
  как раз в том, что число слогов подогнать легко — можно буквально выписать `la` столько раз,
  сколько нот во фразе.
- **[INFER] Ожидаемый режим отказа №1 — дрейф от штрафа на повтор.** Монотонная вокализа даёт
  монотонные кодек-токены, попадающие в окно штрафа 50 кадров при penalty 1.2; модель будет
  вынуждена уходить в вариацию. Практический обход — чередовать слоги (`la / na / da / ooh`)
  вместо одного повторяющегося.
- **[INFER] Ожидаемый режим отказа №2 — проглатывание.** Поскольку модель обучена на словах,
  бессмысленные слоги могут быть реализованы как невнятный «вокальный шум» (это, собственно,
  ровно то, что документировано для рассогласованных слов: «other words sung to them come out
  garbled»). Замеров нет.

### Gaps

- **Ни одного источника про вокализ, скэт, «ad-lib» или бессмысленные слоги не найдено** ни в
  yue2.cpp, ни в карточке модели, ни в ComfyUI-документации, ни в yue2-cover, ни в issues.
  Всё в этом разделе, кроме цитат, — вывод из общих механик. Это самый слабо подкреплённый
  раздел заметок.
- Неизвестно, как модель обрабатывает латиницу в китайских весах и наоборот (примеры —
  китайские и английские, смешанных нет).

---

## 8. Сводная практическая процедура (синтез, `[INFER]` поверх `[DOC]`)

1. **Получите партитуру.** Либо `--artifacts DIR` от прежнего рендера (`DIR/score.abc`), либо
   SheetSage2 от референсного аудио (`cover-score/score.abc`, `melody_only=True`).
2. **Прочитайте структуру:** `grep -n '^%' score.abc` — список меток; `grep -c '^V: Vocal'` —
   число систем. Фразы — отрезки нот Vocal-линии между долгими паузами (`z16`, `z24`, `Z`).
3. **Посчитайте бюджет:** кадров на такт = 25 × 60/Q × доли в такте; длина партитуры в секундах
   = такты × доли × 60/Q. Это **ориентир**, не предел.
4. **Напишите лирику под эту структуру:** один `[Tag]`-блок на одну `% label`, в том же порядке,
   пустой блок там, где Vocal-линия — одни паузы. Внутри блока строк столько, сколько фраз;
   слогов в строке ≈ нот во фразе.
5. **Запрос:**
   ```json
   { "style": "…", "lyrics_file": "lyrics.txt", "abc_file": "score.abc", "cot": "melody", "seed": 1 }
   ```
   (`cot: "melody"` для партитуры без аккордов; `cot: "full"` — если аккордовые символы в партитуре
   остались; `cot: "off"` **игнорирует** партитуру.)
6. **Проверьте семплы дешёво:** `yue2 ar --max-semantic 32` даёт партитуру за секунды; при
   поданной `abc` — `yue2 ar --prefix-only` вообще без GPU.
7. **Если вышло длиннее партитуры с прокруткой** — режьте лирику, пока число блоков и строк
   не сойдётся со структурой партитуры. Если нужно наоборот длиннее — наращивайте **партитуру**
   (копируйте системы), а не лирику.
8. **Если певец не тот** — транспонируйте Vocal-линию
   (`lua scripts/abc_transpose.lua score.abc 0 -1`) и подгоните вокальный тег под новый регистр;
   тег против партитуры не выигрывает.
9. **8 GB VRAM:** `--parallel 1`, `--max-semantic` под нужную длину, при необходимости меньший
   `--core-frames` на VAE; латент сохраняйте (`--artifacts`) и декодируйте `yue2 vae` отдельно.
   Chunked-рендеринга в движке нет.
