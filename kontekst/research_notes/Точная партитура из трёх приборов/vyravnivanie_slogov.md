# Выравнивание размеченных по времени слогов → ноты, фразы, лирический блок

> Дата исследования: 2026-11-01. Задача: как рукописная таблица «mm:ss + слоги через дефис»
> (49 фраз, 180 с, a-cappella Swingle Singers, бессловесный скэт на Largo BWV 1056)
> может управлять сегментацией нот, границами фраз и привязкой лирики к нотам.
>
> Пометки надёжности: **[DOC]** — прямо в первичном источнике; **[INFER]** — вывод;
> **[GAP]** — не нашлось надёжного источника.
>
> **Главный вывод для автора отчёта, вперёд всего остального:** в литературе
> поток «слоги → ноты» почти не встречается; практически вся работа идёт в обратную
> сторону — «партитура (ноты) → границы слогов». Это не препятствие, а подарок:
> *ровно тот же* score-informed Viterbi из Pons/Gong/Serra 2017 и VTHMM из
> Dzhambazov 2016 работают симметрично, если поменять, что считать «известным».
> Наши 49 временных метк — это не вход для форсированного выравнивания,
> а **якоря-ограничения** для уже имеющегося F0-трека. Форсированный
> фонетический алайнер (MFA/SOFA/torchaudio) здесь нужен лишь как *опциональный
> уточнитель внутри фразы*, и именно он — самое хрупкое звено, потому что скэт
> нелексичен.

---

## КВ1. Форсированное выравнивание лирики к пению: что работает в 2026, и кто переваривает нелексические слоги

### Takeaway

Для пения существует отдельный класс инструментов — **SOFA** (Singing-Oriented Forced
Aligner, MIT, явно позиционируется как «проще в установке, точнее и быстрее MFA на
вокале») и более новый **SingAlign** (HuBERT-based, Mandarin + English, вес CC-BY-NC-SA).
Оба принимают *словарь* «слово → последовательность фонем», то есть пригодны для
искусственного лексикона скэт-слогов без переобучения. MFA пригоден, но публичной
предобученной «певческой» акустической модели для него я не нашёл. WhisperX /
whisper-timestamped для нашей задачи почти бесполезны: они зависят от ASR-гипотезы, а
бессловесный скэт лексической гипотезы не имеет. torchaudio `forced_align` остаётся
самым лёгким локальным CTC-бэкендом, но его API объявлен deprecated с 2.8 и удаляется
в 2.9.

### Cited Findings

