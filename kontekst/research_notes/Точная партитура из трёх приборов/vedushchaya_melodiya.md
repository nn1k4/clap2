# Извлечение ведущей мелодии (soprano/lead) из многоголосной a-cappella записи

Область: выделение одной монофонической линии ведущего голоса из плотной close-harmony вокальной полифонии (8 голосов, джаз, студия 1960-х), пригодной для записи в монофоническую партитуру.

## 1. Melody extraction / dominant-F0 из полифонии: что реально работает (состояние на 2026)

### Takeaway
Для «голос в полифонии» лучший документированный практический выбор — **RMVPE** (модель, обученная предсказывать F0 вокала прямо из микса, а не на выделенном стеме): она превосходит Spleeter+CREPE на +4…+9 п.п. RPA на полифонических датасетах. Все «монофонические» трекеры (CREPE, pYIN, SwiftF0, HarmoF0) по построению выдают один F0 на кадр и на хоровой фактуре не имеют никакого понятия «верхний голос»; инструменты именно для полифонической мелодии — Melodia-подобная salience, DeepSalience (Bittner), basic-pitch, multi-f0 Cuesta.

### Cited Findings
- RMVPE (INTERSPEECH 2023, Wei, Cao, Dan, Chen) предсказывает вокальный F0 **напрямую из полифонического микса**, не полагаясь на качество сепарации; код: github.com/Dream-High/RMVPE — [arXiv:2306.15412](https://arxiv.org/abs/2306.15412)
- Численные результаты RMVPE (RPA/RCA, %): MIR-1K 95.42/95.84; MIR_ST500 89.32/89.84; Cmedia 83.57/84.04. Сравнение в тех же условиях: Spleeter+CREPE 91.05/92.16, 81.61/82.36, 74.61/75.05; Spleeter+HarmoF0 88.63/88.97, 83.00/83.35, 79.08/79.64; Spleeter+pYIN 77.29/77.86, 63.85/65.01, 59.69/60.92 — [arXiv:2306.15412 (HTML v2)](https://arxiv.org/html/2306.15412v2)
- Архитектура RMVPE: вход — лог-мел 256 бинов, hop 20 мс, окно 2048, 30–8000 Гц; encoder из 5 residual-блоков, decoder из 5 residual-блоков, выход — свёртка 3×3 + BiGRU(256) + FC-sigmoid на **360 бинов по 20 центов от C1 (32.7 Гц) до B6 (1975.5 Гц)**; декодирование — локальное взвешенное среднее около пика, порог воайсинга 0.5; loss — weighted CE с весом ω=5 — [arXiv:2306.15412 (HTML v2)](https://arxiv.org/html/2306.15412v2)
- Ограничение RMVPE: на чистом монофоническом материале (MDB-stem-synth) она уступает HarmoF0 (97.11 против 97.94 RPA), т.е. её преимущество — именно устойчивость к сопровождению; качество резко падает при SNR < 10 дБ, худший случай — «pub noise» (гул толпы, т.е. много голосов одновременно) — [arXiv:2306.15412 (HTML v2)](https://arxiv.org/html/2306.15412v2)
- CREPE в оригинальной работе позиционируется как оценщик высоты для **raw monophonic audio**; поведение на полифонии в статье не исследуется — [emergentmind: CREPE](https://www.emergentmind.com/papers/1802.06182)
- «Извлечение высоты в случае полифонического аудио остаётся открытой исследовательской проблемой» (SPICE, Google) — [SPICE, arXiv:1910.11664](https://arxiv.org/pdf/1910.11664)
- Классическая salience-парадигма (Melodia / Salamon-Gómez, DeepSalience): конвейер из 5 шагов — препроцессинг, спектральное представление и фильтрация, функция pitch salience, трекинг пиков salience, решение vocal/non-vocal; базовое допущение — «главная мелодия состоит из нот с наибольшей интенсивностью», второе допущение — гладкость интервалов — [обзор, arXiv:2202.01078](https://arxiv.org/pdf/2202.01078)
- DeepSalience (Bittner) оценивает мелодию, выбирая в каждом кадре частоту с максимальной salience из выученного представления — [Deep Salience Representations for f0 Estimation in Polyphonic Music](https://www.researchgate.net/publication/318447572_Deep_Salience_Representations_for_f0_Estimation_in_Polyphonic_Music)
- basic-pitch (Spotify, ICASSP 2022) в локально установленной версии: модель `saved_models/icassp_2022/nmp.onnx`, API `predict(audio_path, onset_threshold=0.5, frame_threshold=0.3, minimum_note_length=127.7, minimum_frequency=None, maximum_frequency=None, multiple_pitch_bends=False, melodia_trick=True, midi_tempo=120)` — проверено инспекцией `basic_pitch.inference.predict` в установленном пакете (Python 3.10, ONNX-рантайм; TF/CoreML/TFLite не обязательны)
- omnizart имеет отдельный режим `vocal-contour` (frame-level F0 вокала) и `vocal` (note-level); установка требует отдельного шага `omnizart download-checkpoints`; в v0.5.0 TensorFlow поднят до 2.5.0 и исправлена ошибка «не найден чекпойнт vocal contour» — [omnizart changelog](https://data.safetycli.com/changelogs/omnizart), [omnizart GitHub](https://github.com/Music-and-Culture-Technology-Lab/omnizart)
- Новые работы 2025 г. по vocal melody extraction: Interspeech 2025 (Jing et al.) — joint network из pre-trained (masked-autoencoder/transformer) и spectrum-based модели с attention-aggregation и self-consistency training — [ISCA Archive](https://www.isca-archive.org/interspeech_2025/jing25_interspeech.pdf); Springer 2025 — temporal harmonic-graph CNN + GRU (не трансформер) — [Circuits Systems Signal Process](https://link.springer.com/article/10.1007/s00034-025-03275-7)
- SwiftF0 (2025) — быстрый монофонический оценщик; в его сравнительной таблице CREPE даёт 88.56 (cents accuracy) и 91.66 (octave accuracy), но бенчмарк монофонический — [SwiftF0, arXiv:2508.18440](https://arxiv.org/html/2508.18440v1)

### Inferences
- Для нашего кейса (8 голосов, все вокальные, близкие тембры) задача ближе не к «vocal vs accompaniment», а к «одна из N одинаковых по тембру линий». RMVPE обучена отделять **вокал от аккомпанемента**, а не верхний вокал от нижнего вокала; её «pub noise» — худший случай именно потому, что это голоса. Поэтому RMVPE стоит попробовать как замену torchcrepe, но ожидать, что она тоже может залипнуть на внутреннем голосе.
- Из перечисленных инструментов построены для полифонии: Melodia/salience, DeepSalience, basic-pitch, multi-f0 Cuesta, omnizart vocal-contour. Построены для монофонии: CREPE/torchcrepe, pYIN, SPICE, SwiftF0, HarmoF0. RMVPE — промежуточный случай (монофонический выход, но полифонический вход by design).
- 2025-й не дал прорыва именно по «верхнему голосу»: все новые работы — про vocal-vs-accompaniment, где «мелодия» = единственный солист.

### Gaps
- Не найдено ни одного бенчмарка melody extraction на a-cappella close-harmony ансамбле (джазовый вокальный октет). Все датасеты либо поп (вокал+аккомпанемент), либо SATB-хор по 1–4 певца на партию.
- Не найдено сравнительной таблицы RPA/RCA для MIREX-подобных задач за 2025–2026 гг.; какой метод «лидирует сейчас», по открытым источникам сказать нельзя.
- Нет замеров скорости/VRAM RMVPE в статье («более лёгкая модель» названа будущей работой).

## 2. Хоровой материал: есть ли метод, который отслеживает именно сопрано

### Takeaway
Да, существует целое направление (Cuesta, Chandna, Petermann, Gómez, UPF/MTG) — multi-f0 + voice assignment и SATB source separation, с открытым кодом и предобученными моделями. Но все эти модели жёстко рассчитаны на **четыре партии (SATB) по одному певцу на партию**, и их главная документированная ошибка — именно сползание с верхнего голоса на нижний: «confusion happens from the higher pitch voice to the lower one», RPA путаницы soprano→alto до 58%.

### Cited Findings
- Cuesta et al. предлагают фреймворк, который «обнаруживает несколько одновременных высот в полифонической вокальной музыке и приписывает каждую обнаруженную высоту конкретному типу голоса (SATB)», с state-of-the-art результатами на хоралах Баха и барбершоп-квартетах — [A Framework for Multi-f0 Modeling in SATB Choir Recordings, arXiv:1904.05086](https://arxiv.org/pdf/1904.05086)
- Multi-f0 CNN (ISMIR 2020, Cuesta, McFee, Gómez): вход — HCQT **и фазовые дифференциалы**, выход — pitch salience map, затем peak-picking + порог; лучшая модель превосходит предыдущий SOTA для того же жанра при разрешении 100 и 20 центов. Код: [github.com/helenacuesta/multif0-estimation-vocals](https://github.com/helenacuesta/multif0-estimation-vocals) — [ISMIR 2020 paper](https://archives.ismir.net/ismir2020/paper/000254.pdf)
- Среда multif0: Keras + TensorFlow, Python 3.6, requirements содержит `tensorflow-gpu==1.15.4`; часть кода адаптирована из `rabitt/ismir2017-deepsalience`; некоторые из использованных датасетов недоступны публично — [github.com/helenacuesta/multif0-estimation-vocals](https://github.com/helenacuesta/multif0-estimation-vocals)
- VoasCNN / VoasCLSTM (TISMIR 2022, «Voice Assignment in Vocal Quartets»): двухступенчатый конвейер — сначала multi-F0 (модель Late/Deep), потом voice assignment; вход VA-модели — **pitch salience P, 360 бинов по 20 центов, 6 октав от 32.7 Гц, hop 11 мс**, патчи 360×128 (~1.5 с); выход — четыре salience-карты по голосам; постобработка — максимум salience на кадр + порог на голос. Обучение: cross-entropy, Adam lr=0.005, 100 эпох, early stopping patience 20 — [TISMIR 10.5334/tismir.121](https://transactions.ismir.net/articles/10.5334/tismir.121)
- F-score сопрано: Cantoría — C-VoasCNN 0.77, D-VoasCNN 0.73; Barbershop Quartets — Late/Deep + C-VoasCNN 0.75, + D-VoasCNN 0.76, + D-VoasCLSTM 0.65, + HMM 0.68, VOCAL4-VA 0.42 — [TISMIR 10.5334/tismir.121](https://transactions.ismir.net/articles/10.5334/tismir.121)
- Документированные режимы отказа VA-моделей: сильнее всего путаются alto и tenor (перекрывающиеся диапазоны), сопрано и бас надёжнее; в выходе alto появляются «паразитные» пики сопрано; на реальных записях качество падает относительно синтетики; **унисоны из входа отбрасываются**; сеть может приписать один бин нескольким голосам; постобработка **не обеспечивает временной непрерывности** (авторы предлагают Viterbi как будущую работу); в пьесе с басовым соло VoasCNN отправил соло в чужие голоса (VFA 52% и 49% в теноре и альте) — [TISMIR 10.5334/tismir.121](https://transactions.ismir.net/articles/10.5334/tismir.121)
- Код и предобученные модели VA: [github.com/helenacuesta/voas-vocal-quartets](https://github.com/helenacuesta/voas-vocal-quartets) — модели `voas_cnn` и `voas_clstm`; скрипт `predict_on_salience.py` с флагами `--model`, `--saliencefile` (`.npy`), `--saliencefolder`, `--outputpath`. **Модели не принимают аудио**: salience нужно предварительно получить моделью Late/Deep из `multif0-estimation-polyvocals`. Автор помечает репозиторий как «work in progress», не все скрипты выложены/актуальны; модели предполагают ровно четыре вокальных источника — [github.com/helenacuesta/voas-vocal-quartets](https://github.com/helenacuesta/voas-vocal-quartets)
- SATB-сепарация (Petermann, Chandna, Cuesta, Bonada, Gómez, ISMIR 2020): U-Net, обусловленная контуром F0 каждой партии (FiLM), превосходит domain-agnostic архитектуры; аудиопримеры: darius522.github.io/satb-source-separation-results — [arXiv:2008.07645](https://arxiv.org/abs/2008.07645)
- Frontiers 2022 (Chandna, Cuesta, Petermann, Gómez), per-voice SDR на ECD (дБ), сопрано/альт/тенор/бас: Wave-U-Net −4.45/8.50/−12.81/4.61; U-Net 2.06/10.40/−4.79/7.60; Open-Unmix −0.14/10.82/−7.09/8.02; Conv-TasNet −7.14/−0.57/−16.45/3.70 — т.е. сопрано для U-Net и Open-Unmix — одна из слабейших партий — [Frontiers in Signal Processing 2022](https://www.frontiersin.org/journals/signal-processing/articles/10.3389/frsip.2022.808594/full)
- Cross-section оценка в той же работе: путаница alto↔tenor до RPA 56% и **soprano↔alto до 58%**, причём «ошибки идут от более высокого голоса к более низкому, т.е. алгоритм склонен извлекать альт, когда целью было сопрано»; все путаницы выше 40% RPA пришли на ECD (хоровой случай, несколько певцов на партию), а не на CSD — [Frontiers in Signal Processing 2022](https://www.frontiersin.org/journals/signal-processing/articles/10.3389/frsip.2022.808594/full)
- Оценка монофонических F0-оценщиков на ground-truth unison-миксах (одна партия, несколько певцов): pYIN RPA 76.8% (±18.3), OA 68.7% (±16.9); CREPE RPA 70.0% (±18.3), OA 71.7% (±14.7). Авторы выбрали CREPE из-за более высокой OA (учитывает воайсинг) и **ставили порог воайсинга 0.7** — [Frontiers in Signal Processing 2022](https://www.frontiersin.org/journals/signal-processing/articles/10.3389/frsip.2022.808594/full)
- Датасеты: Choral Singing Dataset ~7 мин, 3 песни, 16 певцов (4 на партию), zenodo.org/record/1286485; Dagstuhl ChoirSet ~55 мин, 2 песни + упражнения, 13 певцов, zenodo.org/record/3897181; ESMUC Choir Dataset ~20–21 мин, 3 песни, 12 певцов, zenodo.org/record/5848989; Bach Chorales Dataset ~58 мин, 26 песен, по одному певцу на партию (коммерческий, недоступен публично); Cantoría 11 песен ~36 мин, zenodo.org/record/5878677 — [Frontiers in Signal Processing 2022](https://www.frontiersin.org/journals/signal-processing/articles/10.3389/frsip.2022.808594/full)
- Dagstuhl ChoirSet: близкие микрофоны (в т.ч. гортанные/throat mics) и F0-траектории заявлены как база для исследований по (informed) source separation; F0-значения в датасете получены **автоматически**, и у одного микрофона F0-траектория страдает путаницей с басом, хотя поёт тенор — [TISMIR: Dagstuhl ChoirSet](https://transactions.ismir.net/articles/10.5334/tismir.48)
- Синтетический тренировочный набор для VA — Synth-salience Choral Set (SSCS): 5 381 SATB-партитура из CPDL (public domain), сплит 4 036/807/538; zenodo record 6534429 — [TISMIR 10.5334/tismir.121](https://transactions.ismir.net/articles/10.5334/tismir.121)
- Полностью дифференцируемая модель, объединяющая multi-F0 и voice assignment в один блок — [arXiv:2401.16837](https://arxiv.org/pdf/2401.16837)
- Коммерческий/веб-сервис «SATB Choir Separator» (musicraft.ai) существует, но это внешний сервис, не локальный инструмент — [musicraft.ai](https://www.musicraft.ai/features/stem-splitter/satb-choir)
- Прецедент применения модели Cuesta et al. (2020) к большому корпусу: датасет CANTO-JRP содержит «Multif0 extractions», полученные этой моделью на аудиофайлах Josquin Research Project — [Zenodo 15352071](https://zenodo.org/records/15352071)

### Inferences
- Самое прямое попадание в нашу задачу — **Late/Deep multif0 → VoasCNN**: он даёт четыре трека с привязкой к голосу, и трек «soprano» можно брать как ведущую линию. Но наш материал — 8 голосов с быстрым скэтом, т.е. вне обучающего распределения (4 партии, нотный хоровой стиль, унисоны выброшены); F-score сопрано 0.73–0.77 получен на чистых квартетах, значит на нашем материале он будет заметно ниже.
- Практический вывод по рискам: системы, обученные на хоре, систематически смещаются **вниз** от целевого голоса (soprano→alto до 58% RPA путаницы). Это ровно тот симптом, который измерен у нас: медианный tracked pitch MIDI 66 вместо сопрано. То есть наблюдаемая ошибка — не баг конкретно torchcrepe, а известный систематический эффект на хоровой фактуре.
- Альтернативная и, по совокупности источников, более надёжная стратегия для 8 голосов: не пытаться получить сопрано из модели, обученной на SATB-квартетах, а получить **multi-f0 salience** (Cuesta Late/Deep или DeepSalience) и брать **верхнюю по частоте непрерывную дорожку** собственным трекером — определение «highest voice» формализовано в литературе по оценке транскрипции (см. раздел 3).
- Среда multif0-репозитория (TF 1.15 GPU, Py3.6) несовместима с Python 3.10 напрямую; на RX 580 без CUDA всё равно будет CPU-инференс, поэтому практичнее отдельный conda-env с CPU-сборкой TF либо порт веса→ONNX. Это инженерный риск, который надо заложить.

### Gaps
- Не найдено открытого репозитория с кодом/весами самой SATB-separation модели (F0-conditioned U-Net) Petermann/Chandna; в Frontiers-статье указаны только ссылки на датасеты и страница аудиопримеров.
- Нет ни одной работы по ансамблям **больше четырёх партий** и по джазовой close-harmony фактуре; все SATB-модели выдают ровно 4 выхода.
- Нет чисел по сопрано конкретно на Dagstuhl ChoirSet.
- Нет информации о CPU-инференсе/времени работы voas-моделей (в README не указано).

## 3. Монофонический трекер (CREPE) на хоре: что именно ломается и как сместить его к верхнему голосу

### Takeaway
Прямого измерения «CREPE на полифонии» в литературе нет, но есть все составляющие: CREPE определён для монофонии, на unison-стеме (один голос, несколько певцов) он даёт лишь RPA 70% / OA 71.7%, а на хоровой фактуре сам класс методов систематически уходит с верхнего голоса на нижний. Практические рычаги смещения к сопрано — жёсткие `fmin/fmax`, предфильтрация, порог периодичности 0.7 и гистерезис, которые уже есть в установленном torchcrepe.

### Cited Findings
- Даже на идеальном unison-сигнале (одна партия, несколько певцов, ground truth) CREPE даёт RPA 70.0% / OA 71.7%, pYIN — RPA 76.8% / OA 68.7%; авторы использовали **порог воайсинга CREPE = 0.7** — [Frontiers in Signal Processing 2022](https://www.frontiersin.org/journals/signal-processing/articles/10.3389/frsip.2022.808594/full)
- Та же работа предлагает «аппроксимацию воспринимаемого F0 unison-сигнала» — т.е. у унисона нескольких певцов нет одного «правильного» F0, его приходится определять отдельно — [Frontiers in Signal Processing 2022](https://www.frontiersin.org/journals/signal-processing/articles/10.3389/frsip.2022.808594/full)
- Октавные ошибки — известная слабость F0-трекеров: «традиционные методы склонны к октавным ошибкам, поскольку пики ACF повторяются на разных лагах»; «octave confusion» = верный pitch class в неверной октаве — [SPICE, arXiv:1910.11664](https://arxiv.org/pdf/1910.11664)
- Raw chroma accuracy определяется как raw pitch accuracy с игнорированием октавных ошибок — то есть разрыв RPA/RCA прямо измеряет долю октавных сбоев — [arXiv:2306.15412 (HTML v2)](https://arxiv.org/html/2306.15412v2)
- В существующих конвейерах «монофоническую модель вроде CREPE применяют к полифонической музыке»; авторы RMVPE признали это проблемой и **переобучили CREPE на миксах**, чтобы её обойти — [arXiv:2306.15412 (HTML v2)](https://arxiv.org/html/2306.15412v2)
- torchcrepe (установленная версия) API: `predict(audio, sample_rate, hop_length=None, fmin=50.0, fmax=2006.0, model='full', decoder=viterbi, return_harmonicity=False, return_periodicity=False, batch_size=None, device='cpu', pad=True)`; константы `CENTS_PER_BIN=20`, `PITCH_BINS=360`, `SAMPLE_RATE=16000`, `WINDOW_SIZE=1024`, `MAX_FMAX=2006.0`. Доступные декодеры: `argmax`, `weighted_argmax`, `viterbi`; пороги: `threshold.At`, `threshold.Hysteresis`, `threshold.Silence`; фильтры: `filter.median`, `filter.mean` и их nan-варианты — проверено инспекцией установленного пакета
- `torchcrepe.threshold.Hysteresis` (исходник установленного пакета): параметры по умолчанию `lower_bound=.19, upper_bound=.31, width=.2, stds=1.7`; работает в log2-пространстве, **нормализует (whitening) контур по среднему и std, строит параболический порог `width*p² − width*stds²`, т.е. требует тем большей уверенности, чем дальше высота от среднего**, и затем «растит» воайсед-регион, помечая его unvoiced, если нигде внутри периодичность не превысила `upper_bound` — проверено чтением исходника
- Melodia-подобные salience-методы включают явный шаг «spectral representation and filtering» перед построением salience — т.е. предфильтрация является штатной частью конвейера, а не хаком — [обзор, arXiv:2202.01078](https://arxiv.org/pdf/2202.01078)
- basic-pitch имеет штатные параметры `minimum_frequency` / `maximum_frequency` в `predict()` и в `model_output_to_notes(min_freq=..., max_freq=...)` — проверено инспекцией установленного пакета

### Inferences
- Механика наблюдаемого провала у нас складывается из трёх независимых причин: (а) CREPE выбирает **один** максимум salience на кадр, а в close-harmony аккорде максимум почти всегда у самого громкого/самого «энергичного» голоса — а у 8-голосного скэта это внутренние голоса, не сопрано; (б) `fmin=50` по умолчанию допускает весь хоровой диапазон, так что переход на внутренний голос не стоит модели ничего; (в) Viterbi-декодирование **награждает непрерывность**, поэтому, один раз залипнув на внутреннем голосе, трек склонен там остаться — это объясняет и устойчиво низкую медиану (MIDI 66), и «50–57% совпадения интервалов» (трек то на сопрано, то на альте, интервалы рвутся на переходах).
- `Hysteresis` с whitening особенно вредна в нашем случае: она **штрафует отклонения от среднего контура**. Если среднее съехало на внутренний голос, подлинные высокие ноты сопрано окажутся «далеко от среднего» и будут выброшены. Для задачи «взять верхний голос» её лучше не применять либо применять после жёсткого частотного ограничения.
- Рекомендуемые рычаги смещения к сопрано (все доступны в установленном стеке, но ни один не измерен в литературе на нашем материале — это инженерные гипотезы, требующие собственной проверки):
  1. Жёсткий диапазон: `fmin` на нижнюю границу сопрано, а не на 50 Гц. Для женского сопрано в джазовом октете разумная нижняя граница ~G4/A4 (392–440 Гц), верхняя — 1000–1200 Гц. Это физически запрещает трекеру уйти на альт/тенор.
  2. Предфильтрация: high-pass/high-shelf перед трекером, чтобы поднять относительную энергию верхнего голоса (аналог шага «spectral filtering» в salience-конвейерах).
  3. Порог периодичности 0.7 (как в Frontiers-работе), а не дефолтные ~0.2: лучше получить разрывы, чем уверенно неверную линию. Разрывы потом закрываются при сегментации/сверке с партитурой.
  4. `decoder=weighted_argmax` или `argmax` вместо `viterbi` на диагностическом прогоне: это покажет, «мерцает» ли сопрано как второй по salience кандидат. Viterbi маскирует такое мерцание, закрепляя одну неверную линию.
  5. `filter.median` по контуру (а не гистерезис) для подавления одиночных выбросов.
- Критическая диагностика, которую стоит сделать до выбора инструмента: прогнать torchcrepe двумя узкими окнами (`fmin/fmax` сопрано vs `fmin/fmax` альта) и сравнить средние периодичности. Если в «окне сопрано» периодичность низкая, значит сопрано в демикс-стеме действительно слабо представлено, и проблема не в трекере, а в источнике — тогда нужен multi-f0/salience, а не настройка CREPE.
- Разрыв RPA−RCA в опубликованных таблицах (например, CREPE 91.05 против 92.16 на MIR-1K) — всего ~1 п.п., т.е. октавные ошибки у CREPE на поп-вокале редки. У нас расхождение с партитурой 43–50%, что намного больше октавного эффекта: значит основная причина не октавные скачки, а **выбор не того голоса**.

### Gaps
- Прямого опубликованного измерения «CREPE на полифоническом/хоровом миксе: доля октавных ошибок и доля кадров, где выбран не верхний голос» я не нашёл. Это признанный пробел: искать нужно было бы покадровую оценку на MedleyDB/MIR-1K-with-accompaniment.
- Не найдено ни одной работы или issue, где документирован приём «смещение CREPE к верхнему голосу через fmin/high-pass/веса гармонической salience». Все четыре рычага выше — обоснованные, но непроверенные приёмы.
- Не найдено issue в репозиториях torchcrepe/CREPE конкретно про хоровой вход.

## 4. Сегментация нот: из непрерывного F0 в дискретные ноты (алгоритмы и параметры)

### Takeaway
Эталонный и полностью документированный алгоритм — note-транскрипция pYIN в Tony (Mauch et al., TENOR 2015): HMM с тремя состояниями на ноту (attack/stable/silent) **без квантования в полутона**, с явными вероятностями самоперехода, ограничением скачка 13 полутонов, плюс две постобработки — amplitude-based onset detection и minimum-duration pruning на 0.1 с. Именно non-квантованность + self-transition 0.99 у «stable» и есть механизм, который удерживает вибрато внутри одной ноты.

### Cited Findings
- Tony использует pYIN для первичных F0-оценок, затем HMM для нотного квантования; HMM «не квантует высоты в полутона, а допускает более тонкий анализ» — [Mauch et al., TENOR 2015 (Tony)](http://www.justinsalamon.com/uploads/4/3/9/4/4394963/mauch_tony_tenor_2015.pdf)
- Каждая нота — **3-состояный left-to-right HMM: Attack, Stable, Silent**; вероятности самоперехода 0.9, 0.99 и 0.9999 соответственно, «чтобы обеспечить непрерывность»; внутри ноты единственная альтернатива самопереходу — переход в следующее состояние; Silent-состояние допускает переходы в Attack-состояния многих других нот — [Mauch et al., TENOR 2015 (Tony)](http://www.justinsalamon.com/uploads/4/3/9/4/4394963/mauch_tony_tenor_2015.pdf)
- Эмиссия: не-silent состояние, излучающее кадр с высотой q, моделируется гауссианой с центром в высоте ноты; дисперсия зависит от состояния — у attack-состояний она **больше**, поскольку переходы между нотами сильнее варьируют по высоте, чем основная (stable) часть; параметр τ = 0.1; вероятность unvoiced-состояний задаётся отдельно — [Mauch et al., TENOR 2015 (Tony)](http://www.justinsalamon.com/uploads/4/3/9/4/4394963/mauch_tony_tenor_2015.pdf)
- Ограничение модели переходов: «максимальная разница высот между двумя последовательными нотами — 13 полутонов» — [Mauch et al., TENOR 2015 (Tony)](http://www.justinsalamon.com/uploads/4/3/9/4/4394963/mauch_tony_tenor_2015.pdf)
- Постобработка 1 — onset detection по амплитуде: «помогает разделять последовательные ноты одинаковой высоты» (на этом шаге вводятся новые ноты); постобработка 2 — minimum duration pruning: «просто отбрасывает ноты короче порога» — [Mauch et al., TENOR 2015 (Tony)](http://www.justinsalamon.com/uploads/4/3/9/4/4394963/mauch_tony_tenor_2015.pdf)
- Численный эффект постобработки: minimum-duration pruning сам по себе существенного улучшения не даёт; комбинация onset detection + minimum duration pruning даёт COnPOff F до 0.50; результаты показаны для pruning на **0.1 с**; без постобработки pYIN note transcription немного хуже лучшего из сравниваемых алгоритмов (melotranscript) — [Mauch et al., TENOR 2015 (Tony)](http://www.justinsalamon.com/uploads/4/3/9/4/4394963/mauch_tony_tenor_2015.pdf)
- Метрики: COnPOff (верные onset ±5 мс, высота и длительность) — самая строгая; COnP (onset+pitch) и COn (onset) — ослабленные — [Mauch et al., TENOR 2015 (Tony)](http://www.justinsalamon.com/uploads/4/3/9/4/4394963/mauch_tony_tenor_2015.pdf)
- Ручная коррекция высоты в Tony опирается на **медиану подлежащего pitch track** на выделенном интервале; для более сложной коррекции есть взвешивание гауссианой — [Mauch et al., TENOR 2015 (Tony)](http://www.justinsalamon.com/uploads/4/3/9/4/4394963/mauch_tony_tenor_2015.pdf)
- В статье отдельно упоминаются «violin vibrato experiments» (данные выложены автором), т.е. поведение алгоритма на вибрато проверялось специально — [Mauch et al., TENOR 2015 (Tony)](http://www.justinsalamon.com/uploads/4/3/9/4/4394963/mauch_tony_tenor_2015.pdf)
- Реимплементация того же конвейера формулирует правила явно: «вибрато и скуп (подъезд) в ноту остаются **внутри** неё», а «повторённая высота начинает новую ноту, когда уровень меняется на заданное отношение» — [@audio/pitch-pyin](https://store.boilerplate.com/product/npm/@audio/pitch-pyin)
- Открытые реализации: Tony (C++/Qt) — [github.com/sonic-visualiser/tony](https://github.com/sonic-visualiser/tony); Python-порт pYIN с note-транскрипцией — [github.com/georgid/pypYIN](https://github.com/georgid/pypYIN)
- Отдельная работа по калибровке двухсостояночного pitch-wise HMM для сегментации нот в системах AMT — [arXiv:1704.08729](https://arxiv.org/pdf/1704.08729)
- Классическая работа по сегментации pitch-треков в ноты именно для melody detection в полифонии: Paiva et al., «From Pitches to Notes: Creation and Segmentation of Pitch Tracks for Melody Detection in Polyphonic Audio» — [ResearchGate](https://www.researchgate.net/publication/248906447_From_Pitches_to_Notes_Creation_and_Segmentation_of_Pitch_Tracks_for_Melody_Detection_in_Polyphonic_Audio)
- basic-pitch: дефолты установленного пакета — `onset_threshold=0.5` («минимальная амплитуда onset-активации, при которой onset считается реальным»), `frame_threshold=0.3`, `minimum_note_length=127.7` мс; внутренний `model_output_to_notes(..., min_note_len=11, infer_onsets=True, include_pitch_bends=True, multiple_pitch_bends=False, melodia_trick=True)`; `output_to_notes_polyphonic(..., energy_tol=11)`; `get_infered_onsets(onsets, frames, n_diff=2)` — проверено инспекцией установленного пакета; описание порога и формулы «127.7 мс / 11.61 мс на кадр = 11 кадров, ноты с числом кадров ≤ этого отбрасываются» подтверждается обсуждениями в репозитории — [spotify/basic-pitch-ts issue #10](https://github.com/spotify/basic-pitch-ts/issues/10)
- В basic-pitch вибрато выражается в выходе contour как серия pitch-bend значений (т.е. нота не дробится, а получает бенды) — [DEV Community](https://dev.to/linmingren/i-built-an-audio-to-midi-converter-that-runs-on-your-laptop-using-spotifys-ai-1cka)
- aubionotes предоставляет CLI-параметры сегментации (onset/pitch методы, пороги, silence threshold) как альтернативный простой инструмент — [aubionotes(1)](https://man.archlinux.org/man/aubionotes.1.en)

### Inferences
- Рецепт «как не разрезать одну ноту с вибрато на несколько» по совокупности источников: (1) не квантовать F0 в полутона до HMM; (2) держать высокую вероятность самоперехода в stable-состоянии (0.99 у Tony); (3) позволять attack-состоянию большую дисперсию, чтобы подъезды/портаменто поглощались началом ноты, а не порождали новую; (4) требовать для **нового** onset не только изменения высоты, но и амплитудного свидетельства (onset detection) — вибрато амплитудного onset не даёт; (5) minimum duration pruning ≥0.1 с добивает остаточные осколки. Период вибрато у певцов обычно 5–7 Гц, т.е. ~150–200 мс, поэтому pruning на 100 мс сам по себе от вибрато не спасает — он работает только в паре с (1)–(4). Это прямо соответствует наблюдению Tony, что pruning в одиночку почти не улучшает результат, а в связке с onset detection даёт COnPOff до 0.50.
- Для джазовой фразировки (ноты смещены с доли, портаменто) ограничение «не более 13 полутонов между соседними нотами» безопасно: в мелодии Баха таких скачков нет.
- Для нашей задачи basic-pitch как сегментатор выгоден тем, что `minimum_frequency`/`maximum_frequency` позволяют обрезать по диапазону сопрано на этапе декодирования нот, а `melodia_trick` достраивает контуры; но он выдаёт полифонию, поэтому нужен собственный шаг «взять верхнюю ноту».

### Gaps
- Конкретных чисел из «violin vibrato experiments» Tony в тексте статьи извлечь не удалось (раздел упомянут, результаты в полученном тексте отсутствуют).
- Не найдено опубликованных рекомендованных значений порога amplitude-onset и дисперсий гауссиан эмиссии в pYIN-note (в статье названы только структура, τ=0.1 и вероятности самоперехода).
- Нет работ, где параметры сегментации калиброваны именно под джазовую вокальную фразировку с сильным rubato.

## 5. Multi-f0 с назначением голосов: инструменты, дающие несколько одновременных F0-треков

### Takeaway
Практически доступны три варианта: Cuesta Late/Deep multi-f0 (+ VoasCNN/VoasCLSTM для привязки к SATB), DeepSalience (Bittner) как salience-представление общего назначения, и basic-pitch как полифонический нотный транскрайбер. Только линия Cuesta даёт явное назначение «это сопрано»; остальные дают набор высот, из которого верхнюю линию нужно выделять самому.

### Cited Findings
- Конвейер Cuesta: HCQT + фазовые дифференциалы → CNN → pitch salience map → peak-picking + порог = множественные F0 — [ISMIR 2020](https://archives.ismir.net/ismir2020/paper/000254.pdf); код — [github.com/helenacuesta/multif0-estimation-vocals](https://github.com/helenacuesta/multif0-estimation-vocals)
- VoasCNN/VoasCLSTM превращают входной микс (через salience) в **четыре контура высоты**, по одному на голос — [TISMIR 10.5334/tismir.121](https://transactions.ismir.net/articles/10.5334/tismir.121)
- Ранний альтернативный подход (McLeod et al.): акустическая модель на факторизации лог-частотной спектрограммы для multi-F0 + музыкальная языковая модель на HMM для назначения голосов — [TISMIR 10.5334/tismir.121](https://transactions.ismir.net/articles/10.5334/tismir.121)
- Cuesta et al. также моделируют **дисперсию высот внутри каждой хоровой партии** (несколько певцов на партию не дают одного F0), комбинируя DL-оценщик multi-F0 с традиционным DSP — [arXiv:1904.05086](https://arxiv.org/pdf/1904.05086)
- Код VA и предобученные модели + сплиты данных: [github.com/helenacuesta/voas-vocal-quartets](https://github.com/helenacuesta/voas-vocal-quartets); SSCS — [Zenodo 6534429](https://zenodo.org/records/6534429)-эквивалент (record 6534429), Cantoría — record 5851069 — [TISMIR 10.5334/tismir.121](https://transactions.ismir.net/articles/10.5334/tismir.121)
- Формальное определение «верхнего голоса» для оценки транскрипции: «множество нот, которые в какой-то момент времени являются самой высоко звучащей нотой», с **минимальной длительностью**, чтобы короткие арпеджированные ноты не попадали в верхний голос; симметрично определяется нижний голос — [arXiv:2004.07171](https://arxiv.org/pdf/2004.07171)
- Унисоны в входе VA-моделей отбрасываются; сеть может приписать один частотный бин нескольким голосам; постобработка не навязывает временную непрерывность — [TISMIR 10.5334/tismir.121](https://transactions.ismir.net/articles/10.5334/tismir.121)
- DeepSalience: выбор частоты с максимальной salience в каждом кадре как способ получить мелодию из выученного salience-представления — [Deep Salience Representations](https://www.researchgate.net/publication/318447572_Deep_Salience_Representations_for_f0_Estimation_in_Polyphonic_Music)

### Inferences
- Для 8 голосов практичная схема: salience-карта (Cuesta Late/Deep либо DeepSalience) → в каждом кадре взять **не максимум, а самый высокий пик выше порога salience** → трекинг верхней линии с ограничением на непрерывность (Viterbi по log-f0 с штрафом за скачок, аналог ограничения Tony в 13 полутонов). Это переводит задачу из «найди громчайший голос» в «найди верхний голос», что и есть музыкальное определение lead в close-harmony аранжировке.
- Определение «highest voice» с минимальной длительностью из arXiv:2004.07171 напрямую полезно как правило отбора: короткие высокие всплески скэта под сопрано не должны перехватывать линию — т.е. при выборе верхнего пика требовать, чтобы он держался не менее ~100–150 мс.
- Отсутствие навязанной временной непрерывности в VoasCNN — это как раз то, что надо дополнить своим Viterbi/медианным сглаживанием; авторы сами называют Viterbi будущей работой.

### Gaps
- Не найдено готового pip-пакета, который «из wav даёт N F0-треков с назначением голосов» одной командой; линия Cuesta требует сборки двух репозиториев и ручной генерации salience-файлов `.npy`.
- Нет данных о работе этих моделей при >4 одновременных голосах.

## 6. Score-informed: использование известной мелодии (Бах) для направления/коррекции извлечённой линии

### Takeaway
Прямого инструмента «score-informed melody extraction для орнаментированного исполнения» в открытых источниках не нашлось; но есть зрелое направление score-to-audio alignment, и именно орнаменты названы в литературе главной причиной локальных рассогласований — что делает «мягкую» схему (партитура как приор, а не как жёсткий шаблон) обязательной.

### Cited Findings
- Орнаментальные ноты часто **не представлены в партитуре**, и такие отклонения «обычно ведут к локальным рассогласованиям между MIDI-событиями и аудиозаписью» — [Driedger, Score-Informed Audio Decomposition and Applications (ACM)](https://dl.acm.org/doi/pdf/10.1145/2502081.2502143)
- Метод выравнивания, устойчивый к асинхронности мелодии и аккомпанемента: голоса трактуются как **отдельные таймлайны** в многомерном варианте DTW — [Siying Wang, PhD thesis, QMUL](https://www.eecs.qmul.ac.uk/~simond/phd/SiyingWang-PhD-Thesis.pdf)
- Уточнение выравнивания до уровня нот (onsets/offsets) в сложных оркестровых миксах — [ISMIR 2014](https://archives.ismir.net/ismir2014/paper/000281.pdf)
- Современная работа (2026) по точному audio-to-score alignment использует динамические оценки периода доли и score-informed попитчевую обработку onset'ов и спектра — [arXiv:2605.20014](https://arxiv.org/pdf/2605.20014)
- Score-informed source separation: улучшение separation за счёт партитуры — [ISMIR 2015](https://archives.ismir.net/ismir2015/paper/000099.pdf); обобщение synthetic-to-real в классике — [arXiv:2503.07352](https://arxiv.org/pdf/2503.07352)
- Коррекция вокала через canonical time warping (выравнивание исполнения с референсом при разной длительности/темпе) — [arXiv:1711.08600](https://arxiv.org/pdf/1711.08600)
- Обзор методов score following и audio alignment — [arXiv:2205.03247](https://arxiv.org/pdf/2205.03247)
- Петерманн и др. показали, что U-Net, **обусловленная контуром F0 каждой партии**, превосходит domain-agnostic архитектуры на SATB — т.е. знание целевого контура реально повышает качество выделения голоса — [arXiv:2008.07645](https://arxiv.org/abs/2008.07645)
- Dagstuhl ChoirSet прямо позиционирует доступные партитуры и F0-траектории как базу для **informed** source separation — [TISMIR: Dagstuhl ChoirSet](https://transactions.ismir.net/articles/10.5334/tismir.48)

### Inferences
- Самая сильная и при этом реализуемая локально идея, вытекающая из источников: использовать баховскую мелодию **не как шаблон для DTW-подгонки**, а как частотный приор. Конкретно — построить из партитуры огибающую допустимого диапазона (с широким допуском, скажем ±6–7 полутонов вокруг ожидаемой ноты после грубого выравнивания темпа) и подать её как динамические `fmin/fmax` или как бонус в Viterbi-штрафах. Это прямой аналог F0-conditioned U-Net, но дешёвый.
- Жёсткий DTW «аудио против нот Баха» для нашего случая противопоказан: джазовая фразировка со смещением с доли и орнаментами — ровно тот класс отклонений, который в литературе назван причиной локальных рассогласований; а мульти-таймлайновый DTW (Wang) нужен именно потому, что ведущий голос и подкладка расходятся во времени.
- Валидировать результат стоит метрикой, устойчивой к орнаментам: доля совпавших **интервалов** после удаления нот короче порога (т.е. сравнение «скелета» мелодии, а не каждой ноты). Текущая оценка 50–57% по интервалам получена, вероятно, без такой фильтрации, и часть расхождений может быть орнаментикой, а не ошибкой трекинга — это стоит разделить перед тем, как менять инструмент.

### Gaps
- Не найдено ни одного готового инструмента/репозитория «score-informed melody extraction», который принимал бы MusicXML/MIDI-референс и аудио и выдавал бы исправленный F0-контур. Направление представлено только статьями по alignment и по score-informed separation.
- Не найдено работ по score-informed извлечению в условиях **джазовой переинтонировки** классической темы (смещение с доли, замены нот) — это сочетание в литературе не представлено.

## Сводная практическая таблица инструментов (по состоянию источников)

| Инструмент | Полифонический вход? | Выход | Лицензия/установка | Локально на CPU/RX580 | Главный риск на нашем материале |
|---|---|---|---|---|---|
| torchcrepe (CREPE) | нет (монофонический by design) | один F0 + periodicity | pip, уже стоит | да, CPU; CUDA не требуется | выбирает громчайший, а не верхний голос |
| pYIN (librosa.pyin) | нет | один F0 + voicing | уже стоит (librosa) | да | на unison RPA 76.8%, на миксе хуже CREPE |
| RMVPE | да (обучена на миксах) | один F0 вокала | github Dream-High/RMVPE, PyTorch | PyTorch CPU — да; Vulkan/ROCm не гарантирован | обучена «вокал vs аккомпанемент», не «верхний vs нижний вокал» |
| basic-pitch | да | полифонические ноты + бенды | pip, уже стоит, ONNX | да, CPU | нужен свой шаг «взять верхнюю линию» |
| Melodia/DeepSalience | да | salience map / мелодия | DeepSalience — старый TF-стек | CPU возможен, стек устаревший | берёт максимум salience = внутренний голос |
| Cuesta multif0 + VoasCNN | да | 4 F0-трека с метками SATB | 2 репозитория, TF 1.15/Keras, Py3.6 | только CPU; требует отдельного env | рассчитан на 4 партии; soprano→alto путаница до 58% |
| omnizart vocal-contour | да | frame-level F0 вокала | pip + download-checkpoints, TF 2.5 | CPU да | та же логика «один солист» |
| SPICE | нет | один F0 (self-supervised) | TF Hub | CPU да | монофонический |
| Tony / pypYIN | нет | ноты (HMM-сегментация) | GUI / Python-порт | да | только сегментация, не выбор голоса |

**Про CUDA:** ни один из перечисленных инструментов не требует CUDA обязательно — все имеют CPU-путь (torchcrepe `device='cpu'`, basic-pitch на ONNX Runtime, TF-CPU для omnizart/Cuesta). Проблема не в CUDA, а в том, что репозитории Cuesta пинят `tensorflow-gpu==1.15.4` и Python 3.6, что несовместимо с Python 3.10 — потребуется отдельный conda-env или конвертация весов.
