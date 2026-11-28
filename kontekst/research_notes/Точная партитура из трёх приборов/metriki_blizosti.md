# Объективные метрики близости дубля к референсной записи (ранжирование без прослушивания)

Контекст задачи: референс — 180 с a cappella (Swingle Singers, Bach Largo BWV 1056, скэт без слов);
кандидаты — 180-секундные генерации YuE2 по партитуре и скэт-блоку. Тембр близок по построению,
ранжировать надо по **мелодической и фразировочной верности**. Железо: CPU / RX 580 (без CUDA), Python 3.10.

**Что реально установлено в WSL-окружении (проверено запуском `python3 -c "import ..."` 01.11.2026):**
librosa 0.11.0, mir_eval 0.8.2, essentia 2.1-beta6-dev, demucs 4.0.1, torchcrepe 0.0.24,
basic-pitch 0.4.0, music21 9.9.2, pretty_midi 0.2.10, scipy 1.15.3, sklearn 1.7.2, torch 2.8.0+**cpu**, numpy 2.2.6.
**Отсутствуют:** `laion_clap` (есть только в Windows-venv: `laion_clap`,
т.е. `python.exe`), `madmom`, `crepe` (TF-версия), `fastdtw`/`dtw`.
TensorFlow в системе есть, но жалуется на отсутствие `libcudart.so.11.0`/`libcuda.so.1` — то есть CPU-only.
DTW брать не из `fastdtw`, а из `librosa.sequence.dtw` (есть, с `subseq`, `band_rad`, `global_constraints`).
Уже существующие в проекте приборы: `blizost_k_originalu.py` (CLAP-близость каждого
дубля к оригиналу, детерминированные окна 10 с, модель `music_audioset_epoch_15_esc_90.14.pt`),
`core_proximity.py`, `embed_library_okna.py`.

---

## Метрики cover-song identification как непрерывный score близости: CLEWS, Da-TACOS, CoverHunter, ByteCover, Re-MOVE/MOVE, Qmax

### Takeaway
Для ранжирования дублей самый практичный инструмент — **классический Qmax/кросс-рекуррентный подход, уже
встроенный в установленную essentia** (`ChromaCrossSimilarity` + `CoverSongSimilarity(alignmentType='serra09')`):
он даёт непрерывную дистанцию, инвариантен к транспозиции и к темпу, считается за миллисекунды на CPU и
**в независимом слепом исследовании с людьми именно он (как «CoverID») лучше всех коррелировал с человеческим
суждением о мелодии и гармонии**. Нейросетевые CSI-модели (CLEWS, CoverHunter, ByteCover) дают лучший retrieval,
но их расстояния оптимизированы под «та же композиция / не та же», а не под «насколько точно спето».