- **[DOC] SOFA — форсированный алайнер именно для пения.** Страница проекта заявляет, что
  он «easier to install, performs better, and infers faster than MFA (Montreal Forced
  Aligner) on singing data». Вход: `.wav` + одноимённый файл транскрипции (по умолчанию
  `.lab`, меняется `--in_format`) в папке `segments`. Выход: TextGrid / htk / trans
  (`--out_formats`), плюс `--save_confidence` для покадровой уверенности. Лицензия **MIT**.
  Требования: Python 3.8, PyTorch, опционально torchaudio; есть ONNX-инференс
  (`onnx_infer.py`) с детектором тишины `--ap_detector`. Прямого требования GPU на
  странице нет. — [SOFA (qiuqiao/SOFA)](https://github.com/qiuqiao/SOFA)
- **[DOC] SOFA: словарь задаётся файлом и подменяется целиком.** По умолчанию g2p-модуль —
  `DictionaryG2P` со словарём `opencpop-extension`; файлы словарей лежат в папке
  `/dictionary` и выбираются флагом `--dictionary`. Можно подменить сам g2p-модуль
  (документация в `modules/g2p/readme_g2p.md`). — [SOFA](https://github.com/qiuqiao/SOFA)
- **[DOC] SOFA: режим `-m` (matching mode)** «finds the most probable contiguous segment
  within the given phoneme sequence» — то есть не все переданные фонемы обязаны быть
  использованы. — [SOFA](https://github.com/qiuqiao/SOFA)
- **[ANECDOTE/риск] Жалоба на SOFA в его же обсуждениях:** пользователь, заменивший MFA на
  SOFA, получил «duration only» результаты, причём слова попали преимущественно в тишину
  перед вокалом; ответа в найденных результатах нет. — [SOFA discussion #50](https://github.com/qiuqiao/SOFA/discussions/50)
- **[DOC] SingAlign** — «unified forced-alignment toolkit for singing voice». Чекпойнты
  отдельные на язык (Mandarin и English, мультиязычного нет), ~54 МБ каждый + отдельная
  «breath head» ~9.9 МБ; для Mandarin нужен энкодер `chinese-hubert-base` ~380 МБ.
  **Английский фонемный инвентарь — 39 фонем ARPAbet + `SP`.** Запуск: `uv sync`,
  `scripts/download_assets.py`, затем `infer_one.py <audio> <lyrics> --out_formats
  textgrid,json`; есть Python-API `HubertFATorchAligner` (список словарей id/audio/text).
  Бенчмарк (8 песен, 90 клипов, **подаётся gold-последовательность фонем**): Mandarin
  VER50 0.0571 / mIoU 0.8030 / CBER 0.1737 против SOFA `pretrained_mandarin_singing`
  0.0946 / 0.7501 / 0.2901. Вес — CC-BY-NC-SA-4.0 (только некоммерческое исследование),
  код — MIT. «Breath head» — бинарный детектор кадров дыхания (`AP`), без класса
  хвостового дыхания. — [SingAlign (HF, pymaster/SingAlign)](https://huggingface.co/pymaster/SingAlign)
  - ⚠️ Бенчмарк self-reported, точечные оценки без доверительных интервалов, сравнения с
    MFA на странице нет.
- **[DOC] MFA v3: словарь обязателен и отвязан от акустической модели.** «In v3, acoustic
  models no longer contain the dictionary they were trained with. You must specify a
  dictionary when aligning using pretrained models.» — [MFA docs / tutorial](https://chenzixu.rbind.io/resources/1forcedalignment/fa4/)
- **[DOC] MFA поддерживает только GMM-HMM акустические модели**, обучение с нуля — `mfa train`;
  оригинальная статья: выравнивание «can be significantly better when using acoustic models
  trained from scratch — especially when the dataset to be aligned is sufficiently large and
  varied». — [MFA acoustic modeling](https://montreal-forced-aligner.readthedocs.io/en/latest/reference/acoustic_modeling/index.html),
  [McAuliffe et al., Interspeech 2017](https://www.isca-archive.org/interspeech_2017/mcauliffe17_interspeech.pdf)
- **[DOC] torchaudio: ядро — `torchaudio.functional.forced_align`**; для корпусной работы
  рекомендуется `torchaudio.pipelines.Wav2Vec2FABundle` (объединяет `forced_align` с
  предобученной моделью). Пайплайн из трёх шагов: покадровые вероятности метк → решётка
  (trellis) → наиболее вероятный путь. Туториал использует
  `torchaudio.pipelines.WAV2VEC2_ASR_BASE_960H()`. — [torchaudio forced alignment tutorial](https://docs.pytorch.org/audio/stable/tutorials/forced_alignment_tutorial.html)
- **[DOC] Предупреждение о сроке жизни torchaudio:** «starting with version 2.8, TorchAudio
  is moving into a maintenance phase, and the APIs described in this tutorial are deprecated
  in 2.8 and will be removed in 2.9.» — [torchaudio master docs](https://docs.pytorch.org/audio/master/tutorials/forced_alignment_tutorial.html)
- **[DOC] WhisperX принципиально обходит собственные таймстемпы Whisper:** VAD + отдельная
  фонемная модель для форсированного выравнивания по словам; VAD-границы ограничивают
  выравнивание локальными сегментами. Заявленные SOTA-результаты — на **речевых**
  бенчмарках long-form. Известное ограничение: «words with non-alphanumeric characters may
  not receive timestamps due to alignment model limitations». —
  [WhisperX, Interspeech 2023 / arXiv 2303.00747](https://arxiv.org/html/2303.00747v2),
  [сводка проекта](https://www.sourcepulse.org/projects/1473319)
- **[DOC] Открытый нейронный алайнер лирики (не MFA):** `schufo/lyrics-aligner` —
  «can be used to align lyrics transcripts with the corresponding audio signals and the
  audio signals may contain solo singing or singing voice mixed with other instruments»;
  статья «Phoneme Level Lyrics Alignment and Text-Informed Singing Voice Separation». —
  [schufo/lyrics-aligner](https://github.com/schufo/lyrics-aligner)
- **[DOC] Классика области (для контекста отчёта).** HMM-форсированное выравнивание —
  доминирующий подход; Interspeech 2019 (Ayllón et al.) — «complete pipeline for automatic
  phone-level lyrics-to-audio alignment based on an HMM-based forced-aligner and singing
  acoustics normalization»; ICASSP 2019 (Gupta et al., NUS) — певчески-адаптированные
  акустические модели после разделения вокала; DAFx 2025 (Cheng et al.) — покадровые
  фонемные метки с masked cross-entropy loss, плюс кросс-модальные эмбеддинги аудио/текста
  с контрастивным обучением. —
  [Interspeech 2019](https://www.isca-archive.org/interspeech_2019/ayllon19b_interspeech.html),
  [ICASSP 2019 (NUS)](https://smcnus.comp.nus.edu.sg/archive/pdf/2019-2021/2019_ChitraICASSP.pdf),
  [DAFx 2025](https://staff.aist.go.jp/m.goto/PAPER/DAFX2025cheng.pdf)
- **[DOC] Практический «народный» инструмент:** `syncalong` — Whisper (word-level
  timestamps) + динамическое программирование, которое натягивает распознанные слова на
  *уже имеющийся* текст лирики. — [syncalong docs](https://syncalong.readthedocs.io/)

### Inferences

- **[INFER] Ранжирование под наши ограничения (CPU / RX 580, нет CUDA).**
  1. **SOFA** — первый выбор: MIT, словарь — простой текстовый файл, есть ONNX-путь
     (а значит CPU/DirectML реально), есть `matching mode` на случай, что наша таблица
     слогов не полна. 2. **torchaudio `forced_align`** — второй выбор как «свой код в 100
     строк» на wav2vec2-base (CPU выполнимо для 180 с), но с ARPAbet-проблемой (см. КВ2) и
     риском удаления API в 2.9 — фиксировать версию torchaudio. 3. **SingAlign** — только
     как сверка: англ. модель + 39 ARPAbet + SP хорошо ложится на скэт-лексикон, но
     лицензия вес NC и в бенчмарке подавалась gold-фонемная последовательность, то есть
     заявленные mIoU не переносятся на наш режим. 4. **MFA** — последний: придётся
     обучать акустическую модель с нуля (у нас 180 с данных — безнадёжно) либо принять
     речевую модель, не видевшую длинных вокализованных гласных. 5. **WhisperX /
     whisper-timestamped — отбросить**: оба требуют лексической ASR-гипотезы; на
     бессловесном скэте Whisper будет галлюцинировать текст, и ограничение
     «non-alphanumeric → нет таймстемпа» делает их непригодными даже для вспомогательной
     роли.
- **[INFER] Нелексичность скэта обходится не выбором алайнера, а конструкцией словаря.**
  Все рассмотренные инструменты (SOFA, MFA, SingAlign, torchaudio+лексикон) принимают
  произвольную последовательность фонем из фиксированного инвентаря; «реальность» слова
  нигде не проверяется. Непригодны именно те, у кого вход — текст, проходящий через
  обученную языковую модель (Whisper).
- **[INFER] У нас a-cappella и уже есть ручные метки фраз**, поэтому самый дорогой этап
  обычных пайплайнов (разделение вокала + поиск вокальных сегментов) не нужен; demucs
  можно не запускать вовсе.

### Gaps

- **[GAP] Публичной предобученной MFA-модели для пения не нашёл.** Поиск по MFA-доке и
  GitHub дал только речевые модели и общий рецепт `mfa train` (ближайший пример пайплайна —
  `coqui-ai/open-bible-scripts`, данные речевые). Утверждать, что «у MFA есть singing
  recipe», нельзя.
- **[GAP] Gentle** — в выдачах не появился ни разу; у меня нет свежего (2025–2026)
  источника о его состоянии, поэтому в отчёте его следует подать как «не проверено /
  проект, по-видимому, не обновлялся», без оценки точности.
- **[GAP] AlignSVS** — названия с таким именем в выдачах не нашлось. Возможна путаница с
  SOFA/SingAlign или с alignment-модулями внутри SVS-систем (DiffSinger-семейство).
  Не подтверждено.
- **[GAP] MIREX «Automatic Lyrics-to-Audio Alignment»** — отдельной страницы задачи с
  актуальными результатами в выдачах не оказалось; цифры по этой задаче в отчёт давать
  нечем.
- **[GAP] Нет ни одной публикации, тестирующей WhisperX/Whisper на *пении*** — ни «за», ни
  «против». Все заявленные цифры WhisperX — речевые бенчмарки.

---

## КВ2. Можно ли накормить фонетический алайнер искусственным лексиконом бессмысленных слогов

### Takeaway

Да — но с одним жёстким ограничением, которое документация MFA формулирует прямо:
добавлять произношения можно, **пока не вводятся новые фонемы**. Для скэта это означает,
что `ba / da / wa / ra / di / lai / n-da` расписываются через ARPAbet-инвентарь (39 фонем
для английской модели SingAlign; аналогично для MFA English ARPA/MFA словарей).
Главная документированная ловушка: выравнивание **обязано** израсходовать все фонемы
произношения, и у каждой фонемы есть минимальная длительность (по умолчанию 10 мс), —
то есть лишняя придуманная фонема физически выталкивает границу.

### Cited Findings

- **[DOC] Можно дописывать произношения, но не фонемы:** «pronunciations can be added on top
  of the dictionary, as long as no additional phones are introduced»; и «adding
  pronunciations is generally helpful, especially for different styles and dialects». —
  [English (US) MFA dictionary v3.1.0](https://mfa-models.readthedocs.io/en/latest/dictionary/English/English%20%28US%29%20MFA%20dictionary%20v3_1_0.html)
- **[DOC] Жёсткое ограничение на расход фонем:** «alignment must include all phones specified
  in the pronunciation of a word», и каждая фонема имеет минимальную длительность
  (по умолчанию 10 мс). — [English (US) ARPA dictionary](https://mfa-models.readthedocs.io/en/latest/dictionary/English/English%20%28US%29%20ARPA%20dictionary%20v3_0_0.html)
- **[DOC] G2P как способ построить словарь:** при наличии предобученной G2P-модели MFA умеет
  сгенерировать словарь прямо из транскриптов («If there is a pre-trained G2P model, we can
  generate a customised pronunciation dictionary from our transcripts»); туториал относится
  к v1.1.0, имена команд в v3 иные. — [MFA G2P reference](https://montreal-forced-aligner.readthedocs.io/en/latest/reference/g2p/index.html),
  [туториал](https://chenzixu.rbind.io/resources/1forcedalignment/fa4/)
- **[DOC] Документированная трудность с нестандартной слоговой структурой:** Interspeech 2025
  (кантонский) — «checked syllables», то есть слоги с нерелизованной смычной кодой,
  «might be a challenge to MFA due to lack of audible release». — [Interspeech 2025](https://www.isca-archive.org/interspeech_2025/so25_interspeech.pdf)
- **[DOC] Определение слогового онсета, важное для разметки:** Pons/Gong/Serra определяют
  онсет слога как **начало начального согласного, а если его нет — начало центральной
  гласной**. — [ISMIR 2017 / arXiv 1707.03544](https://ar5iv.labs.arxiv.org/html/1707.03544)
- **[DOC] Конкурирующее определение «нотного» онсета у Dzhambazov et al.:** при разметке
  «special care is taken to place the note onset on the time instant, at which the pitch
  becomes steady. Thus we avoid placing the onset on an unvoiced phoneme at the beginning of
  a syllable». — [ISMIR 2016, Dzhambazov, Srinivasamurthy, Şentürk, Serra](https://archives.ismir.net/ismir2016/paper/000243.pdf)
- **[DOC] У SOFA словарь — отдельный файл, подменяемый флагом `--dictionary`**, а при
  необходимости весь g2p-модуль заменяется своим. — [SOFA](https://github.com/qiuqiao/SOFA)
- **[DOC] У SingAlign англ. инвентарь фиксирован: 39 фонем ARPAbet + `SP`.** —
  [SingAlign](https://huggingface.co/pymaster/SingAlign)

### Inferences

- **[INFER] Конкретный рецепт лексикона под нашу таблицу** (ARPAbet, безопасный подмножеством
  39 фонем; записывается в формате MFA `слово<TAB>фонемы через пробел` либо в формат словаря
  SOFA):
  ```
  ba    B  AA
  da    D  AA
  wa    W  AA
  ra    R  AA
  di    D  IY
  la    L  AA
  lai   L  AY
  n     N              # «n-da» — это слоговой /n/ как отдельная единица, см. ниже
  nda   N  D  AA
  a     AA             # «бесконсонантное продолжение» предыдущего слога
  am    AA  M          # «a(m)» — закрывающий носовой
  ap    AA  P          # «(p)» — закрывающая смычная
  m     M
  p     P
  ```
- **[INFER] Пять ловушек, каждая выводимая из документированных фактов выше.**
  1. **Лишняя фонема = сдвинутая граница.** Правило «все фонемы обязаны быть израсходованы»
     + минимум 10 мс на фонему означает, что если расписать `lai` как `L AY IY` «для
     красоты», алайнер обязан выделить время на `IY` и срежет хвост соседней ноты.
     Держать произношения **минимальными**: один согласный + один гласный.
  2. **`(p)` и `(m)` — самый опасный класс.** Кантонский случай из Interspeech 2025 прямо
     показывает: нерелизованная смычная кода плохо выравнивается, потому что у неё нет
     слышимого релиза. У нас `(p)` в конце фразы — почти наверняка именно нерелизованный
     закрывающий жест. Практический вывод: кодировать `(p)`/`(m)` **не как обязательную
     фонему**, а как опциональный вариант произношения (`aap  AA`, `aap  AA P` — две
     строки для одного «слова»), иначе алайнер выест 10+ мс из конца сустейна.
  3. **Бесконсонантный `a` после согласного слога — это НЕ новый фонетический сегмент.**
     Если `ba-ba-da-a` расписать как четыре «слова», алайнер попытается найти четыре
     отдельных акустических события, а в аудио там один непрерывный гласный. Фонетический
     алайнер эту границу поставить **не может** (Pons/Gong/Serra прямо называют
     «ambiguous vowel-to-vowel or vowel-to-semivowel transitions» отдельным классом ошибок,
     ~15.61% их ошибок). Вывод: такие границы должны приходить **из F0/ODF, а не из
     алайнера** — см. КВ3 и КВ5.
  4. **Нет пауз между слогами → нет `sp`.** В MFA/SOFA необязательный `sp`/`AP` добавляется
     между словами; внутри скэт-фразы его быть не должно, иначе алайнер вставит
     фантомные микропаузы. Dzhambazov и соавторы делают `sp` опциональной и ставят её
     только в конце слова, «so it will appear in the detected sequence only if there is
     some non-vocal part or the singer makes a break for breathing».
  5. **Фонемные модели, обученные на речи, на пении слабы — измеренно.** У Dzhambazov и
     соавторов фонемный recall на a-cappella составил **37%** (при 44% в сравнимой
     работе Gupta et al. без заданной лирики), с прямым выводом авторов: «our phoneme
     models trained only on speech might not be the most optimal choice». Это цифра,
     которую стоит привести в отчёте как аргумент «не доверять фонемным границам
     внутри фразы без F0-подпорки».
- **[INFER] Два определения онсета конфликтуют, и нам нужно выбрать второе.** Для
  *лирического* выравнивания онсет — начало согласного (Pons). Для *нотного* —
  момент стабилизации высоты (Dzhambazov). Поскольку deliverable — партитура, в ABC нужно
  использовать «нотное» определение, а разницу (длительность согласного, ~20–60 мс)
  трактовать как анакрузу внутри ноты, а не как отдельное событие.
- **[INFER] Запятые в нашей таблице** («commas separate sub-phrases within one timestamp»)
  следует отображать именно в опциональную `sp`/`AP`: это единственное место внутри
  timestamp-группы, где фонетический алайнер вправе поставить паузу.

### Gaps

- **[GAP] Прямого источника «как выравнивать псевдослова / nonce words кастомным
  лексиконом» я не нашёл** — ни в MFA-доке, ни в фонетической литературе по nonce-word
  alignment. Рецепт выше — [INFER] из документированных ограничений словаря, а не
  воспроизведение опубликованной методики. Это важно пометить в отчёте.
- **[GAP] Формат файла словаря SOFA и его полный фонемный инвентарь** на README не описаны
  (отсылка к `modules/g2p/readme_g2p.md`, который я не прочитал). Перед реализацией надо
  открыть этот файл в репозитории.

---

## КВ3. От слоговых онсетов к НОТНЫМ онсетам: всегда ли один слог = одна нота

### Takeaway

Опубликованная рабочая гипотеза — «переход к следующему слогу лирики **обычно** влечёт
переход к новой музыкальной ноте» (Dzhambazov et al., ISMIR 2016), и она сформулирована
именно как вероятностная, а не жёсткая: авторы встраивают её в *транзиционную матрицу*
VTHMM с конечным весом `q`, а не как ограничение. Обратного соответствия нет: мелизма
(много нот на один слог) — норма, и Pons/Gong/Serra прямо суммируют длительности
нескольких нот внутри одного слога. Для скэта специальной научной литературы по
соотношению «слог ↔ нота» я не нашёл; единственная найденная работа о скэте
(Армстронг, «Skid Dat De Dat», 2007) утверждает, что стандартная нотация скэт
принципиально недоописывает.

### Cited Findings

- **[DOC] Ключевая формулировка:** «we consider the fact that transition to next lyrics
  syllable usually implies transition to a new musical note. To this end we formulate rules
  that guide the transition between consecutive phonemes when a note onset is present». —
  [ISMIR 2016, Dzhambazov et al.](https://archives.ismir.net/ismir2016/paper/000243.pdf)
- **[DOC] Там же — физическое обоснование:** «at a phoneme transition, in parallel to timbral
  change, a change of pitch or an articulation accent may be present, which contributes to
  the perception of a distinct vocal note onset. For example, a note onset occurs
  simultaneously with the first vowel in a syllable.» — [ISMIR 2016](https://archives.ismir.net/ismir2016/paper/000243.pdf)
- **[DOC] Четыре правила перехода (полностью, это цитируемое ядро метода).** Пусть `V` —
  гласный, `C` — согласный, `L` — гласный, ликвида (`LL, M, NN`) или полугласный `Y`.
  Межслоговые: `R1: i=V, j=¬L`; `R2: i=C, j=L`. Внутрислоговые: `R3: i=V, j=C`;
  `R4: i=¬L, j=V`. Правило модификации вероятности:
  `a_ij(t) = a_ij − g(t,t0)·q` при R1 или R3; `a_ij(t) = a_ij + g(t,t0)·q` при R2 или R4.
  Смысл: «if the current phoneme is vocal and the next is non-voiced (e.g. R1, R3),
  Eq. (1) discourages transition to next phoneme and encourages transition in the opposite
  cases». Правила предполагают **один гласный на слог** (верно для турецкого, а также
  «Japanese and to some extent Italian»). Для `R2` отмечено: то же правило действует, если
  следующий слог начинается с ликвиды, «according to the observation that pitch change takes
  place during a liquid preceding the vowel». — [ISMIR 2016](https://archives.ismir.net/ismir2016/paper/000243.pdf)
- **[DOC] Численные параметры этого механизма.** `σ = 0.075 с`, то есть онсет влияет на
  область **0.15 с** — «a threshold suggested for vocal onset detection evaluation by [6]
  and used in [12]»; весовая функция `g(t,t0)` — нормальное распределение с пиком в `t0`,
  обрезанное при `|t−t0| > σ`. Оптимальная сила правил `q = 0.23`. — [ISMIR 2016](https://archives.ismir.net/ismir2016/paper/000243.pdf)
- **[DOC] Мелизма — штатный случай у Pons/Gong/Serra:** длительность каждой ноты выражается
  относительно четверти, темп отбрасывается, относительные длительности нормируются на
  длину записи, и затем **суммируются по слогу** («summed per syllable»). То есть один слог
  явно может охватывать несколько нот. — [arXiv 1707.03544](https://ar5iv.labs.arxiv.org/html/1707.03544)
- **[DOC] Определение мелизмы в нотационной практике:** «several notes are sung on one
  syllable; this is called melisma», слог выравнивается по первой ноте, а когда мелизма
  приходится на последний/единственный слог слова — рисуется extender line до последней
  ноты мелизмы. — [LilyPond: multiple notes to one syllable](https://lilypond.org/doc/v2.25/Documentation/notation/multiple-notes-to-one-syllable)
- **[DOC] Обратного общепринятого термина не существует:** на нотационном форуме
  констатируют, что устоявшегося слова для «несколько слогов на одну ноту» нет,
  участники предлагают описательные формулировки. — [notat.io](https://www.notat.io/viewtopic.php?p=8114)
- **[DOC] Про скэт как проблему нотации:** исследование 2007 года по «Skid Dat De Dat»
  Луи Армстронга утверждает, что скэт содержит музыкальные данные, которые стандартная
  нотация теряет, и предлагает фонетические транскрипции и осциллограммы как
  альтернативу, используя инструментарий прикладной лингвистики для анализа скэт-слогов. —
  [Digital Library / KB](https://ibl.kb.nl/article/0000000121210/1/2/7)
- **[DOC] Автоматическая раздача скэт-слогов по нотам как софтверная практика:** Myriad
  Virtual Singer имеет команду, которая поёт заготовленные скэт-слоги на нотах без
  лирики, выбирая слог по высоте ноты или случайно из списка — то есть инверсия
  соотношения «одна нота = один слог» реализована в коммерческом софте. —
  [Myriad Harmony Assistant: Quick Scat](https://myriad-online.com/resources/docs/harmony/english/vsquickscat.htm)
- **[DOC] Насколько эта гипотеза вообще полезна — измеренно.** Baseline (все онсеты
  обнулены, `Δn_t = 0`): точность выравнивания **70.2%**. С oracle-онсетами (ручная
  MIDI-разметка): **83.5%**. С автоматическими онсетами лучший результат при recall
  онсетов **72.3%** (`c_F = 3.5`); повышение recall выше этого **ухудшало** результат,
  «because there are too many false alarms, resulting in forcing false transitions». —
  [ISMIR 2016](https://archives.ismir.net/ismir2016/paper/000243.pdf)
- **[DOC] Расхождение партитуры и исполнения — доминирующий источник ошибок.** У
  Pons/Gong/Serra из 512 тестовых онсетов 70 ложных, и **71.42%** ошибок — именно
  score-performance mismatch (вставленные, пропущенные или иначе спетые слоги);
  ещё 15.61% — неоднозначные переходы гласный→гласный / гласный→полугласный. —
  [arXiv 1707.03544](https://ar5iv.labs.arxiv.org/html/1707.03544)
- **[DOC] Два типа онсетов в певческой транскрипции (метод, адаптированный из фламенко,
  Molina et al.):** «interval onsets» — долговременные изменения контура высоты,
  детектируются фильтром-производной Гаусса; «steady pitch onsets» — выводятся из
  разрывов высоты. Извлечённые онсеты превращаются в бинарную покадровую активацию
  `Δn_t ∈ {0,1}`. — [ISMIR 2016](https://archives.ismir.net/ismir2016/paper/000243.pdf)

### Inferences

- **[INFER] Ответ на вопрос в лоб: нет, один слог ≠ одна нота, и наша таблица это сама
  показывает.** Запись `ba-ba-da-a` и `wa-ra-da-a-a` с «голой гласной после согласного
  слога» — это ровно запись мелизмы средствами ASCII: `da-a-a` = один слог `da` на трёх
  нотах. Если принять эту интерпретацию (а она согласуется с нотационным определением
  мелизмы), то **число слоговых единиц в строке = число нот**, а число *лексических*
  слогов меньше. Это даёт прямое правило: считать элементы между дефисами «нотными
  слотами», а «голая гласная» получает в ABC подчёркивание `_` вместо текста (см. КВ6).
- **[INFER] Для нашего случая направление задачи инвертировано и это снимает главный
  источник ошибок.** 71.42% ошибок у Pons/Gong/Serra — score-performance mismatch. У нас
  «партитура» (таблица слогов) снята **с того же самого исполнения** вручную, поэтому
  mismatch по составу слогов близок к нулю. Остаётся только второй класс (ambiguous
  vowel-to-vowel, ~15.6%) — и именно он у нас преобладает, потому что скэт состоит из
  открытых слогов `CV`.
- **[INFER] Численные параметры, которые можно переиспользовать прямо.** Допуск вокального
  онсета **0.15 с** (Molina et al., использован и у Dzhambazov) — это нужное окно, в
  пределах которого рукописная метка mm:ss и пик F0-ODF считаются «тем же событием».
  Заметим: наши метки даны с точностью **1 секунда** (mm:ss), то есть на порядок грубее
  этого окна. Значит рукописные метки годятся **только как метки начала фразы**
  (и как разрешение неоднозначностей порядка), но не как источник точного времени
  нотного онсета. Это, пожалуй, самое важное практическое следствие для нашего
  пайплайна.
- **[INFER] Правило R2/R4 даёт конкретное указание для наших `l`/`r`-слогов.** `lai`, `la`,
  `ra` начинаются с ликвид, а по наблюдению, которое цитирует Dzhambazov, изменение
  высоты происходит **во время ликвиды, предшествующей гласной** — то есть нотный онсет
  для `lai`/`ra`/`la` следует ставить раньше начала гласной, в отличие от `ba`/`da`
  (смычные), где онсет совпадает с релизом в гласную.

### Gaps

- **[GAP] Научной работы именно о соотношении слоговых и нотных онсетов в джазовом
  скэте не нашлось.** Единственный найденный скэт-источник (Армстронг 2007) —
  музыковедческий и аргументирует *противоположное*: что нотация недостаточна.
  Переносить турецкие makam / jingju цифры на скэт — экстраполяция, и это надо
  обозначить в отчёте явно.
- **[GAP] Нет данных о том, как часто в скэте несколько слогов приходятся на одну высоту**
  (случай, обратный мелизме). Наша таблица подсказок на это не даёт.

---

## КВ4. Детекция границ фраз по разрывам таймстемпов: пороги

### Takeaway

**Канонического опубликованного порога в секундах я не нашёл** — это главный честный
результат по этому вопросу. Литература единодушна, что разрыв (gap / offset-to-onset
interval) — сильнейший перцептивный сигнал границы фразы, сильнее высотных интервалов,
но порог во всех моделях остаётся настраиваемым параметром, а не константой.
Опубликованных значений специально для медленных баллад нет.

### Cited Findings

- **[DOC] Grouper (Melisma Music Analyzer, Temperley):** извлекает структуру фраз из
  монофонических мелодий, считая «gap score» для каждой позиции ноты и выбирая
  сегментацию с минимальным суммарным штрафом; вход включает inter-onset intervals и
  **offset-to-onset intervals (OOI)**, которые «measure the rests between successive note
  pairs». — [Rodríguez-López, CMMR 2013](https://dspace.library.uu.nl/bitstream/handle/1874/289643/MRodriguez-CMMR13-corrected.pdf?sequence=1)
- **[DOC] Перцептивное правило разрыва:** исследование 2015 г. в *Psychomusicology*
  сравнивало две модели сегментации и нашло, что gap-правило модели воспринимаемой
  фразовой структуры (большие временные интервалы между нотами сигнализируют границу
  фразы) объясняет нюансы, которые более общая модель упускает; при сопоставимой
  суммарной точности предсказаний. — [«Minding the gap: An experimental assessment of
  musical segmentation models»](https://utd.academia.edu/BartRypma)
- **[DOC] Время важнее высоты:** в эксперименте ISMIR 2007 «the effect of inter-onset
  intervals is significant, while that of pitch intervals was not»; ритм и динамика
  влияют на сегментацию сильнее, чем размер и направление высотного интервала. —
  [ISMIR 2007](https://archives.ismir.net/ismir2007/paper/000287.pdf)
- **[DOC] Альтернативная эвристика — относительная, а не абсолютная:** патентный метод
  прибавляет длительность каждой паузы к предшествующей ноте, считает среднюю длительность
  ноты и помечает как конец фразы ноты, длинные **относительно этого среднего** («notes
  having a long duration with respect to the average note duration is set to constitute the
  phrase end»). — [US 5756918](https://patents.justia.com/patent/5756918)
- **[DOC] Единственное найденное конкретное число в близкой задаче: 0.372 с** — патент на
  преобразование речи в пение «starts with a threshold value of 0.372 seconds and merges any
  shorter segment into a neighbor». Это порог **слияния сегментов после детекции онсетов**,
  а не правило границы фразы. — [US 9666199 / 10290307 и родственные](https://patents.justia.com/patent/5756918)
- **[DOC] Про тишину в пении против речи:** работа 2003 г. в *Canadian Acoustics* нашла, что
  «phrase boundary silence events are typically longer than that in speech utterances»,
  и что «singing files overall tend to have less silence than talking files, although there
  is considerable overlap»; численного порога в прочитанном фрагменте нет, метод детекции
  тишины — SPL с гистерезисом. — [JCAA](https://jcaa.caa-aca.ca/index.php/jcaa/article/download/1531/1277/1667)
- **[DOC] Косвенный ориентир из речевой литературы (переносить осторожно):**
  средняя длительность дыхательной группы — **1.9 с**, 87% укладываются в **3.0 с**;
  сами шумы вдоха длятся **200–500 мс**. — [Trouvain et al.](https://www.coli.uni-saarland.de/~moebius/documents/trouvain_etal_sp2020.pdf),
  [Interspeech 2021 (Werner et al.)](https://www.isca-archive.org/interspeech_2021/werner21_interspeech.html)
- **[DOC] Как паузы трактуются в форсированном выравнивании:** `sp` ставится опционально в
  конце каждого слова и «will appear in the detected sequence only if there is some
  non-vocal part or the singer makes a break for breathing». — [ISMIR 2016](https://archives.ismir.net/ismir2016/paper/000243.pdf)
- **[DOC] У SingAlign есть отдельная обученная «breath head»** — бинарный покадровый
  детектор дыхания (`AP`). — [SingAlign](https://huggingface.co/pymaster/SingAlign)
- **[DOC] Длина фразы как единица разметки:** у Dzhambazov «a musical phrase spans 1 to 4
  words depending on the duration of the words»; в датасете 75 секций, 2–5 фраз на секцию,
  1–4 слова на фразу, 732 слова всего, 12 записей, 19 минут. —
  [ISMIR 2016](https://archives.ismir.net/ismir2016/paper/000243.pdf)

### Inferences

- **[INFER] Практический порог для нашего случая следует выводить из данных, а не из
  литературы, и у нас есть чем.** 180 с / 49 фраз даёт среднюю фразу **~3.7 с** — что
  уже вдвое длиннее средней речевой дыхательной группы (1.9 с), как и ожидается для
  медленного Largo у профессионального ансамбля. Разумная калибровка: взять
  распределение разрывов «конец последней ноты фразы i → метка фразы i+1» из собственного
  F0-трека и искать бимодальность; литература (gap-правило, OOI в Grouper) оправдывает
  сам метод, но не константу.
- **[INFER] Оценка «снизу» для нижнего порога: 200–500 мс.** Если разрыв короче
  длительности самого шума вдоха (200 мс), это физически не может быть дыхательная
  граница фразы, а значит — артикуляционная пауза внутри фразы (наши запятые). Это
  даёт защищаемый нижний порог, хотя он выведен из речевых измерений.
- **[INFER] Для нас задача существенно проще, чем в литературе:** границы фраз у нас **уже
  даны** 49 метками mm:ss. Детектор границ нужен не для поиска фраз, а только для
  (а) уточнения каждой метки с точностью 1 с до точности ~0.05 с и (б) решения, писать ли
  в ABC паузу (`z`) и какой длительности. Для (б) достаточно порога из [INFER] выше.
- **[INFER] «(fading out)» в последней фразе (`02:48 a-a-a-a (fading out)`) — особый
  случай:** конец фразы определяется не паузой, а падением громкости; в ABC это ферматa /
  длинная нота, а не серия нот, и детектор разрывов тут даст ложный результат. Разметить
  вручную.
- **[INFER] Относительный критерий из патента US 5756918 («нота длинная относительно
  средней») лучше абсолютного для Largo:** при темпе Largo абсолютный порог 0.372 с
  попадёт внутрь обычной четверти, тогда как относительное правило масштабируется с
  темпом автоматически.

### Gaps

- **[GAP] Опубликованных значений порога разрыва специально для медленных баллад нет.**
  Я искал по нескольким формулировкам (тишина/дыхание/пороги фраз, OOI/IOI/паузы) —
  ни один источник не даёт числа в секундах как рекомендацию. В отчёте следует сказать
  это прямо, а не подставлять чужое число.
- **[GAP] Работы 2003 г. (JCAA) я не читал целиком** — там есть метод (SPL с гистерезисом),
  но распределения длительностей границевых пауз в прочитанном фрагменте нет.
- **[GAP] Ни одного измерения дыхательных пауз на *пении* ансамбля** (а тем не менее
  Swingle Singers — ансамбль, где дыхание может быть разнесено между голосами, то есть
  в лид-линии паузы может не быть вообще). Это серьёзная методологическая оговорка.

---

## КВ5. Использование слоговых таймингов для КОРРЕКЦИИ pitch-трека (score-informed сегментация нот)

### Takeaway

Это самый хорошо обеспеченный источниками пункт. Каноническая работа —
**Pons, Gong, Serra, ISMIR 2017, «Score-informed syllable segmentation for a cappella
singing voice with CNNs»**: вместо порогования/peak-picking функции детекции онсетов
применяется **Viterbi-декодирование, информированное длительностями из партитуры**,
причём декодированная последовательность содержит **ровно столько слогов, сколько в
партитуре**. Код открыт. Второй столп — **Dzhambazov et al., ISMIR 2016** (VTHMM,
онсеты из F0 модифицируют вероятности перехода фонем). Оба имеют открытый код и
оба укладываются в CPU.

### Cited Findings

- **[DOC] Метод Pons/Gong/Serra целиком.** CNN оценивает функцию детекции слоговых онсетов
  (ODF), а score-informed Viterbi находит границы вместо порогования ODF.
  Как используется партитура: длительность каждой ноты выражается относительно четверти,
  **темп отбрасывается**; относительные длительности нормируются на длину записи, давая
  абсолютные, и суммируются по слогу. Ожидаемая длительность каждого слога — среднее
  гауссианы с **σ = 0.35 × mean**; эти распределения служат **вероятностями перехода
  между состояниями**. Скрытые состояния — кандидатные позиции онсетов с шагом hop size;
  наблюдаемая вероятность состояния — значение ODF в нём. Декодированная
  последовательность содержит столько же слогов, сколько в партитуре; первая и последняя
  границы жёстко закреплены на начале и конце аудио (ведущая и хвостовая тишина
  отрезаются). — [arXiv 1707.03544 / ISMIR 2017](https://ar5iv.labs.arxiv.org/html/1707.03544)
- **[DOC] Параметры сигнальной части:** STFT с окном **25 мс** и hop **10 мс**; вход —
  80 лог-мел полос с контекстом 21 кадр; ODF сглаживается **5-кадровым окном Хэннинга**;
  базовая модель следует Schlüter et al.; предложенные CNN используют разные формы
  фильтров первого слоя (temporal/timbral варианты по Pons et al.), предсказания
  объединяются поздним слиянием через **перемножение** выходных вероятностей. —
  [arXiv 1707.03544](https://ar5iv.labs.arxiv.org/html/1707.03544)
- **[DOC] Метрика и результаты.** Онсет верен в пределах ±τ, **τ = 0.05 с**; оффсет верен
  в пределах ±20% размеченной длительности слога или ±τ — что больше. Лучший результат
  (позднее слияние, 32 фильтра второго слоя) **F = 86.37%**; baseline Schlüter et al.
  **81.93%**; baseline Obin et al. **40.61%**. Датасет: 39 интерпретаций 31 арии, 11
  певцов (роли dan и laosheng), 44.1 кГц, предварительно нарезано на фразы — 291 фраза,
  2641 слог; разметка онсетов в Praat, длительности из партитуры; случайное разбиение
  60/20/20. — [arXiv 1707.03544](https://ar5iv.labs.arxiv.org/html/1707.03544)
- **[DOC] Код:** https://github.com/ronggong/jingjuSyllabicSegmentaion/tree/v0.1.0
  (ссылка из статьи; есть и корневой репозиторий
  [ronggong/jingjuSyllabicSegmentaion](https://github.com/ronggong/jingjuSyllabicSegmentaion)).
- **[DOC] Зачем вообще Viterbi вместо порога — аргумент авторов:** порогование или
  peak-picking «would select false onsets with amplitudes similar to real ones». —
  [arXiv 1707.03544](https://ar5iv.labs.arxiv.org/html/1707.03544)
- **[DOC] Dzhambazov et al.: F0 → онсеты → транзиционная матрица.** Контур высоты вокала
  извлекается методом, который одновременно детектирует вокальные сегменты и высоту
  (бин 7.5 цента — «approximately corresponds to the smallest noticeable change in Makam
  melodic scales»; метод намеренно **не выбрасывает** интервалы с низкой магнитудой
  пиков, чтобы сохранить тихие концы фраз). Затем адаптируется метод автоматической
  певческой транскрипции для фламенко, «designed to handle singing with high degree of
  vocal pitch ornamentation», в расчёте на вибрато и мелизмы. Детекция сознательно
  настраивается на **повышенный recall за счёт precision** снижением параметра `c_F`
  (минимальный выход гауссова фильтра). Выравнивание — forced-alignment Viterbi:
  `δ_t(j) = max_{i∈(j, j−1)} δ_{t−1}(i) · a_ij(t) · b_j(O_t)`. —
  [ISMIR 2016](https://archives.ismir.net/ismir2016/paper/000243.pdf)
- **[DOC] Код Dzhambazov:** https://github.com/georgid/AlignmentDuration/tree/noteOnsets
  («To encourage reproducibility of this research an efficient open-source implementation
  together with documentation is available at …»). Датасет и разметка границ фраз выложены
  под CC: http://compmusic.upf.edu/turkish-makam-acapella-sections-dataset ; разметка
  онсетов: http://compmusic.upf.edu/node/233 . —
  [ISMIR 2016](https://archives.ismir.net/ismir2016/paper/000243.pdf)
- **[DOC] Акустическая часть Dzhambazov:** первые 12 MFCC + их дельты; на каждую фонему
  одноштатный HMM с 9-компонентной гауссовой смесью; HMM конкатенируются в фонемную сеть
  по G2P-правилам. Фонемный recall на a-cappella — **37%**. —
  [ISMIR 2016](https://archives.ismir.net/ismir2016/paper/000243.pdf)
- **[DOC] Предшественники, на которые опираются оба:** вероятностная модель нотного
  события, где нота состоит из состояний attack/sustain/decay, и онсет детектируется,
  когда путь декодирования проходит через attack-состояние новой ноты (Ryynänen &
  Klapuri); сегментация нот набором ODF на основе контура высоты и громкости
  (Molina et al., фламенко), с recall онсетов **81–84%**. —
  [ISMIR 2016](https://archives.ismir.net/ismir2016/paper/000243.pdf)
- **[DOC] Более ранний базис по F0-сегментации:** ISMIR 2004 — сегментация нот в
  реальном времени, где оценка f0 используется для разметки нотных объектов, с функциями
  детекции, растущими на атаках, и peak-picking для выбора онсетов (не score-informed). —
  [ISMIR 2004](https://archives.ismir.net/ismir2004/paper/000242.pdf)

### Inferences

- **[INFER] Прямая адаптация Pons/Gong/Serra под наши данные — главная рекомендация
  отчёта.** Их схема нуждается в двух вещах: (1) последовательность единиц известной
  *относительной* длительности и (2) ODF. У нас (1) частично есть — 49 групп слогов — но
  **без длительностей**. Зато у нас есть то, чего у них не было: **абсолютные времена
  начала каждой группы**. Значит их алгоритм упрощается и ужесточается одновременно:
  вместо одной глобальной нормировки на длину записи — нормировка **внутри каждой из 49
  фраз** между двумя известными временными якорями; число слогов в фразе фиксировано
  таблицей; σ = 0.35 × mean берётся как есть. Это ровно «score-informed Viterbi»,
  в котором роль партитуры играет наша таблица.
- **[INFER] Инициализация ожидаемых длительностей при отсутствии нотных значений.**
  Поскольку нотных длительностей у нас нет, равномерное деление интервала фразы на
  N слогов — корректная «неинформативная» инициализация для среднего гауссианы;
  σ = 0.35 × mean при этом остаётся весьма широкой (±35%), то есть ODF сохраняет
  решающее слово. Это согласуется с их собственным дизайном, где партитура —
  «мягкая» подсказка.
- **[INFER] Чем заменить их CNN-ODF на нашем железе.** Их CNN обучена на jingju и на наш
  материал не переносится. Доступная локально замена: ODF Molina-типа на контуре
  F0 из **torchcrepe** (есть в окружении) — «interval onsets» через фильтр-производную
  Гаусса по контуру высоты + «steady pitch onsets» из разрывов высоты, плюс
  librosa-онсеты по энергии/спектру. Важно: Dzhambazov специально крутили `c_F` в сторону
  **высокого recall**, и у них нашёлся оптимум (72.3%), после которого рост recall
  **вредил**. У нас ограничение «ровно N слогов во фразе» в Viterbi автоматически
  подавляет ложные пики, поэтому можно идти на recall выше их оптимума — но это
  предположение, требующее проверки на данных.
- **[INFER] Численные настройки, которые надо просто взять готовыми:**
  hop **10 мс** и окно **25 мс** для ODF; сглаживание ODF **5-кадровым Хэннингом**;
  допуск оценки онсета **±50 мс** (Pons) или **±150 мс** для вокальных онсетов
  (Molina, использован Dzhambazov) — для нашего отчёта лучше заявлять ±50 мс как цель
  и ±150 мс как приемлемое; закрепление первой и последней границы фразы на её
  временных якорях (их приём «first and last boundaries fixed»).
- **[INFER] Почему это решает именно нашу проблему.** F0-трек сам по себе не знает, где
  `da-a-a` — три ноты, а не одна с вибрато: на лигатурном переходе гласная→гласная
  F0 меняется плавно, и peak-picking эту границу теряет (Pons: 15.61% их ошибок —
  именно vowel-to-vowel/semivowel). Знание «здесь ровно три слоговых слота» переводит
  задачу из «найти пики» в «распределить три границы оптимально», что и есть
  вклад score-informed Viterbi.
- **[INFER] Двухуровневая архитектура под наш deliverable.** Уровень 1 (фразы): 49
  рукописных метк → уточнение каждой по ODF в окне ±1 с (точность исходных метк — 1 с).
  Уровень 2 (ноты внутри фразы): score-informed Viterbi на N слоговых слотах между
  уточнёнными якорями. Уровень 3 (высоты): медиана F0 по torchcrepe внутри каждого
  полученного сегмента → MIDI-номер. Именно в этом порядке, потому что ошибка уровня 1
  распространяется вниз, а не наоборот.

### Gaps

- **[GAP] Работы, где таймкоды слогов используются как вход для коррекции pitch-трека
  (а не наоборот), я не нашёл.** Все найденные score-informed работы идут от нотной
  партитуры. Предложенная схема — [INFER]-адаптация, и это надо сказать в отчёте.
- **[GAP] Переносимость CNN-ODF Pons/Gong/Serra на не-jingju материал не проверена
  в самой статье** (датасет однороден: 11 певцов одной традиции). Использовать их
  предобученные веса на Swingle Singers — необоснованно.
- **[GAP] Не нашёл источника о том, как ведут себя эти методы на ансамблевом
  (многоголосном a-cappella) пении.** Все цитированные работы — соло. Для Swingle
  Singers это существенно: лид-линию, возможно, придётся выделять (demucs в окружении
  есть, но он обучен на инструментальном разделении, а не на разделении голосов хора).

---

## КВ6. Обратное направление: инструменты «(время, слог) + аудио → партитура (MusicXML/ABC) с лирикой»

### Takeaway

Готового инструмента «подай пары (время, слог) и аудио — получи партитуру с лирикой»
я не нашёл: это надо собирать самим. Но все необходимые кирпичи документированы и
установлены локально. На стороне ABC синтаксис выравнивания лирики (`w:`) покрывает
ровно те три случая, которые встречаются в нашей таблице: слог-на-ноту, мелизма (`_`)
и склейка нескольких слов под одну ноту (`<путь>`). На стороне Python — `music21` имеет
полноценный объект `Lyric` с явным `syllabic` ∈ {single, begin, middle, end}, а
`partitura` даёт быстрый `note_array`, но про лирику в её документации ничего не
нашлось.

### Cited Findings

- **[DOC] ABC: лирика на строке `w:` прямо под строкой нот, слоги выравниваются по нотам**
  («w:words yes S lyrics aligned with tune» в таблице стандарта v2.0). —
  [ABC standard v2.0](https://abcnotation.com/wiki/abc:standard:v2.0)
- **[DOC] ABC: три символа, которые нам нужны.**
  **Дефис** делит слово на слоги, каждый попадает на свою ноту («use hyphens between
  syllables to get them aligned with notes»). **Тильда** соединяет два слова под одной
  нотой («hey~ho» — два слова под одной нотой). **Подчёркивание** продлевает слог на
  следующие ноты с линией («`_` draws a thin "underscore" from the previous note to this
  one»). Для нескольких куплетов — просто несколько строк `w:`. Обратный слэш в конце
  строки `w:` продолжает её на следующей строке `w:`. —
  [ABC FAQ (J. Chambers)](https://trillian.mit.edu/~jc/doc/abc/ABC-FAQ.html),
  [New.Features](https://trillian.mit.edu/~jc/doc/abc/New.Features),
  [ABC tutorial: Words](https://trillian.mit.edu/~jc/doc/abc/ABCtut_Words.html)
- **[DOC] Нотационная конвенция, которую воспроизводит `_`:** линия-продление рисуется до
  последней ноты мелизмы (для односложного слова или последнего слога слова). —
  [Noteflight: Behind the Notation — Lyrics](https://notes.noteflight.com/?p=1117),
  [LilyPond](https://lilypond.org/doc/v2.25/Documentation/notation/multiple-notes-to-one-syllable)
- **[DOC] `music21`, точные имена API.** `GeneralNote.lyric` (read/write) принимает строку
  или объект `Lyric`; `None` удаляет все лирики; текст с переводами строк и номерами
  (`'1. Hi\n2. Bye'`) создаёт несколько лирик. `GeneralNote.lyrics` — список объектов
  `Lyric`. `GeneralNote.addLyric(text, lyricNumber=None, *, applyRaw=False,
  lyricIdentifier=None)`; `GeneralNote.insertLyric(text, index=0, *, applyRaw=False,
  identifier=None)`. Конструктор `Lyric(text='', number=1, *, applyRaw=False,
  syllabic=None, identifier=None)`; `syllabic` ∈ `'single' | 'begin' | 'middle' | 'end' |
  'composite'` (последнее **не поддерживается в MusicXML**), иное значение бросает
  `LyricException`; `Lyric.rawText` возвращает текст с восстановленными дефисами.
  **Парсинг дефисов:** хвостовой дефис → `syllabic='begin'`, ведущий → `'end'`,
  с двух сторон → `'middle'`, без дефисов → `'single'`; при `applyRaw=True` дефисы
  остаются в тексте, а `syllabic` становится `'single'`.
  `Lyric.setTextAndSyllabic(rawText, applyRaw=False)` делает тот же разбор и сбрасывает
  `components`. Элизии моделируются списком `Lyric` в `.components` (`isComposite`,
  атрибут `elisionBefore` с v6.7). —
  [music21 note module reference](https://www.music21.org/music21docs/moduleReference/moduleNote.html)
- **[DOC] `partitura`:** Python-пакет для символьной музыкальной информации, загрузка и
  экспорт MusicXML и MIDI; документация показывает построение NumPy-массива start/end/
  MIDI-pitch из `part.notes`, есть свойство `part.note_array`. **Времена в массиве — в
  единицах `divisions` из MusicXML**, и PyPI-страница рекомендует работать в долях
  (beats), поскольку `divisions` может меняться внутри файла. —
  [CPJKU/partitura](https://github.com/CPJKU/partitura),
  [usage.rst](https://github.com/CPJKU/partitura/blob/v0.4.0/docs/usage.rst),
  [PyPI](https://pypi.org/project/partitura/)
- **[DOC] Коммерческий пример обратной раздачи слогов:** Myriad Virtual Singer раздаёт
  скэт-слоги по нотам без лирики — по высоте ноты или случайно из списка. —
  [Myriad](https://myriad-online.com/resources/docs/harmony/english/vsquickscat.htm)

### Inferences

- **[INFER] Отображение нашей ASCII-нотации в ABC `w:` — один к одному, без потерь.**
  - `ba-ba-da-a` (4 нотных слота, 3 лексических слога, последняя — продление `da`)
    → `w: ba ba da _`
  - `wa-ra-da-a-a` → `w: wa ra da _ _`
  - `a-a-a-a (fading out)` → `w: a _ _ _` (одна гласная, 4 ноты) — либо `w: a a a a`,
    если это действительно 4 отдельные атаки; это решается только прослушиванием/ODF.
  - `wa-da-n-da-wa-da-di-a(m)` → `w: wa da n~da wa da di am` — тильда, если `n` и `da`
    делят одну ноту; `w: wa da n da wa da di am`, если `n` — отдельная нота (слоговой
    носовой, частый в скэте).
  - запятая внутри таймстемпа → разрыв строки `w:` / пауза `z` в строке нот.
  - `(p)` / `(m)` → присоединять к слогу (`am`, `ap`), не делать отдельным слотом:
    закрывающий согласный не несёт отдельной ноты.
- **[INFER] `_` в ABC и `syllabic` в music21 — это один и тот же факт в двух кодировках,**
  и конвертер между ними тривиален: ABC `_` ⇔ music21 нота **без** лирики, следующая за
  нотой с `syllabic='single'` или `'end'` (плюс MusicXML `<extend/>`, который music21
  порождает из этой конфигурации). Для дефисных цепочек: первый слог `'begin'`,
  средние `'middle'`, последний `'end'`.
- **[INFER] Рекомендуемый стек под наш deliverable** (всё локально, всё установлено):
  F0 — **torchcrepe**; ODF/онсеты — **librosa** + производная контура F0; сегментация —
  свой score-informed Viterbi (≈100 строк numpy, по рецепту Pons/Gong/Serra);
  сборка символьного объекта — **music21** (из-за полноценного `Lyric.syllabic`,
  которого в документации partitura нет); экспорт ABC — вручную из music21-объекта,
  поскольку поддержка `w:` при экспорте music21 → ABC не подтверждена.
  **partitura** использовать только если нужен быстрый `note_array`/квантизация —
  но помнить про `divisions` и совет работать в долях.
- **[INFER] Квантизация — отдельный, не покрытый литературой шаг.** Все цитированные
  работы остаются в абсолютном времени; переход «секунды → длительности ABC» требует
  оценки темпа. У нас есть сильная подсказка: это Largo BWV 1056 с известной нотной
  основой, то есть сетку долей можно взять из оригинальной партитуры Баха, а не
  выводить из аудио.

### Gaps

- **[GAP] Про лирику в `partitura` в найденной документации нет ничего.** Ни README, ни
  usage.rst, ни страницы PyPI (0.2.0 … 1.6.0) не упоминают слоги/лирику. Перед выбором
  partitura как носителя лирики надо смотреть API-доку/issues напрямую.
- **[GAP] Поддерживает ли `music21` экспорт `w:`-строк в ABC — не проверено.** Известно,
  что music21 читает ABC; про запись лирики в ABC источника нет.
- **[GAP] Скриптинг Dorico/MuseScore** я не исследовал (не хватило бюджета вызовов).
  Для отчёта: не утверждать ничего о плагинном API MuseScore 4 / Dorico Lua без проверки.
- **[GAP] Ни одного MIR-инструмента, принимающего на вход пары (время, слог), не нашлось.**
  Все найденные идут от партитуры или от текста лирики без времён.

---

## КВ7. Как писать лирический блок, чтобы генеративная модель поставила слоги туда, где их поставил референс

### Takeaway

У YuE/YuE2 лирика — это именованные секции в квадратных скобках, и **длина сегмента
привязана к бюджету токенов** (ориентир из README YuE v1: `--max_new_tokens 3000` ≈
до ~30 с на сегмент). В проекте уже есть собственные измерения по YuE2 (см.
`research_notes/YuE2 промптинг и каверы/lirika_i_partitura.md`), и они важнее внешних
источников: лирика в YuE2 **не парсится**, а конкатенируется в текст промпта между
маркерами `[Tags]` и `[Lyrics]`, то есть любой `[маркер]` работает как обобщённый
разделитель секций, а соответствие `[Verse]` ↔ `% verse` в партитуре статистически
не выполняется.

### Cited Findings

- **[DOC] Структура промпта YuE:** «The prompt consists of three parts: genre tags,
  lyrics, and ref audio». Лирика обязана быть структурирована именованными сегментами,
  имя — в квадратных скобках: «The lyrics must be structured in named segments. Each
  segment starts with a name that must be surrounded by square brackets.» —
  [YuE (mirror README)](https://huggingface.co/spaces/Davuks/OpenSUNO/blob/5d47f79cb653040eeb76581db56ed96fad846e76/ORIGINAL_README.md),
  [Replicate fofr/yue readme](https://replicate.com/fofr/yue/readme)
- **[DOC] Длина сегмента ↔ бюджет токенов:** «the length of `lyrics` segments and the
  `--max_new_tokens` value should be matched. For example, if `--max_new_tokens` is set to
  3000, the maximum duration for a segment is around 30 seconds.» —
  [YuE ORIGINAL_README (mirror)](https://huggingface.co/spaces/Davuks/OpenSUNO/blob/5d47f79cb653040eeb76581db56ed96fad846e76/ORIGINAL_README.md)
- **[DOC] Теги стиля:** набор обычно покрывает genre / instrument / mood / gender /
  timbre, порядок свободен, рекомендовано выбирать из топ-200 («although our tags have an
  open vocabulary, we have provided the top 200 most commonly used tags. It is recommended
  to select tags from this list for more stable results»). —
  [YuE README (mirror)](https://huggingface.co/spaces/Davuks/OpenSUNO/blob/5d47f79cb653040eeb76581db56ed96fad846e76/ORIGINAL_README.md)
- **[DOC] YuE2 — другая модель (3B) с теми же секционными тегами**
  `[Verse]/[Chorus]/[Bridge]/[Outro]`, стиль вводится отдельным полем, и музыкальные
  указания надо держать **вне** лирики («keep musical instructions in Style rather than in
  the lyrics»). — [ComfyUI docs: YuE2](https://docs.comfy.org/tutorials/audio/yue2/yue2)
- **[DOC, внутренний источник проекта] YuE2 не валидирует теги лирики.** Точный формат:
  `text = INSTRUCTIONS[cot] + "\n[Tags]\n" + style + "\n[Lyrics]\n" + lyrics + "\n"`;
  лирика конкатенируется как сырой текст. Соответствие `[Verse]` ↔ `% verse` в партитуре
  статистически не выполняется (измерено на 278 партитурах). —
  `YuE2 промптинг и каверы/lirika_i_partitura.md`
- **[DOC, внутренний источник проекта] Критическое предупреждение о смешении версий:**
  фигура «80 GB VRAM на полную песню» — это YuE v1 (7B+1B, arXiv 2503.08638) и к YuE2-3B
  **не относится**; у YuE2 **нет** аудио-референсного входа вообще, поэтому v1-советы про
  dual-track prompting / `--audio_prompt` не переносятся. —
  `YuE2 промптинг и каверы/opyt_soobshchestva.md`
- **[DOC] Оригинальная статья YuE v1 для контекста:** arXiv 2503.08638, «YuE: Scaling Open
  Foundation Models for Long-Form Music Generation». — [arXiv](https://arxiv.org/html/2503.08638v1)

### Inferences

- **[INFER] Главный практический вывод: раз лирика YuE2 — сырой текст, размещение слогов
  управляется НЕ лирическим блоком, а ABC-партитурой в промпте.** Внутренние заметки
  проекта показывают, что YuE2 получает ABC-транскрипцию как chain-of-thought
  (`prefix_abc`, `cot=melody/full`). Значит точное размещение слогов достигается тем,
  что в ABC стоит нужное число нот нужной длительности, а лирический блок лишь поставляет
  слоги в правильном **порядке и количестве**. Ставка на «модель угадает ритм из
  лирики» — проигрышная.
- **[INFER] Отсюда — правило один-к-одному для нашего deliverable:**
  число слоговых токенов в строке лирического блока должно **точно** равняться числу
  нот, несущих текст, в соответствующей фразе ABC (ноты-продления мелизмы в счёт не
  входят, они помечены `_` в `w:` и не получают слога). 49 фраз → 49 строк лирики →
  49 групп нот в ABC. Это ровно тот инвариант, который даёт score-informed Viterbi из
  КВ5: он гарантирует «ровно N слогов во фразе».
- **[INFER] Сегментация под бюджет токенов.** 180 с при ориентире ~30 с на сегмент
  (YuE v1) → минимум 6 секций. 49 фраз надо сгруппировать в ~6–8 `[Section]`-блоков по
  границам, где разрыв наибольший. Поскольку YuE2 не валидирует имена тегов,
  имена можно выбрать описательные (`[Scat A]`, `[Scat B]`) — но числовой бюджет для
  **YuE2-3B** из внешних источников не подтверждён, см. Gaps.
- **[INFER] Чего НЕ делать.** Не вкладывать в лирику указания вроде «(fading out)»,
  «(m)», «(p)», запятые и скобки: ComfyUI-док прямо просит держать музыкальные указания
  в поле Style, а WhisperX-опыт («non-alphanumeric characters may not receive timestamps»)
  — косвенный признак, что пунктуация в фонетических конвейерах ведёт себя плохо. Наши
  `(m)`/`(p)` должны превратиться в буквы (`am`, `ap`) ещё в лирическом блоке, а
  `(fading out)` — в динамику/длительность в ABC.
- **[INFER] Разрыв строки как сигнал фразы.** Так как лирика конкатенируется сырой,
  единственный сигнал границы фразы внутри секции — перевод строки. Поэтому
  «одна строка = одна фраза партитуры» — не просто удобство для человека, а
  единственный доступный механизм выравнивания, и его надо соблюдать строго.

### Gaps

- **[GAP] Бюджет токенов и длина сегмента именно для YuE2-3B** из внешних источников не
  подтверждены; цифра ~30 с / 3000 токенов — из README YuE **v1**. Внутренние заметки
  проекта прямо предупреждают, что v1-числа к YuE2 переносить нельзя. Для отчёта брать
  параметры из `research_notes/YuE2 промптинг и каверы/`, а не отсюда.
- **[GAP] Нет ни одной публикации/документации о том, насколько точно YuE/YuE2 соблюдает
  слоговое размещение** относительно поданной ABC-партитуры. Количественных данных
  (вроде «отклонение онсета X мс») не существует в найденных источниках.
- **[GAP] Про нелексические/скэт-слоги в лирике YuE2 источников нет вообще.** Как модель
  поведёт себя с `ba da wa ra di lai` вместо слов — неизвестно; это эмпирический
  вопрос для прогонов.

---

## Сводка: что переиспользовать как готовые числа

| Величина | Значение | Источник |
|---|---|---|
| Допуск оценки слогового онсета | ±0.05 с | [Pons/Gong/Serra 2017](https://ar5iv.labs.arxiv.org/html/1707.03544) |
| Допуск вокального онсета (более мягкий) | ±0.15 с (σ=0.075 с) | [Dzhambazov 2016](https://archives.ismir.net/ismir2016/paper/000243.pdf), со ссылкой на Molina et al. |
| Допуск оффсета слога | ±20% длительности или ±τ, что больше | [Pons 2017](https://ar5iv.labs.arxiv.org/html/1707.03544) |
| Окно / hop для ODF | 25 мс / 10 мс | [Pons 2017](https://ar5iv.labs.arxiv.org/html/1707.03544) |
| Сглаживание ODF | 5-кадровое окно Хэннинга | [Pons 2017](https://ar5iv.labs.arxiv.org/html/1707.03544) |
| Разброс ожидаемой длительности слога | σ = 0.35 × mean | [Pons 2017](https://ar5iv.labs.arxiv.org/html/1707.03544) |
| Сила правил переходa онсет→фонема | q = 0.23 | [Dzhambazov 2016](https://archives.ismir.net/ismir2016/paper/000243.pdf) |
| Оптимальный recall автоматических онсетов | 72.3% (выше — хуже) | [Dzhambazov 2016](https://archives.ismir.net/ismir2016/paper/000243.pdf) |
| Минимальная длительность фонемы в MFA | 10 мс (по умолчанию) | [MFA ARPA dict](https://mfa-models.readthedocs.io/en/latest/dictionary/English/English%20%28US%29%20ARPA%20dictionary%20v3_0_0.html) |
| Фонемный инвентарь (англ.) SingAlign | 39 ARPAbet + SP | [SingAlign](https://huggingface.co/pymaster/SingAlign) |
| Длительность шума вдоха (речь, осторожно) | 200–500 мс | [Trouvain et al.](https://www.coli.uni-saarland.de/~moebius/documents/trouvain_etal_sp2020.pdf) |
| Средняя дыхательная группа (речь, осторожно) | 1.9 с; 87% < 3.0 с | [Trouvain et al.](https://www.coli.uni-saarland.de/~moebius/documents/trouvain_etal_sp2020.pdf) |
| Порог разрыва = граница фразы | **нет опубликованного значения** | см. КВ4 Gaps |