### Cited Findings
- Essentia (установлена локально, 2.1-beta6-dev) содержит `ChromaCrossSimilarity` и `CoverSongSimilarity`.
  `CoverSongSimilarity` принимает бинарную кросс-similarity матрицу хром, применяет локальное выравнивание
  Smith-Waterman и возвращает `scoreMatrix` + **`distance`**; параметры: `alignmentType` ∈ {`serra09` (это и есть
  Qmax, Serra et al. 2009), `chen17`}, `disOnset`=0.5, `disExtension`=0.5, `distanceType` ∈ {`asymmetric`
  (нормировка максимума score-матрицы на длину референса), `symmetric` (без нормировки)} — [Essentia reference, CoverSongSimilarity](https://essentia.upf.edu/reference/std_CoverSongSimilarity.html)
- Параметры `ChromaCrossSimilarity` (прочитаны из локального docstring essentia): `oti`=true (транспонирует
  референс к запросу по Optimal Transposition Index), `noti`=12 (число проверяемых круговых сдвигов),
  `frameStackSize`=9, `frameStackStride`=1, `binarizePercentile`=0.095, `otiBinary`=false, `streaming`=false.
  То есть **инвариантность к тональности включена по умолчанию** — [Essentia reference, ChromaCrossSimilarity](https://essentia.upf.edu/reference/std_ChromaCrossSimilarity.html)
- Рекомендованный пайплайн по документации: хромы (HPCP) → `ChromaCrossSimilarity` (или `CrossSimilarityMatrix(binarize=True)`)
  → `CoverSongSimilarity`; алгоритм падает с исключением, если матрица пуста или небинарна — [Essentia reference, CoverSongSimilarity](https://essentia.upf.edu/reference/std_CoverSongSimilarity.html)
- Туториал essentia по cover similarity описывает 4 шага (тональные признаки HPCP → инвариантность к тональности →
  кросс-similarity → локальное выравнивание), но в доступном фрагменте страницы **нет ни полного кода, ни порога
  «кавер/не кавер»** — [Essentia tutorial_similarity_cover](https://essentia.upf.edu/tutorial_similarity_cover.html)
- **MiRA** (ISMIR 2024, Batlle-Roca et al., UPF+Sony) — открытый инструмент оценки репликации в генеративной музыке:
  четыре метрики (CLAP, DEfNet, **CoverID**, KL-divergence), выбор флагом `-m`; CoverID — это именно
  реализация cover-song similarity из Essentia; «низкая дистанция CoverID = общая подлежащая композиция».
  Код: github.com/roserbatlleroca/mira, PyPI `mira-sim`; нужны веса PaSST/CLAP/DEfNet в папке `misc`, вход — WAV.
  Инструмент надёжно обнаруживает репликацию выше ~10 % и чувствителен примерно к 5 % — [arXiv 2407.14364](https://arxiv.org/html/2407.14364v1); [PyPI mira-sim](https://pypi.org/project/mira-sim)
- **CLEWS** = «Contrastive Learning from Weakly-labeled audio Segments» (Sony). Код открыт:
  **https://github.com/sony/clews**. Вход: CQT, 16 кГц моно, hop 20 мс, 7 октав от 32.7 Гц, 12 бинов/октаву,
  магнитуды усредняются по 5 фреймам. Обучение: блоки 2.5 мин, разрезанные на 8 неперекрывающихся сегментов по 20 с;
  на инференсе hop 5 с, длины запроса τ = 5/10/20/30/40/60/90 с. 199 M параметров, эмбеддинг 1024-мерный.
  Авторы прямо пишут: «we base our development on distances, but it can be easily reformulated using similarities» —
  [arXiv 2502.16936 (HTML)](https://arxiv.org/html/2502.16936v2)
- CLEWS заявляет SOTA на SHS-Test: **NAR 2.70, MAP 0.876**; сравнение в таблицах идёт с CoverHunter-Coarse,
  MOVE, CQTNet, DVINet+, LyraC-Net, ByteCover1/2/3; **Re-MOVE** фигурирует в таблице 7 (протокол случайного
  сегмента, числа по Du et al. 2023). Размеры моделей (табл. 8): CLEWS 199 M, ByteCover3† 969 M, ByteCover1/2† 202 M,
  CQTNet 35 M, CoverHunter-Coarse 28 M, DVINet+ 11 M — [arXiv 2502.16936 (HTML)](https://arxiv.org/html/2502.16936v2); [abstract](https://arxiv.org/abs/2502.16936)
- **CoverHunter** (Liu, Tuo, Xu, Han): Conformer-бэкбон + attentive time pooling + coarse-to-fine обучение.
  Официальная PyTorch-реализация: github.com/Liu-Feng-deeplearning/CoverHunter; продолжение v2:
  github.com/alanngnet/CoverHunterMPS — [arXiv 2306.09025](https://arxiv.org/pdf/2306.09025)
- На SHS100K-test агрегаторы приводят CoverHunter-256 mAP **0.875** и ByteCover mAP **0.864**, но сам агрегатор
  помечает эти цифры как *unverified* — считать заявленными, а не подтверждёнными — [sotaverified.org](https://sotaverified.org/tasks/cover-song-identification)
- **Da-TACOS** (ISMIR 2019, Yesiler, Serra и др.): 25 000 треков, два сабсета (benchmark 15 000 / cover analysis 10 000),
  уникальные editorial-метаданные + 9 low/mid-level признаков, предрассчитанных открытыми библиотеками.
  **Аудио в датасете нет** — только признаки — [Da-TACOS, ISMIR 2019](https://ir.webis.de/anthology/2019.ismir_conference-2019.38); [Zenodo 3520367](https://zenodo.org/record/3520367)
- **Discogs-VI** (Araz, Serra, Bogdanov, 2024): ~1.9 млн версий в ~348 000 клик — основа DiscogsVI-YT, на котором
  обучался CLEWS (он же «в ~5 раз больше SHS») — [Zenodo 13983028](https://zenodo.org/records/13983028); [arXiv 2502.16936](https://arxiv.org/html/2502.16936v2)
- Публикационный список Furkan Yesiler подтверждает наличие работ «Accurate and scalable version identification
  using musically-motivated embeddings» (MOVE) и «Less is more: Faster and better music version identification
  with embedding distillation» (Re-MOVE, ISMIR 2020) — [dblp: Furkan Yesiler](https://dblp.uni-trier.de/pid/251/8408.html)

### Локальная проверка (запущено в WSL, python3, 01.11.2026)
Синтетический тест: «референс» — последовательность 12 нот по 0.5 с; «дубль А» — та же мелодия, **транспонированная
на +3 полутона и на 24 % медленнее**; «дубль B» — случайная последовательность тех же длительностей.

```python
import numpy as np, essentia.standard as es
from essentia.pytools.spectral import hpcpgram
h_ref, h_a, h_b = (hpcpgram(x, sampleRate=sr) for x in (ref, take_a, take_b))
csm  = es.ChromaCrossSimilarity(frameStackSize=9, frameStackStride=1, oti=True)
qmax = es.CoverSongSimilarity(disOnset=0.5, disExtension=0.5,
                              alignmentType='serra09', distanceType='asymmetric')
_, d_a = qmax(csm(h_a, h_ref))   # 0.137
_, d_b = qmax(csm(h_b, h_ref))   # 0.629
```
Результат: **0.137 против 0.629** при времени работы ~0.02 с на пару 6-секундных фрагментов.
Вывод: пайплайн действительно разделяет «та же мелодия, другая тональность, другой темп» и «другая мелодия»,
и он тривиально дешёв. (Тест синтетический; на реальных 180-секундных a cappella не проверялся.)

### Inferences
- Qmax-дистанция — **единственная из CSI-метрик, которую можно запустить здесь и сейчас без скачивания весов,
  без CUDA и без правки кода**; её `distance` непрерывна и годится прямо как ключ сортировки 8 дублей.
- CLEWS/CoverHunter/ByteCover обучены на задачу «тот же трек или нет» с потерями типа contrastive/triplet, где
  внутри клики все расстояния давятся к нулю. Для 8 дублей **одной и той же** пьесы с одинаковым тембром они будут
  в режиме насыщения: все пары «кавер», различия между ними модель явно не оптимизировала. Это гипотеза по
  устройству лоссов, а не измеренный факт.
- CLEWS реалистично запустить на CPU (199 M параметров, инференс, 180 с аудио), но он даёт расстояние на
  20-секундных сегментах с hop 5 с — то есть из него можно вытащить **профиль близости по времени** (где дубль
  уезжает от референса). Это самое ценное в нём для нашей задачи, а не финальный скаляр.

### Gaps
- Нет публикованных данных о том, что расстояние любой CSI-модели монотонно связано с «степенью верности» внутри
  одной клики (все опубликованные метрики — MAP/MR1/NAR/HR, т.е. ранговые на уровне retrieval).
- Не найден порог «кавер/не кавер» для essentia Qmax: ни страница алгоритма, ни туториал его не дают. Калибровать
  придётся самим — например, по дистанции референса к самому себе (пол) и к неродственным трекам библиотеки (потолок).
- Не проверено, воспроизводится ли опубликованное качество CoverHunter/ByteCover из открытых репозиториев: обе
  цифры mAP взяты с агрегатора, помечающего их unverified; первоисточник-таблицы я не открывал.

---

## Audio-embedding similarity: CLAP, MuLan/MuQ-MuLan, MERT, OpenL3 — что коррелирует с человеком

### Takeaway
Опубликованные числа говорят прямо: **CLAP и подобные эмбеддинги хорошо согласуются с человеком по ритму, тембру и
голосу, а по мелодии и гармонии их уверенно обходит CoverID (Qmax по хромам)**. Абсолютные корреляции с человеком у
всех методов низкие (Spearman ≈ 0.16 в лучшем случае). Для нашей задачи, где тембр одинаков по построению, CLAP —
**неправильный прибор для мелодической верности**, но полезен как страховка от брака («дубль уехал в другую музыку»).

### Cited Findings
- **Batlle-Roca, Choi, Serrà, Morreale, Liao, Serra, Gómez, Mitsufuji, «On the Human and Computer Alignment of
  Attribute-Based Music Matches»**: triplet forced-choice (референс + A/B, ответ A/B/Neither) по пяти атрибутам —
  melody, harmony, rhythm, voice, timbre; 300 кейсов (150 human-composed, 150 AI-generated), 1105 оценок,
  83 участника, ≥3 оценки на триплет. Сравниваются 4 метрики MiRA: CoverID, KL (PaSST), CLAP, DEfNet (Discogs-EffNet) —
  [arXiv 2609.00987](https://arxiv.org/html/2609.00987v1)
- Из того же исследования: **CoverID показал самое сильное согласие с людьми по melody и harmony** (отчётливее всего
  на сабсете Human-Versions, p < 0.05); **CLAP и DEfNet улавливают «semantic, stylistic and timbral relationships» и
  сильно коррелируют с rhythm, timbre, voice**; KL-divergence вообще не схватывает мелодическое и гармоническое
  измерения. Согласие самих людей: melody — самый устойчивый атрибут (81.6 % case-level agreement), harmony — самый
  спорный (75.0 %), voice — умеренно (κ 0.32–0.47). Численные per-attribute Kendall τ по каждой метрике в тексте не
  приведены — они только на Figure 2 — [arXiv 2609.00987](https://arxiv.org/html/2609.00987v1)
- **Кросс-культурное исследование (TISMIR 10.5334/tismir.341)**: 125 участников из 21 страны, 1130 уникальных пар,
  463 клипа по 20 с из девяти датасетов; сравнивались 7 foundation-моделей (MERT-95M, MERT-330M, CultureMERT,
  CultureMERT-TA, CLAP-Music, CLAP-Music&Speech, Qwen2-Audio) и сигнальные признаки. По оси «overall musical similarity»:
  CLAP-Music&Speech — triplet agreement 64.9 %, Spearman 0.16; «melody» (лучший сигнальный признак) — 61.5 %, 0.15;
  MERT-95M — 59.8 %, 0.06; Qwen2-Audio — 58.4 %, 0.05; CLAP-Music — 55.6 %, 0.05; timbre (MFCC) — 54.2 %, −0.03;
  harmony (chroma) — 51.8 %, 0.02; rhythm — 51.3 %, −0.00. Ансамбль (линейная регрессия) — 67.0 % и 0.19.
  Авторы подчёркивают, что **абсолютные корреляции низкие у всех методов** — [TISMIR 341](https://transactions.ismir.net/articles/341)
- **Human-CLAP** (arXiv 2506.23553): CLAPScore (text-audio relevance на базе CLAP) показывает **низкую корреляцию с
  человеческими оценками**; дообучение CLAP на субъективных оценках поднимает Spearman более чем на 0.25. Важная
  оговорка: исследование на AudioCaps/text-to-audio, не на музыкальном similarity — переносить напрямую нельзя —
  [arXiv 2506.23553](https://arxiv.org/abs/2506.23553v2)
- **Vohra & Akama** (arXiv 2601.19109): на человеческом датасете Inst-Sim-ABX **предобученные CLAP и MuQ-MuLan без
  всякого файнтюна работают примерно на уровне специально обученных similarity-моделей**; авторы предлагают поверх
  этого source separation, чтобы базовый уровень превзойти — [arXiv 2601.19109](https://arxiv.org/html/2601.19109v1)
- **MuQ-MuLan**: открытые веса `OpenMuQ/MuQ-MuLan-large` (~700 M параметров), pip-пакет `muq`, репозиторий
  tencent-ailab/MuQ; лицензия **CC-BY-NC 4.0 (только некоммерческое использование)**; требует вход строго 24 кГц;
  открытая MuQ училась на Million Song Dataset и, по признанию авторов, может не достигать качества из статьи —
  [github tencent-ailab/MuQ](https://www.github.com/tencent-ailab/MuQ); [pypi muq](https://pypi.org/project/muq)
- Существует сторонний ONNX-экспорт MuQ-MuLan-large с той же non-commercial лицензией — [HF YvanM/MuQ-MuLan-large-onnx](https://huggingface.co/YvanM/MuQ-MuLan-large-onnx)

### Inferences
- Два независимых исследования согласованно ставят CLAP выше MERT по согласию с человеком (CLAP-Music&Speech 64.9 %
  против MERT-95M 59.8 % triplet agreement; CLAP на уровне обученных similarity-моделей на Inst-Sim-ABX). То есть
  замена CLAP на MERT в проекте не даст выигрыша на оси «похоже ли на человеческий слух».
- Но на нашей задаче знак важнее величины: из разбивки по атрибутам следует, что **CLAP будет ранжировать дубли по
  продакшену и голосу, а не по правильности нот**. Поскольку YuE2-дубли сделаны по одному промпту и одному скэт-блоку,
  разброс CLAP между ними будет почти целиком шумом + мелкими различиями тембра. Это прямое следствие цитированных
  результатов, но на нашем материале не измерено.
- Собственный лог проекта это косвенно подтверждает с обратным знаком: в `blizost_k_originalu.py` зафиксировано, что
  однажды CLAP-близость к оригиналу совпала с ухом там, где DSP-оси промахнулись (выбор уха имел максимум CLAP 0.639,
  а первый по DSP — минимум 0.257). Значит, CLAP не бесполезен — он полезен как **детектор «вообще не та музыка»**,
  а не как измеритель точности нот.
- Для CLAP критична детерминированность окон: в проекте уже перешли на неперекрывающиеся окна 10 с именно потому,
  что случайный сегмент давал размах одного файла 0.033–0.134 между прогонами и менял порядок дублей (журнал
  `CORE_proximity_proverka_20260922`, цитируется в `core_proximity.py`). Любая новая CLAP-ось обязана использовать
  тот же способ, иначе числа несравнимы.

### Gaps
- Не найдено ни одной публикации, где напрямую сопоставлены **OpenL3** и CLAP/MERT по согласию с человеческим
  суждением о музыкальном сходстве; OpenL3 в обоих найденных человеческих исследованиях отсутствует.
- Не найдено подтверждения, что веса оригинальной Google **MuLan** публичны (поиск вернул только MuQ-MuLan). Скорее
  всего, недоступны, но утверждать не могу.
- Per-attribute численные Kendall τ для CLAP/CoverID/DEfNet по мелодии из arXiv 2609.00987 доступны только на графике
  (Figure 2) — точных значений в тексте нет, значит «насколько CoverID лучше CLAP по мелодии» количественно не известно.
- Нет данных о пригодности CLAP для a cappella-материала специально (все цитированные исследования — на смешанном
  инструментальном материале).

---

## Мелодическое сравнение двух аудиофайлов: F0 + DTW + mir_eval.melody

### Takeaway
Рабочая схема: извлечь F0 обоими файлами (torchcrepe / essentia PredominantPitchMelodia) → перевести в центы
(`mir_eval.melody.hz2cents`) → снять глобальную транспозицию медианой центов → выровнять DTW по матрице |Δcent|
(`librosa.sequence.dtw`) → считать RPA/RCA/OA из `mir_eval.melody` **на выровненной сетке**. Я прогнал это
локально на синтетике: работает, но важно понимать, что `mir_eval.melody` без DTW предполагает одну временную ось.

### Cited Findings (точные сигнатуры из документации mir_eval 0.8.2, установленной локально)
- `hz2cents(freq_hz, base_frequency=10.0)` — Гц→центы, нули остаются нулями — [mir_eval.melody API](https://mir-eval.readthedocs.io/latest/api/melody.html)
- `freq_to_voicing(frequencies, voicing=None)` — делит на неотрицательные частоты и voicing-массив (0..1); если
  `voicing=None`, фреймы с частотой ≤ 0 считаются unvoiced; **отрицательная частота в оценке означает «предсказано
  unvoiced, но вот каков был бы питч»** и игнорируется при явном `est_voicing` — [mir_eval.melody API](https://mir-eval.readthedocs.io/latest/api/melody.html)
- `resample_melody_series(times, frequencies, voicing, times_new, kind='linear')` — ресемплирует через
  `scipy.interpolate.interp1d`; **нулевые (unvoiced) значения сохраняются**; если сетки совпадают, ресемпла нет —
  [mir_eval.melody API](https://mir-eval.readthedocs.io/latest/api/melody.html)
- `to_cent_voicing(ref_time, ref_freq, est_time, est_freq, est_voicing=None, ref_reward=None, base_frequency=10.0, hop=None, kind='linear')`
  — приводит обе аннотации в Гц к общей сетке в центах; **по умолчанию оценка ресемплируется на сетку референса**
  (`hop=None` → используется `ref_time`) — [mir_eval.melody API](https://mir-eval.readthedocs.io/latest/api/melody.html)
- `raw_pitch_accuracy(ref_voicing, ref_cent, est_voicing, est_cent, cent_tolerance=50)` — доля озвученных фреймов
  референса с верным питчем; **допуск 50 центов = полутона пополам**. `raw_chroma_accuracy(...)` — то же, но
  **игнорирует октавные ошибки**. `overall_accuracy(...)` — доля всех фреймов, включая верно помеченные non-melody.
  Небинарный `ref_voicing` трактуется как reference reward (Bittner & Bosch, 2019) — [mir_eval.melody API](https://mir-eval.readthedocs.io/latest/api/melody.html)
- `voicing_recall`, `voicing_false_alarm`, `voicing_measures(ref_voicing, est_voicing)`;
  `validate_voicing`, `validate`; `constant_hop_timebase(hop, end_time)`;
  `evaluate(ref_time, ref_freq, est_time, est_freq, est_voicing=None, ref_reward=None, **kwargs)` → словарь всех метрик —
  [mir_eval.melody API](https://mir-eval.readthedocs.io/latest/api/melody.html)
- Essentia (локально, проверено `dir()`) предоставляет для F0: `PredominantPitchMelodia`, `PitchMelodia`,
  `MultiPitchMelodia`, `MultiPitchKlapuri`, `PitchCREPE`, `PitchYin`, `PitchYinFFT`, `PitchYinProbabilistic`,
  `PitchYinProbabilitiesHMM`, `PitchContourSegmentation` (контур → ноты), `PitchFilter`, `Pitch2Midi`,
  а также `TuningFrequency`/`TuningFrequencyExtractor` (для поправки на строй).
- `librosa.sequence.dtw` принимает готовую матрицу стоимости `C`, поддерживает `subseq`, `band_rad`,
  `global_constraints`, `step_sizes_sigma`, `weights_add/mul` (проверено по сигнатуре локально).

### Локальная проверка (скрипт прогнан, числа реальные)
Синтетика: 12 нот × 0.5 с против той же мелодии **+3 полутона и 24 % медленнее**.

```python
import numpy as np, torch, torchcrepe, librosa, mir_eval
sr, hop = 16000, 160                                   # torchcrepe требует 16 кГц; hop 160 = 10 мс
p, per = torchcrepe.predict(torch.tensor(x)[None], sr, hop, fmin=65., fmax=1000.,
                            model='full', batch_size=512, device='cpu', return_periodicity=True)
voiced = per[0].numpy() > 0.3                          # порог уверенности
cents  = mir_eval.melody.hz2cents(np.where(voiced, p[0].numpy(), 0.))
# 1) глобальная транспозиция: медиана центов по озвученным фреймам
off = np.median(cents_ref[v_ref]) - np.median(cents_est[v_est])   # получилось -301.1 при истинных +300
cents_est_t = np.where(v_est, cents_est + off, 0.)
# 2) DTW по матрице |Δcent| только на озвученных фреймах
A, B = cents_ref[v_ref][None, :], cents_est_t[v_est][None, :]
C = np.abs(A.T - B)
D, wp = librosa.sequence.dtw(C=C.astype(np.float64)); wp = wp[::-1]
dev = np.abs(A[0, wp[:,0]] - B[0, wp[:,1]])
# 3) метрики
print(dev.mean(), np.median(dev), (dev<50).mean(), D[-1,-1]/len(wp))
```
Полученные числа: медианный сдвиг **−301.1 цента** при истинных 300 (оценка транспозиции точна до ~1 цента);
после DTW mean|Δcent| **4.7**, median **3.4**, доля фреймов <50 центов **0.999**, нормированная стоимость пути **4.7**;
DTW на 850 шагах — **0.37 с**. Затем, подставив DTW-выровненную оценку на сетку референса и прогнав
`to_cent_voicing` → `raw_pitch_accuracy/raw_chroma_accuracy/overall_accuracy`, получилось **RPA 0.998, RCA 0.998, OA 0.998**.
**Стоимость F0:** torchcrepe `model='full'` на CPU — **3.15× реального времени** (6 с аудио → 18.9 с).
Значит 180 с × 9 файлов ≈ 1.5 часа на CPU; для фильтрующего прохода брать `model='tiny'` или
essentia `PredominantPitchMelodia` (чистый C++, на порядок быстрее).

### Inferences
- Про разные тональности: два независимых механизма. На уровне хром — `oti=True` в `ChromaCrossSimilarity`
  (перебор 12 круговых сдвигов). На уровне F0 — вычесть медианный центовый сдвиг перед DTW (у меня дало точность
  ~1 цент), либо, если ожидается не только транспозиция, использовать `raw_chroma_accuracy` вместо `raw_pitch_accuracy`:
  она по определению игнорирует октавы (а при сдвиге ровно на октаву — это и есть нужная инвариантность).
- Про разные темпы: `mir_eval.melody` сам ничего не выравнивает — он только ресемплирует оценку **на сетку референса**
  (`to_cent_voicing`), т.е. неявно предполагает, что времена уже сопоставимы. Если дубль идёт на 10 % быстрее,
  RPA рухнет не из-за фальшивых нот, а из-за рассинхрона. Поэтому DTW обязателен **до** mir_eval; альтернатива —
  вовсе отказаться от RPA и репортить (а) нормированную стоимость DTW-пути в центах и (б) долю шагов пути с |Δcent| < 50.
- Наклон DTW-пути сам по себе — бесплатная метрика фразировки: средний наклон = отношение темпов, дисперсия
  локального наклона = «дубль плавает по времени». Это прямое свойство матрицы пути, вычислений не требует.
- Для Swingle Singers (многоголосный вокальный ансамбль) «мелодия» неоднозначна: `PredominantPitchMelodia` вернёт
  доминирующий по salience голос, который может перескакивать между партиями. Это главный источник шума в
  мелодической оси на нашем материале.

### Gaps
- Не найдено публикованных данных о точности torchcrepe/CREPE/Melodia именно на многоголосном a cappella — т.е.
  неизвестно, какую долю ошибок RPA даст сам экстрактор, а не дубль.
- Не нашёл работ, где DTW-нормированная центовая девиация калибрована против человеческого слуха (какой mean|Δcent|
  соответствует «слышно фальшиво»). Порог придётся устанавливать эмпирически на своих дублях.

---

## Символьное сравнение (когда есть партитуры/транскрипции)

### Takeaway
`mir_eval.transcription.precision_recall_f1_overlap` даёт нотный F1, но он **хрупок к украшениям и к разнице в
числе нот**: каждая лишняя форшлаг-нота — это false positive, а сдвиг атаки больше 50 мс — промах. Для сравнения
версий, где одна поёт больше нот, устойчивее **DTW по последовательности питчей** и **edit distance по интервалам**,
а нотный F1 использовать только с `offset_ratio=None` (игнорировать длительности).

### Cited Findings
- `mir_eval.transcription.precision_recall_f1_overlap(ref_intervals, ref_pitches, est_intervals, est_pitches,
  onset_tolerance=0.05, pitch_tolerance=50.0, offset_ratio=0.2, offset_min_tolerance=0.05, strict=False, beta=1.0)`
  — сигнатура прочитана из установленного mir_eval 0.8.2. Т.е. по умолчанию: атака ±50 мс, питч ±50 центов,
  конец ноты — в пределах 20 % её длительности, но не строже 50 мс.
- В модуле также есть `onset_precision_recall_f1`, `offset_precision_recall_f1`, `average_overlap_ratio`,
  `match_notes`, `match_note_onsets`, `match_note_offsets`, `evaluate` (список получен локально через `dir()`).
  `onset_precision_recall_f1` позволяет мерить только атаки, игнорируя питч — полезно как отдельная ось ритма.
- Локально доступны инструменты получения символьного представления: `basic-pitch` 0.4.0 (нейросетевая
  транскрипция в MIDI), essentia `PitchContourSegmentation` и `Pitch2Midi`, `music21` 9.9.2 и `pretty_midi` 0.2.10
  (работа с партитурой/MIDI).

### Inferences
- Про устойчивость к украшениям, по конструкции метрик:
  **(1)** нотный F1 с `offset_ratio=None` + `onset_tolerance` 0.1 с — терпим к длительностям, но по-прежнему штрафует
  каждую лишнюю ноту дважды (как FP и как смещение соседних);
  **(2)** DTW по последовательности питчей (без длительностей) — украшения дают «много-к-одному» шаги, которые DTW
  поглощает почти бесплатно; это самый устойчивый вариант к «в одной версии больше нот»;
  **(3)** edit distance по **интервалам** (разностям питчей) — инвариантна к транспозиции, но вставка украшения
  портит **два** интервала сразу (вход и выход), т.е. она строже DTW и чувствительнее к орнаментике.
  Отсюда рекомендация: основная символьная ось — DTW по питчам, интервальная edit distance — дополнительная
  (она хорошо ловит «спел не тот ход», тогда как DTW размазывает такую ошибку).
  Эти свойства выведены из определений метрик, публикации с прямым сравнением их робастности я не нашёл.
- Для нашей задачи символьная ветка менее надёжна, чем F0-ветка: транскрипция многоголосного a cappella
  (basic-pitch) добавит свой слой ошибок поверх ошибок дубля. Имеет смысл только в одну сторону — сравнивать
  **MIDI исходной партитуры** (он у нас есть по построению: дубли сделаны «по партитуре») с F0-контуром дубля.
  Тогда ошибки транскрипции есть только на одной стороне.

### Gaps
- Не найдено исследования, количественно сравнивающего нотный F1 / интервальную edit distance / DTW по
  устойчивости к орнаментике на реальном корпусе версий — все три рекомендации опираются на определения метрик.
- Не проверял качество basic-pitch на вокальном ансамбле.

---

## Гармония: сходство аккордовых последовательностей и согласие тональностей

### Takeaway
`mir_eval.chord` даёт полный набор weighted-recall сравнений (от `root` до `tetrads_inv`) плюс метрики
сегментации, а `mir_eval.key.weighted_score` — готовую взвешенную оценку согласия тональностей с явной таблицей
весов. Но для a cappella скэта аккордовая ось — слабая: распознавание аккордов нужно сначала получить
(essentia `ChordsDetectionBeats`, `NNLSChroma`), и на вокальном ансамбле это ненадёжно.

### Cited Findings
- Модуль `mir_eval.chord` (список из локальной установки): функции сравнения `root`, `majmin`, `majmin_inv`,
  `thirds`, `thirds_inv`, `triads`, `triads_inv`, `tetrads`, `tetrads_inv`, `sevenths`, `sevenths_inv`, `mirex`;
  метрики сегментации `overseg`, `underseg`, `seg`, `directional_hamming_distance`; агрегатор
  **`weighted_accuracy(comparisons, weights)`** (сигнатура проверена локально), утилиты `encode`, `encode_many`,
  `split`, `join`, `merge_chord_intervals`, `validate_chord_label`, `quality_to_bitmap`, `scale_degree_to_bitmap`,
  `rotate_bitmap_to_root`, `evaluate`. Это и есть реализация Harte-нотации аккордов в mir_eval.
- `mir_eval.key.weighted_score(reference_key, estimated_key)` — таблица весов из докстринга (прочитана локально):
  **1.0** та же тональность и лад; **0.5** оценка на чистую квинту выше референса; **0.3** относительный мажор/минор
  (та же тональность по знакам); **0.2** параллельный мажор/минор (та же тоника); иное — 0.0. Модуль также содержит
  `split_key_string`, `validate_key`, `evaluate`, `KEY_TO_SEMITONE`.
- Essentia локально: `Key`, `KeyExtractor`, `ChordsDetectionBeats`, `HPCP`, `NNLSChroma`, `Chromagram`,
  `TuningFrequency` (список получен `dir(essentia.standard)`).

### Inferences
- Для ранжирования дублей аккордовая ось почти наверняка избыточна: Qmax по хромам уже измеряет гармоническую
  траекторию напрямую, без промежуточного шага «распознать аккорд», и не теряет информацию на ошибках
  аккордового классификатора. `mir_eval.chord` нужен только если хочется человекочитаемого отчёта
  («на 2:14 дубль ушёл в параллельный минор»).
- `mir_eval.key.weighted_score` стоит применять не к «дубль vs референс» (оба должны быть в одной тональности),
  а как **gate**: если `KeyExtractor` дубля даёт не ту тональность, что у референса, дубль отбраковывается
  до всех дорогих измерений. Цена — миллисекунды.

### Gaps
- Не нашёл оценок точности essentia `ChordsDetectionBeats` / `NNLSChroma` на a cappella материале (вся известная
  мне валидация chord recognition — на поп/рок с аккомпанементом).
- Отдельную библиотеку `harte-library` я не проверял: поиск на неё не делал, и о её текущем состоянии ничего
  достоверного сказать не могу (mir_eval.chord сам реализует Harte-синтаксис, так что практической нужды нет).

---

## Тайминг и фразировка: согласие долей/атак, «за битом / перед битом»

### Takeaway
`mir_eval.beat` и `mir_eval.onset` дают готовые метрики согласия (`f_measure` с окном 70 мс для долей, 50 мс для
атак, плюс `information_gain`, `cemgil`, `continuity`, `goto`, `p_score`). Для «поёт позади/впереди доли»
готовой Python-библиотеки я не нашёл — методы из литературы (автокорреляция onset-энергии, log-lag ACF,
swingogram) придётся реализовывать самим; самый простой рабочий путь — средний знаковый сдвиг атак относительно
сетки долей и средний наклон/смещение DTW-пути.

### Cited Findings
- `mir_eval.beat.f_measure(reference_beats, estimated_beats, f_measure_threshold=0.07)` — окно **±70 мс** по умолчанию;
  `mir_eval.beat.information_gain(reference_beats, estimated_beats, bins=41)`; в модуле также `cemgil`, `continuity`,
  `goto`, `p_score`, `trim_beats`, `evaluate`, `validate` (всё проверено локально на mir_eval 0.8.2).
- `mir_eval.onset.f_measure(reference_onsets, estimated_onsets, window=0.05)` — окно **±50 мс**; в модуле
  только `f_measure`, `evaluate`, `validate` (проверено локально).
- Essentia локально: `BeatTrackerMultiFeature`, `BeatTrackerDegara`, `OnsetDetection`, `OnsetDetectionGlobal`,
  `Onsets`, `OnsetRate`, `BeatsLoudness`, `SingleBeatLoudness`, `Beatogram`, `Danceability`.
- **Dittmar, Pfleiderer, Müller (ISMIR 2015)**: оценивали swing ratio по онсетам райд-тарелки на Weimar Jazz Database;
  прямое измерение интервалов между онсетами **подвержено ошибкам — малые ошибки детекции онсета переносятся прямо
  в отношение**; предложили log-lag автокорреляционную функцию как более надёжное mid-level представление —
  [Fraunhofer publica](https://publica.fraunhofer.de/handle/publica/408120)
- **Marchand & Peeters (DAFx 2015)**: оценка силы свинга из автокорреляции onset-energy функции плюс набор правил;
  заявлено **91 % mean recall**; исследована связь swing ratio и темпа; выложены аннотации GTZAN-rhythm
  (downbeat/beat/eighth-note) как тестовый набор — [DAFx archive](https://dafx.de/paper-archive/details/dAxTOO3pHjYwTaMRKMs8PQ); [HAL/TEMPO](https://hal-univ-fcomte.archives-ouvertes.fr/TEMPO/hal-01252603v1)
- Полуавтоматический метод на распознавании паттернов в последовательностях онсетов с времязависимым
  представлением **swingogram** — [Taylor & Francis eprint](https://www.tandfonline.com/eprint/PWpf8P7fVtbqDZVSIwBD/full)
- **ISMIR 2020 (maracatu)**: микротайминг считается как inter-onset interval, **делённый на длительность доли**,
  с исключением долей, на которые пришлось слишком много онсетов — [ISMIR 2020 poster 113](https://program.ismir2020.net/static/posters/113.pdf)

### Inferences
- Рецепт «позади/впереди доли» без новых библиотек: взять сетку долей **референса** (BeatTrackerMultiFeature по
  референсу, один раз), для каждого дубля найти атаки (`librosa.onset.onset_detect` / essentia `OnsetDetection`),
  для каждой атаки взять **знаковый** сдвиг до ближайшей доли, нормировать на длительность доли (как в ISMIR 2020),
  и репортить медиану (систематическое «за битом», если >0) и MAD (нестабильность). Знаковая медиана — это именно
  та величина, которую не даёт ни одна метрика mir_eval: `f_measure` симметрична и теряет знак.
- Предупреждение Dittmar et al. о переносе ошибок онсета в отношение прямо применимо: a cappella скэт даёт мягкие
  атаки, поэтому микротайминговые числа надо сопровождать числом надёжных атак (сколько онсетов вообще нашлось) и
  не доверять им при малом покрытии.
- `beat.f_measure` не инвариантна к темповым октавам: дубль, спетый вдвое медленнее, получит ~0.5 даже при идеальной
  фразировке. Поэтому темповое отношение (из наклона DTW-пути) надо снимать **до** beat-метрик и репортить отдельно.
  Это свойство определения метрики, отдельного источника у меня нет.

### Gaps
- **Готовой Python-библиотеки оценки swing ratio / микротайминга не найдено** — ни в essentia (`Danceability`,
  `Beatogram` — не то), ни как отдельного пакета. Все четыре найденных метода опубликованы без ссылок на код в
  результатах поиска.
- Нет источника, оценивающего надёжность beat-трекеров на неперкуссионном a cappella материале. Моё ожидание
  (деградация) — предположение, а не факт.

---

## Практический рецепт ранжирования 8 дублей против одного референса

### Takeaway
Четыре уровня по возрастанию цены: (0) дешёвые гейты за секунды → (1) Qmax по хромам как основной ключ сортировки
(миллисекунды, уже установлено, по людям лучше всех согласуется с мелодией/гармонией) → (2) F0+DTW центовая
девиация и фразировка (минуты на дубль) → (3) CLAP к оригиналу существующим прибором как страховка, а не как ранг.

### Рецепт по шагам
```
ШАГ 0 — гейты (секунды на все 8, WSL python3)
  длительность (|Δ| к 180 с), наличие тишины/обрывов (librosa.effects.split),
  интегральная громкость (librosa.feature.rms), essentia KeyExtractor →
  mir_eval.key.weighted_score(ref_key, take_key): < 1.0 → в конец списка с пометкой, не измерять дальше.

ШАГ 1 — Qmax (миллисекунды на пару; ОСНОВНОЙ КЛЮЧ)
  hpcpgram(audio, sampleRate=sr) для референса и каждого дубля
  ChromaCrossSimilarity(frameStackSize=9, frameStackStride=1, oti=True)
  CoverSongSimilarity(alignmentType='serra09', distanceType='asymmetric') → distance
  Калибровка: посчитать distance(ref, ref) как пол и distance(ref, 3-5 неродственных треков библиотеки)
  как потолок; нормировать дубли в [0,1] между ними. Отсечь худшую половину.
  Проверено локально: 0.137 (та мелодия, +3 полутона, 24 % медленнее) против 0.629 (другая мелодия), 0.02 с.

ШАГ 2 — мелодия и фразировка (только для выживших 3-4 дублей)
  F0: сначала essentia PredominantPitchMelodia (быстро) для всех; torchcrepe model='full'
      только для финалистов — замерено 3.15x реального времени на CPU, т.е. ~9.5 мин на 180 с.
  hz2cents → снять медианный центовый сдвиг (точность ~1 цент на синтетике)
  librosa.sequence.dtw(C=|Δcent|) → метрики: mean|Δcent|, median|Δcent|, доля шагов <50 ц,
      D[-1,-1]/len(path), средний наклон пути (= отношение темпов), дисперсия локального наклона
  затем to_cent_voicing(ref_time, ref_f0, ref_time, est_f0_warped) →
      raw_pitch_accuracy / raw_chroma_accuracy / overall_accuracy
  тайминг: onsets дубля против сетки долей референса → знаковая медиана сдвига / длительность доли
      (позади/впереди), MAD; плюс mir_eval.onset.f_measure(window=0.05)

ШАГ 3 — CLAP как страховка (Windows-venv, не WSL)
  python.exe blizost_k_originalu.py
      --original <ref> --dir <папка дублей> --n 8 --out BLIZOST.json
  Читать НЕ как ранг, а как фильтр аномалий: дубль с резко минимальным CLAP при хорошем Qmax —
  повод послушать (возможно, другой тембр/артефакт), но не причина понизить его по мелодии.
```
Порядок именно такой, потому что цена шагов различается на 4-5 порядков: Qmax — 0.02 с на пару (замерено),
torchcrepe-full — ~9.5 мин на дубль (замерено), CLAP — отдельный интерпретатор под Windows с загрузкой модели.

### Cited Findings (обоснование порядка)
- CoverID (= Qmax по хромам из essentia) — лучшая из четырёх протестированных метрик по согласию с человеческим
  суждением о **мелодии и гармонии**; CLAP и DEfNet — по **ритму, тембру, голосу** — [arXiv 2609.00987](https://arxiv.org/html/2609.00987v1)
- MiRA показывает, что ровно такой набор (CLAP + DEfNet + CoverID + KL) уже упакован как готовый CLI-инструмент
  (`pip install mira-sim`, флаг `-m`), вход WAV, нужны веса в папке `misc` — если не хочется писать свой скрипт,
  можно взять его и ограничиться `-m coverid` — [PyPI mira-sim](https://pypi.org/project/mira-sim); [arXiv 2407.14364](https://arxiv.org/html/2407.14364v1)
- CLEWS выдаёт расстояния на сегментах 20 с с hop 5 с — то есть при желании получить **профиль ухода дубля по
  времени** это готовый механизм, код открыт (github.com/sony/clews), 199 M параметров — [arXiv 2502.16936](https://arxiv.org/html/2502.16936v2)

### Inferences
- Единый скаляр из нескольких осей складывать не надо: цитированные данные показывают, что разные метрики
  согласуются с разными атрибутами, и ни одна не согласуется со всеми (в кросс-культурной работе даже лучший
  ансамбль дал Spearman 0.19). Правильный выход — таблица осей + отсечение по гейтам, а финальный выбор за ухом.
  Это согласуется и с уже зафиксированным в проекте правилом («оси не сводятся в один ранг»,
  `blizost_k_originalu.py`, память `gates-calibrate-to-original`).
- Разницу между дублями, меньшую дрожания прибора, читать нельзя. Для CLAP в проекте дрожание старого
  (случайного) способа — ±0.06, у детерминированных окон 10 с — ноль по построению. Для Qmax и центовых метрик
  дрожание не измерено; его надо получить, прогнав один и тот же файл дважды и прогнав референс против самого себя.

### Gaps
- Порог Qmax-дистанции, при котором дубль «уже не тот», неизвестен (см. выше) — калибровка обязательна.
- Я не нашёл практикующих постов с проверенной методикой ранжирования AI-каверов (поиск по практике дал только
  коммерческие cover-сервисы и SEO-мусор). Рецепт выше — синтез из академических метрик и локально проверенных
  запусков, а не воспроизведение чьего-то опыта.

---

## Известные ловушки

### Takeaway
Главные три: эмбеддинги меряют продакшен и голос, а не ноты; a cappella ломает всё, что опирается на перкуссию и
на аккордовое распознавание; разные темпы и длины ломают все кадрово-синхронные метрики (`mir_eval.melody`,
`beat.f_measure`), если не выровнять DTW заранее.

### Cited Findings
- CLAP и DEfNet сильно коррелируют с rhythm/timbre/voice и описываются авторами как улавливающие «semantic,
  stylistic and timbral relationships»; KL-divergence «fails to capture melodic or harmonic dimensions» —
  [arXiv 2609.00987](https://arxiv.org/html/2609.00987v1)
- CLAPScore слабо коррелирует с человеческими оценками (на text-to-audio), и дообучение на субъективных оценках
  поднимает Spearman более чем на 0.25 — то есть «из коробки» CLAP-скор плохо калиброван под человека —
  [arXiv 2506.23553](https://arxiv.org/abs/2506.23553v2)
- Абсолютные корреляции с человеком низки у **всех** протестированных методов (лучший — 0.16 Spearman,
  ансамбль — 0.19); сигнальный признак «timbre» (MFCC) дал **отрицательную** корреляцию (−0.03), «rhythm» — нулевую —
  [TISMIR 341](https://transactions.ismir.net/articles/341)
- Прямое измерение микротайминга по онсетам «подвержено ошибкам, поскольку малые ошибки детекции переносятся прямо
  в результат» (Dittmar et al., ISMIR 2015) — [Fraunhofer publica](https://publica.fraunhofer.de/handle/publica/408120)
- `to_cent_voicing` по умолчанию ресемплирует оценку **на временную сетку референса** — то есть mir_eval.melody
  не выравнивает темп, а лишь пересчитывает на чужую сетку — [mir_eval.melody API](https://mir-eval.readthedocs.io/latest/api/melody.html)
- `CoverSongSimilarity` с `distanceType='asymmetric'` нормирует максимум score-матрицы **на длину референса**;
  `symmetric` не нормирует вовсе — значит при разных длительностях надо осознанно выбирать asymmetric —
  [Essentia reference](https://essentia.upf.edu/reference/std_CoverSongSimilarity.html)
- `MuQ`/`MuQ-MuLan` требуют строго 24 кГц на входе и лицензированы CC-BY-NC 4.0 (некоммерческое использование);
  открытая MuQ училась на MSD и может не достигать качества из статьи — [github tencent-ailab/MuQ](https://www.github.com/tencent-ailab/MuQ)
- Da-TACOS **не содержит аудио** — только предрассчитанные признаки; так что как «калибровочный набор каверов со
  звуком» он не годится — [Da-TACOS ISMIR 2019](https://ir.webis.de/anthology/2019.ismir_conference-2019.38)

### Inferences / локально замеченные ловушки
- **Громкость и продакшен.** Хромы (HPCP) нормируются по фреймам, поэтому Qmax к громкости почти нечувствителен —
  в отличие от CLAP/DEfNet/KL, которые видят спектральный «вид» записи целиком. Если ранжировать по CLAP, можно
  получить ранг по мастерингу. Для YuE2-дублей с одинаковым промптом это особенно опасно: различие в продакшене
  между дублями мало и соизмеримо с шумом прибора.
- **A cappella.** Три конкретных последствия: (1) beat-трекеры и onset-детекторы работают по мягким вокальным
  атакам — числа микротайминга надо снабжать счётчиком найденных атак; (2) аккордовое распознавание на вокальном
  ансамбле ненадёжно — лучше остаться на хромах; (3) `PredominantPitchMelodia`/torchcrepe на многоголосии могут
  перескакивать между партиями, давая октавные и интервальные скачки — поэтому `raw_chroma_accuracy` (игнорирует
  октавы) честнее, чем `raw_pitch_accuracy`, а медиана |Δcent| честнее средней.
- **Demucs тут почти бесполезен.** Он разделяет vocals/drums/bass/other, а не отдельные голоса ансамбля; на чистом
  a cappella он либо вернёт почти исходный сигнал в stem «vocals», либо внесёт артефакты. Для нашего материала
  шаг разделения нужно просто пропустить.
- **Разные длины.** 180-секундные дубли могут содержать разное число фактических тактов (YuE2 умеет «дотягивать»
  тишиной или зацикливать). Любая метрика, нормированная на длину (asymmetric Qmax, OA в mir_eval), будет
  вознаграждать дубль, где меньше материала. Поэтому в отчёте рядом с каждой метрикой нужно указывать покрытие:
  долю озвученных фреймов и длину DTW-пути.
- **Несравнимость чисел разных способов.** Проектный журнал (цитируется в `core_proximity.py`) фиксирует: переход
  со случайного сегмента на окна 10 с сдвинул косинус к ядру вверх на +0.07…+0.31 (8 из 8 треков, среднее +0.131),
  поэтому процентили по старой библиотеке стали завышены (37 % → 76 %). Это универсальная ловушка: сравнивать
  можно только числа, посчитанные одним и тем же кодом с одними параметрами.
- **Отсутствие CUDA.** Из названных систем ничего не требует CUDA принципиально (torch 2.8.0+cpu установлен,
  CLEWS/CoverHunter — обычный PyTorch-инференс), но цена на CPU разная: torchcrepe-full 3.15× реального времени
  (замерено), essentia — на порядки дешевле. Платных/только-API вариантов среди перечисленного нет; ограничение
  есть только лицензионное — MuQ-MuLan CC-BY-NC 4.0 (некоммерческое).

### Gaps
- Количественных данных о деградации beat-трекинга/chord recognition именно на a cappella я не нашёл.
- Не найдено исследования, в котором метрики близости специально проверялись бы на устойчивость к различию
  громкости/мастеринга (т.е. «насколько CLAP-ранг — это ранг по продакшену» не измерено, только показано, что CLAP
  коррелирует с тембром).
