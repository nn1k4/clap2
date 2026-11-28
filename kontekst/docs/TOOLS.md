# TOOLS.md — каждый скрипт проекта: назначение, вход/выход, команда, единицы, окно, состояние

Правило (AGENTS.md): новый скрипт — в `tools/<раздел>/` + строка здесь в том же движении. Без строки здесь скрипта «нет».
Составлено в Сессии B (15.09.2026). **Легенда состояния:** [К-clap2] — проверен запуском в этой сессии (в облачном контейнере, чистый python); [В] — скопирован из clap ВЕРБАТИМ, пути НЕ правлены, не запускался (device_bash сломан); [П] — написан, не запускался.

Ключевой факт про унаследованные скрипты: скрипты `sluh/*` и `build_*` (август 2026) писались под **облачный контейнер** — в них жёсткие пути `...`, `lyrics.csv` и т.п. Скрипты Codex (`per_track/…`, сентябрь) — под машину (`...`). Правка путей на `...` откладывается до восстановления `device_bash`: непроверяемая правка = молчащий баг (Л7). Список жёстких путей по каждому файлу — колонка «пути».

## B-2 (15.09.2026, машина): пути и прогоны — ДЕЙСТВУЮЩИЙ СТАТУС (перекрывает колонки «состояние» ниже)

Все скрипты ниже переведены с контейнерных путей (`user-data`, `work`, `claude`) на clap2: входы — аргументами, выход — только в явный `--out`; существующие результаты не перезаписываются. Прогоны — на машине, выходы в `per_track/2026-09-07_era_divano/_tmp/b2/`. Среда: **venv** = `python.exe`, **WSL** = `python3` (essentia).

| скрипт | команда (кратко) | среда | проверка | итог |
|---|---|---|---|---|
| `queue/reyting_pleylistov.py` | `--out <json>` | venv | библиотека теперь из записей `library_track` журнала (library_tracks.jsonl потерян) | **= эталону** `db/queue/reyting_pleylistov.json`: рейтинг 526, сопоставлено 296, ненайденные и контроль 3359 совпали |
| `prompt/validate_package.py` **v2** | `--package <пакет.json> --out <json>` или `--dir <трек> --service treblo --dsp <x>_dsp.json --out <json>`; `--selftest` | venv | самотест **21/21**; реальные пакеты: ERA, R2, batch2 (август) — **пройдено** (batch2: предупреждение «pale»); Divano Treblo и SUNO — **НЕ пройдено: концовка «short reverb tail» вне ANTI-HUM** (противоречие было записано в журнале), 3-граммы 0, sha256 источника = анализу | слит с `build_*` (шаг 2). До слияния (v1 Codex) воспроизводил `VALIDATION.json` 07.09 |
| `treblo/finalize_generations.py` | `--dir per_track/<трек> --out <папка> [--record-id]` | venv | Divano | **= `DOWNLOAD_VALIDATION.json`**, `LISTEN.html` (кроме отн. пути src); **в журнал больше не пишет** — готовит `generation_batch_record.json` для `journal_append.py` |
| `analysis/analyze_audio.py` | `measure|describe --src <аудио> --key <имя> --out <папка>` | venv | оригинал Divano | **= `divano_dsp.json`** по 16 полям; `describe` (Flamingo) не запускался — сеть/квота |
| `prompt/build_era.py`, `build_r2_libera.py`, `build_batch2_r001.py` | `--out <папка>` | venv | корпус `db/lyrics.csv` | проверки пройдены; `ERA_paket.txt`, `R2_paket.txt` **= sluh** (кроме CRLF) |
| `prompt/build_lyrics_r001.py`, `build_prompt_r001.py` | `--in rank001_libera_orinoco_flow --out <папка>` | venv | входы нашлись на диске | все ветки самотеста срабатывают; `LYRICS_rank001.txt`, `STYLE_rank001_v4.txt` **= rank001…** |
| `prompt/make_prompts.py` | `--out <jsonl> [--allow-missing-hearing]` | WSL/venv | 3068 треков | **ОТКАЗ по умолчанию:** слой `hearing` жил только в контейнерном fm6.jsonl и потерян; без него промпты урезаны (0/3068 совпали с августом) |
| `analysis/melodicheskaya_logika.py` | `--out <json> <аудио>...` | WSL (+libfmp, stumpy) | d1, d5 | отработал (~2 мин на 2 трека) |
| `analysis/opisanie.py` | `--out <json> <аудио>...` | WSL (essentia) | d5 | отработал; **добавлен ffmpeg→wav для ogg** (MonoLoader: Unsupported codec). Головы на d5: «instrumental 0.66, piano 0.33» — **опровергнуто** стемом и ухом (закон №7) |
| `analysis/pianino_i_sloi.py` | `--stems <htdemucs_6s> --out <json> имя=исходник...` | WSL | d5 (стемы `python3 -m demucs -n htdemucs_6s`, ~2 мин) | d5: piano_доля 1.6 %, к вокалу −12.8 дБ; **ухо Laimis 15.09: «пианино там точно нет»** |
| `analysis/pereklichka.py` | `--stems <htdemucs_6s> --out <json> имя...` | WSL | d5 | отработал |
| `analysis/tembr.py` | `--out <json> [--dir frag_mp3]` | WSL | корпус 85 фрагментов | **= журналу августа:** детских 6/21, ложных 13/62, libera 4/16 (прибор по-прежнему ПРОВАЛ) |
| `analysis/proverka_priborov.py` | `--in <папка с json приборов>` | WSL | `sluh` (август) | отработал: ворота рояля полностью отделяют d1/d3/d7; мел. логика — частично |
| `analysis/core_proximity.py` | `<трек>|--dir <папка> --core taste_core_center.npy [--sluchayno --n 5]` | venv | 22.09 на torrini d2, d5 (два прогона — вывод идентичен) | ядра из `db/cores`; **без --core — отказ** (full сломан); эмбеддинги библиотеки — clap. **[К] 22.09.2026 перепроверен и починен** (журнал `CORE_proximity_proverka_20260922`): старый способ (N=5 случайных сегментов) невоспроизводим — размах одного файла до 0.134, лидер менялся от прогона к прогону; теперь по умолчанию **детерминированные окна 10 с**, старый — под `--sluchayno`. **Процентиль «ближе, чем X % библиотеки» в режиме окон снят:** библиотека `embeddings_full.npy` построена одним случайным сегментом на трек, окна дают косинус к ядру выше на +0.07…+0.31 (среднее +0.13) — процентиль был бы завышен. Сравнимы только дубли между собой. Прежнее число d5 Divano +0.874 — старым способом, не воспроизводится |
| `analysis/rasstoyanie_do_originala.py` | `<папка трека> [--only 1,2,5] --out <json>` | WSL python3 (только чтение json) | 17.09 на дублях трека №5 | **расстояние до оригинала по НАЗВАННЫМ осям**, в противовес CLAP. Вход — уже посчитанные `FULL_ANALYSIS.json` и `full_analysis_dN.json` (один код, одно окно — Л9). Оси собраны в три группы и **не сводятся в один балл** (мануал §4.10): `каркас` (темп, метр, тоника в полутонах, лад, скорость гармонии), `фактура` (HF, crest, dyn, varC, плотность, доля звучания), `характер` (жанровые головы trip hop/downtempo, mood-головы, пол). **Детерминирован**: одни входные json → одно и то же число. Оговорки в выходе: расстояние ≠ «зайдёт»; тональность сравнивается грубо (параллельные/относительные считаются разными); веса групп равные — это допущение, а не измерение |
| `analysis/blizost_k_originalu.py` | `--original <оригинал> --out <json> [--sluchayno] <дубль1> <дубль2> …` либо `--dir <папка>` | **только Windows-venv** `python.exe` (в WSL нет `laion_clap`) | 17.09 на 9 зашедших дублях трека №5 | **[К] 17.09.2026 СЛОМАН И ПОЧИНЕН В ТОТ ЖЕ ДЕНЬ.** По умолчанию теперь режим **детерминированных окон**: трек режется на ВСЕ непересекающиеся окна по 10 с, каждое эмбеддится через `get_audio_embedding_from_data`, векторы усредняются — случайности нет, покрыт весь трек. Проверка: два независимых прогона дали ПОБИТОВО одинаковые числа (0.8189 / 0.7817 / 0.7739). Старый способ остался под флагом `--sluchayno` и **непригоден для ранжирования** (журнал `CLAP_blizost_ne_vosproizvodima_20260917`): три независимых прогона N=8 дали РАЗНЫЙ порядок дублей; разброс одного файла между замерами ~0.10 больше разброса между файлами 0.077; два прогона одного файла дают между собой косинус 0.76 при межфайловых 0.745–0.822. Причина — недетерминированный случайный сегмент; вылечено окнами. **То же касается `core_proximity.py` (N=5)** — его прежние числа требуют перепроверки на повторяемость. Задумывался как: CLAP-близость каждого дубля к САМОМУ ОРИГИНАЛУ — ось мануала §4.10, единственная, что однажды совпала с ухом там, где DSP промахнулся (выбор уха = максимум CLAP 0.639, первый по DSP = 0.257). Эмбеддинг считается ТЕМ ЖЕ способом, что в `core_proximity.py` (та же модель, то же усреднение N прогонов) — иначе числа несравнимы (Л9). Печатает стабильность эмбеддинга и `различимо_прибором` по шуму ±0.06: разницу меньше шума читать как «неразличимо», а не как место в таблице. **Близость ≠ «зайдёт»** (закон №1) |
| `analysis/flamingo.py` | `<задание.json> --out <json> [--space nvidia/music-flamingo\|nvidia/audio-flamingo-next\|**обе**]` | WSL (+gradio_client) | 17.09 обе модели на оригинале трека №5; ветка `--space обе` прогнана на подложенных описаниях (без траты квоты) — оба файла и `_SVERKA.json` записаны, выдуманная длительность поймана | ходит через `hf_tokeny.py` (ротация ключей). **`--space` добавлен 17.09.2026** по просьбе Laimis: у второй, более новой модели NVIDIA сигнатура `/infer` та же (проверено `view_api`), поэтому она подключена параметром, а не копией скрипта — иначе числа двух моделей несравнимы (Л9). Сравнение на живом треке — `per_track/2026-09-17_emiliana_torrini_unemployed_in_summertime/analysis/flamingo/SRAVNENIE_MODELEY.md`: новая лучше про характер (жанр, место голоса в миксе, стилистические ориентиры), хуже про числа (длительность −64.4 %, выдуманный раздел структуры) |
| ↳ **`--space обе` — правило конвейера с 17.09.2026** | `--out analysis/flamingo/F.json --space обе` | | | по решению Laimis (`DEC_flamingo_two_models_always_compare_20260917`) трек проверяется **обеими** моделями всегда, где Flamingo вообще положен (исходник; победитель — при выделении ухом). Пишет `F_music_flamingo.json`, `F_audio_flamingo_next.json` и `F_SVERKA.json` с проверкой длительности по каждой. Сверка `SRAVNENIE_MODELEY.md` — отдельный обязательный артефакт руками. **Согласие двух моделей между собой вторым источником НЕ является** (закон №7): 17.09 обе одинаково назвали бас «поддерживающим», когда он нёс 50–52 % энергии |
| ↳ **`проверить_структуру()` — внешняя сверка длительности (17.09.2026)** | | | | прежняя версия сверяла заявленные тайминги с **заявленной же** длительностью и на ответе новой модели («81.25 с» при реальных 228.53) вернула «таймингов нет» — **закон №13**: сверка по тому же полю ничего не проверяет. Добавлена сверка с `ffprobe`; функция принимает второй аргумент `путь` и выдаёт `ошибка_длительности_проц` + вердикт `ДЛИТЕЛЬНОСТЬ ВЫДУМАНА` при отклонении > 10 % |
| `analysis/modern.py`, `full_analysis.py` | `FULL_ANALYSIS_WORK=per_track/<трек>/_tmp/fa python3 full_analysis.py <аудио> --role дубль|исходник|победитель [--no-flamingo только для дубля] --out <json>` | WSL | `--selftest` 10/10; beat_this на оригинале Divano 103.4 BPM 4/4 | токен — `env/.hf_token`; модели — `models` (`CLAP2_MODELS`); чекпоинт beat_this — `env/models` (`BEAT_THIS_CKPT`); рабочие файлы — вне tools/; allin1 не установлен |
| ↳ **две ловушки, найдены 16.09 на «Don't Go Away»** | | | | 1) **Flamingo внутри `full_analysis` ротацию ключей НЕ знает**: `modern.py` читает только `env/.hf_token` (hf1). При исчерпанной квоте блок падает с `AppError … ZeroGPU quota`, хотя рабочий ключ есть. Обход — гнать Flamingo отдельно: `tools/analysis/flamingo.py <задание.json> --out <json>` (он ходит через `hf_tokeny.py`; 16.09 отработал по hf2). 2) **`allin1` запускается с текущим cwd и кладёт демикс в `<cwd>/demix`** — при запуске из корня проекта это `demix`, против правила AGENTS.md «в корень ничего не класть». Сам allin1 папку за собой убирает, но полагаться на это нельзя: запускать из папки трека или заранее задать cwd |
| `liveness_test.py`, `tegi.py`, `context_handoff_audit.py` | — | — | — | старые пути только в справке/истории |

Намеренно оставлены ссылки на **clap** (данные, не переносившиеся в clap2): эмбеддинги библиотеки `embeddings_full.npy`/`files_full.json`, модели Essentia `music_features\models`, корпус `frag_mp3`.

## tools/journal — журнал (закон №8)

| скрипт | назначение | вход → выход | команда | состояние |
|---|---|---|---|---|
| `journal_append.py` | ЕДИНСТВЕННАЯ точка записи в `db/favorites_master.jsonl`: снимок → проверка всех строк → схема записи (type/id/created_at, id уникален, supersedes существует) → append → перепроверка (+1 строка, md5 до/после) | JSON-запись (файл или stdin) → строка в журнале + снимок `db/snapshots/favorites_master_snap_<ts>_<метка>.jsonl` | `python tools/journal/journal_append.py --record z.json --label <метка>`; `--selftest` (6 веток) | [К-clap2] самотест 6/6; боевой append `migration_B_20260915` сделан им |
| `journal_query.py` | вопросы к журналу: `id`, `type`, `track <подстрока>` (хроника), `prompt <подстрока>` («какой промпт для X» — вынимает поля с prompt/style/exclude/lyrics), `grep`, `types` | журнал → stdout | `python tools/journal/journal_query.py prompt divano` | [К-clap2] проверен на «какой промпт для Divano»: находит `DIVANO_suno_playlists_1-4_20260909 → SUNO_ПРОМПТ_ПОЛНОСТЬЮ` (Style 867/Exclude 209/лирика). **Дыра журнала:** Treblo-промпт Divano (`TREBLO_PROMPT.txt`) в журнале НЕ лежит инлайн — запись `DIVANO_treblo_20260907_batch1` ссылается на манифест; мост-запись — Сессия C |
| `context_handoff_audit.py` | инвентарь файлов (путь, размер, mtime, SHA-256) стандартной библиотекой; старые инвентари не перезаписываются | корень → `research/inventory_<дата>_*.json` | `python tools/journal/context_handoff_audit.py clap2 --out research\inventory_<дата>_full.json` | [К] 15.09 20:29–20:32 запущен на машине (venv): clap2 — 182 файла → `research/inventory_2026-09-15_full.json`; clap — 21 263 файла, 20.39 ГиБ, 0 ошибок, 2 мин 30 с → `research/inventory_2026-09-15_clap_source.json` |

## tools/treblo — Treblo

| скрипт | назначение | вход → выход | команда | состояние |
|---|---|---|---|---|
| `tegi.py` | **прибор тегов §2.12** (Л12/Л13/Л14): сопоставление файлов с записями API по манифесту (или «по хешу» для истории), цель (ядро/оболочка) из беспромптовых генераций, покрытие ядра k/N, чужая идиома, ворота, два свидетеля привязки (позиция относительная, длительность), стабильность тегов при одном промпте; шум (`2020s`) выбрасывается одним правилом | каталог `treblo_tracks.json` + `treblo_manifest.json` + `target.json`, папка `*_dN.ogg`, `--durations` → `tegi.json` (схема как у tegi.json от 14.08) | `python tools/treblo/tegi.py --katalog K --files per_track/<трек>/treblo --partiya <id> --durations DOWNLOAD_VALIDATION.json --out tegi.json`; `--selftest` | [К-clap2] **восстановлен по журналу tegi_treblo v1–v11**; самотест 28/28; боевой прогон на Divano (6 дублей, манифест из DOWNLOAD_VALIDATION.json): бед 0, ядро 2/7–3/7, чужой идиомы нет, ворота молчат, свидетели позиции 6/6, длительность ≤0.5 с, слабых 2 (d3, d4 — отрыв 0.17/0.5 с). Цель для прогона взята из журнала (ERA/Enae Volare, проект de766771) — ДОПУЩЕНИЕ, не измерение по Divano |
| `tegi_20260814_reference_output.json` | эталонный выход прибора от 14.08.2026 (копия `tegi.json`) — чтобы сверять схему и 28 имён веток | — | — | справочный файл |
| `skachat_dubli.py` | **выгрузка партии + манифест В МОМЕНТ скачивания** (§2.12, SERVICES_TREBLO §5): каталог проекта снимается через `tools/browser/cdp.py` (API требует cookie профиля), тела берутся с `cdn.treblo.com` напрямую из WSL (проверено: хост доступен), нумерация d1..dN — по `createdAt` генерации и `index` в паре (**Л14**: порядок массива API не хронологический). Отказывает, если хоть один трек не `SUCCESS`; существующие `.ogg` не перезаписывает | `--project <pid> --out per_track/<трек>/treblo --prefix <prefix>` → `dN.ogg`, `DOWNLOAD_MANIFEST.json`, `API_TRACKS_RAW.json` | `python3 tools/treblo/skachat_dubli.py --project 65d570c1-… --out per_track/2026-09-16_era_dont_go_away/treblo --prefix dga` | [К] 16.09 написан для партии «Don't Go Away» |
| `finalize_generations.py` | (Codex) декод скачанных ogg, sha256, длительность, `LISTEN.html`, `DOWNLOAD_VALIDATION.json` | `GENERATION_RESULTS.json` + ogg → `DOWNLOAD_VALIDATION.json`, `LISTEN.html` | запускался Codex из папки трека | [В] пути относительно папки трека |
| `record_selection.py` | (Codex) запись `reference_selection` после выбора уха (`SELECTION.json`) и подготовка SUNO-пакета | `SELECTION.json` → `PREPARATION.json`, журнал | из папки трека | [В]; **ловушка:** именно он 09.09 скопировал Treblo-промпт в SUNO байт-в-байт (план §1.4) |
| `browser_native.py`, `browser_step.py` | (Codex) шаги Playwright/CDP для Treblo/SUNO | — | — | [В] |

## tools/suno — SUNO

| скрипт | назначение | вход → выход | единицы/окно | состояние |
|---|---|---|---|---|
| `suno-album-saver/` (9 файлов) | Chrome-плагин записи плеера SUNO в WAV 48 кГц 16 бит (~40 МБ/трек, реальное время); `README.md` внутри — установка и команды `#sunosaver=…`, `postMessage({__sunoSaverCtl…})` | плейлист `/playlist/<id>` → `Downloads/Suno/<album>/NN_title.wav` | — | [В] как есть (v0.9.2 по плану §1.3); в `manifest.json` путей нет |
| `suno_artifact_bank.py` | банк покадровых признаков (шаг 50 мс) для локализации артефактов | WAV → `*.feat.npz` | шаг 50 мс | [В] |
| `suno_artifact_events.py` | точечные артефакты с временем и типом (прибор №1 артефактов) | `*.feat.npz` → события | — | [В] |
| `suno_artifact_probe.py` | покадровые признаки для поиска точечных артефактов | WAV → признаки | — | [В] |
| `suno_artifacts_check.py` | проверка WAV на артефакты и «песок» (HF) | WAV → `artifacts_check.json`, `ARTIFACTS_REPORT.md` | **единицы HF — проверить в коде до использования (ловушка % vs доля)** | [В] |
| `suno_compare_sets.py` | сравнение двух наборов WAV (обычный vs Max Mode) | 2 папки → таблица | одинаковые окна обязательны (Л9) | [В] |
| `suno_rank.py`, `suno_final_rank.py` | отбраковка/ранжирование WAV по техническим метрикам; итог по плейлистам | → `FINAL_RANK.json/.md` | ранжирование ≠ «зайдёт» (Л11) | [В] |
| `scan_wav.py` | НЕЗАВИСИМЫЙ детектор артефактов (numpy only, без librosa) — прибор №2, консенсус с №1 | WAV → `scan_<дата>.json`, `LISTEN_LIST` | — | [В] (`claude_scan`, 10.09) |
| `restore_suno_form.py` | (Codex) восстановление формы SUNO перед ретраем (preflight) | — | — | [В] |

## tools/analysis — анализ оригинала и дублей

| скрипт | назначение | пути (жёсткие, ПРАВИТЬ) | состояние |
|---|---|---|---|
| `analyze_audio.py` | (Codex) DSP-замеры оригинала: BPM/ключ, центроид, HF, стемы; Flamingo-описания read-only | относительно папки трека | [В] |
| `separate_audio.py` | (Codex) htdemucs без сети для 3 записей | кэш demucs | [В] |
| `flamingo_app_snapshot.py` | (Codex) клиент Music Flamingo (HF Space) — основа для `flamingo.py` по плану §1.2 | — | [В] |
| `flamingo.py` | (август) Music Flamingo через Gradio API, `--simple/--focus`, проверка галлюцинаций | `.hf_token`, `Downloads*.mp3` — контейнерные | [В] |
| `pianino_i_sloi.py` | **ворота рояля** (POL007) через стем `piano` htdemucs_6s: piano_к_вокалу (дБ), piano_доля, piano_пик; + слоёность вокала (MultiPitchKlapuri) | `…` — контейнерные | [В] — «единственный работающий слуховой прибор из четырёх» (план §1.2); считался потерянным, найден на диске |
| `melodicheskaya_logika.py` (№1), `pereklichka.py` (№4), `tembr.py` (№5), `opisanie.py` (автотеггинг Essentia), `proverka_priborov.py` (проверка приборов на вердиктах Laimis) | слуховые приборы августа; по плану §1.2 три из четырёх не прошли проверку на вердиктах — использовать только после `proverka_priborov.py` | контейнерные пути; `opisanie.py` → `music_features/models/*-discogs-effnet-1.json` | [В] |
| `stems_only.py` | блоки `стемы` и `вокал_стем` ТЕМ ЖЕ кодом, что `full_analysis.py` (импорт `STEM_CODE`/`VOCAL_CODE`/`find_stems`, не копия — Л9), но без повторного прогона остальных движков: разделение часто делается ПОСЛЕ основного прогона, а перезапуск full_analysis сжёг бы второй вызов Flamingo (суточная квота ≈ 1, POL005) | стемы в `$FULL_ANALYSIS_WORK/demucs_out/htdemucs/<база исходника>/` и `$FULL_ANALYSIS_WORK/sep/*(Vocals\|Instrumental)*.wav` → `--out <json>` с ключами `стемы`/`вокал_стем` | `FULL_ANALYSIS_WORK=per_track/<трек>/_tmp/full_analysis python3 tools/analysis/stems_only.py <исходник> --out <json>` | [К] 16.09 написан и прогнан на оригинале «ERA — Don't Go Away»: 4 стема + вокал-блок посчитаны. **Ловушка:** `find_stems` ищет папку по basename ИСХОДНИКА, а demucs называет её по канону `<md5>.44k` — папку надо переименовать, иначе «стемов не найдено» |
| `liveness_test.py` | «живость» и «цифровой песок» (HF%, джиттер, crest) | — | [В]; **HF в процентах** (память `hf-units-trap`) |
| `core_proximity.py` | CLAP-близость к ядру (taste_core_*.npy) | ядра из корня clap → теперь `db/cores/` | [В]; близость НЕ предсказывает «зайдёт» (AUC≈0.59, Л11) |
| `full_analysis.py`, `hear_full.py`, `analyzer.py`, `complexity.py`, `modern.py`, `db_tools.py` | полный анализ трека одной командой (мануал §9), 15 слуховых описателей, структурные метрики, головы Essentia | `modern.py` — токен через стейдж | [В] |

## tools/browser — канал к браузеру (CDP)

| скрипт | назначение | вход → выход | команда | состояние |
|---|---|---|---|---|
| `cdp.py` | **минимальный клиент Chrome DevTools Protocol** к профилю автоматизации (порт 9222): `list` (вкладки), `eval --url <подстрока> --js <код\|@файл>` (Runtime.evaluate с awaitPromise, результат JSON), `shot --url … --out <png>` (Page.captureScreenshot), `click --url … --x --y` (Input.dispatchMouseEvent — там, где `el.click()` не доходит). Зависимость одна: `websocket-client` (уже стоит) | вкладка профиля → stdout/png | `python3 tools/browser/cdp.py eval --url treblo.com --js @задание.js` | [К] 16.09 написан и отработал боевую партию Treblo на треке «Don't Go Away» (3 генерации, 6 дублей) |
| ↳ **зачем свой и три грабли** | | | | 1) **Почему свой:** канал Cowork `playwright__browser_run_code_unsafe` в Claude Code недоступен, playwright не установлен ни в python, ни в node, демон kimi-webbridge (127.0.0.1:10086) не отвечает — а порт 9222 из WSL виден. 2) **403 при handshake:** `websocket-client` шлёт `Origin: http://localhost:9222`, Chrome отвечает «Rejected an incoming WebSocket connection… use --remote-allow-origins». Лечится `suppress_origin=True`, а не правкой ярлыка Laimis. 3) **Координаты клика — CSS-пиксели, снимок — физические:** `devicePixelRatio = 1.25`, снимок 1920×842 при окне 1536×674. Координату со снимка делить на DPR, иначе клик уходит мимо (проверено: первый клик по «Create» не сработал). 4) **Кнопка ниже окна** (`Generate` на y≈1460 при высоте 674 — грабля Сессии E, три пустых клика): перед кликом `scrollIntoView({block:"center"})` и проверка `elementFromPoint`, что сверху именно она |

## tools/prompt — промпт и лирика

| скрипт | назначение | пути | состояние |
|---|---|---|---|
| `validate_package.py` | (Codex) самотест пакета: Style < 1000, Treblo-лирика без `[]`, 3-граммы против корпуса = 0, sha256 источника = анализу; **16.09.2026 — ворота авторства лирики:** обязательное поле `lyrics_author` (`lyricist_subagent:<id>` / `frozen_by_reference:<id>` / `historical_manual:<причина>`), пустое = отказ. Самотест **24/24** | `lyrics.csv` → теперь `db/lyrics.csv` (md5 06df492c… совпал) | [В]; это минимальная версия — по плану §1.2 слить с `build_*` (запреты, отрицания, POL006/007, кириллица, длины кодом) |
| `build_prompt_r001.py`, `build_lyrics_r001.py`, `build_batch2_r001.py`, `build_era.py`, `build_r2_libera.py` | сборщики пакетов августа с самотестом (запреты/отрицания/скобки/кириллица/3-граммы/длины) — те самые «build_*» из плана §1.2 (проверено по докстрингам) | `КОРПУС = lyrics.csv` — контейнерный | [В] |
| `make_prompts.py` | Style-промпт для каждого трека библиотеки из измеренных чисел | — | [В] |

## tools/queue — очередь

| скрипт | назначение | команда | состояние |
|---|---|---|---|
| `ochered.py` | следующий трек: по `db/queue/ochered_B.json` и журналу (`next` — треки без записей работы: queue_pick/generation_batch/ear_verdict/experiment/hearing…; `status`, `list`, `pick <поз> --out z.json` → запись `queue_pick` для `journal_append.py`) | `python tools/queue/ochered.py next` | [К-clap2] `next` → №3 «Jane Weaver - I Need a Connection» (№1 Enae Volare и №2 Divano — в работе), как и в плане §7 Сессия E |
| `reyting_pleylistov.py` | сводный рейтинг по 5 плейлистам (формула B) → `reyting_pleylistov.json`, `ochered_B.json` | `BZ = bazaznaniy` → теперь `knowledge/playlists/` | [В]; считался потерянным — найден на диске |

## skills_src — скиллы аккаунта

| скрипт | назначение | команда | состояние |
|---|---|---|---|
| `skills_src/pack_skills.py` | упаковка скилла из `skills_src/<имя>/` в `.skill` (zip, формат аккаунта), проверки (SKILL.md, name = папке, description ≤ 1024, без кэшей/секретов); `diff` против эталона `_account_<YYYY-MM-DD_HH-MM>/`; `--selftest` — пересборка всех = эталон (осмыслен до правок) | `python skills_src/pack_skills.py <имя>` / `--all` / `diff <имя>` / `--selftest` | [К] 15.09: до правок selftest 6/6 = аккаунт; собраны 6 правленых в `_build/` |

## env

| файл | назначение | состояние |
|---|---|---|
| `check_env.py` | проверка окружения: venv по `VENV_PATH.txt` (импорт numpy/librosa/soundfile/torch/laion_clap/essentia/demucs версиями), ffmpeg, пути db/*, токен (не печатает), плагин, профиль Chrome, модели Essentia, самотесты tegi/journal_append → `env/check_env_<ts>.json` | [К] 15.09 20:31 на машине (`python.exe env\check_env.py`): обязательных НЕТ 0; + WSL-блок (essentia, модель effnet); НЕТ — профиль Chrome, beat_this (необязательные); отчёт `env/check_env_20260915_203133.json` |
| `VENV_PATH.txt` | `python.exe` — решение Сессии B: пока свой venv не создаётся | [П] |
| `requirements.txt`, `requirements.in` | копия из clap (июль 2026) — до создания своего venv | [В] |

## archive/tools_misc (не входят в ежедневный цикл, но нужны для чтения истории)
`dedup.py`, `upsert_track.py`, `gen_report.py`, `tablica_dublei.py`, `podstavit_flamingo.py` — [В].

## Не перенесено (решение Сессии B)
`_p2_*.py`, `_solane_pick.py`, `seluna_*`, `acemusic_*`, `mailbox.py`, `embed_*.py`, `drift_*.py`, `clap_test.py`, `diagnose*.py`, `vintage_sampler_vox*`, `vkus_*.py`, `zapis_*.py`, `an_*.py`, `music_features/extract_*`, `calibrate.py`, `cluster_taste.py`, `classify_cores.py` — ветки Seluna/ACE/эмбеддинги библиотеки/старые оценки; по карте миграции → `archive/` при построчной сверке (Сессия B-2 или D), не в `tools/`.

## YuE2 — локальная генерация музыки (env/yue2cpp)

**Перед правкой промпта читать `reports/YuE2 промптинг и каверы.md`.** 01.11 потерян час на рычаги, которые по замерам не работают.

Рычаги по убыванию силы: **партитура** (ноты, регистр, `Q:`, `K:`, метки `% label`) → **структура лирики** (число блоков и строк — решает длину) → **seed** → `style` → `cfg_scale`.

| вопрос | чем управлять | чем НЕ управлять |
|---|---|---|
| кто поёт (муж./жен.) | регистр линии `V: Vocal`: `tools/abc/oktava_vokala.py score.abc 1` (вокал звучит октавой НИЖЕ написанного) | тегами стиля — «a fight: coin-flip takeovers, wobble, garbled words» |
| темп, тональность | `Q:`/`K:`/`M:` в партитуре | словами в стиле (замер: написано 57 BPM / D♭ → вышло `Q:1/4=120`, `K:C`) |
| длина песни | число слогов и блоков лирики | ничем иным; лишняя лирика прокручивает партитуру заново (до 4.19×) |
| запрет чего-либо | `negative_style` **вместе с** `negative_lyrics: true` | `negative_style` сам по себе: 0.095 против 0.093 у пустой ветки |
| качество | перебор seed (best-of-8: 6.73 → 6.96) | `cfg_scale` (официально только 1.2, «not a guaranteed quality improvement») |

- `cot`: `full` при аккордовых символах в партитуре (случай Баха), `melody` — только со снятыми аккордами.
- `--steps 32` (дефолт 16 — вдвое меньше референса).
- **Проверка гипотезы за 2–3 минуты вместо 30:** `ar --max-semantic 500` → `nar` → `vae` даёт 20 с звука; тембр и дикция слышны (`env/yue2cpp/proverka10.sh` — образец).
- Контекст печатается строкой `context:` за 3 с; при `cfg_scale != 1` поднимаются 3 слота (KV 3.55 ГиБ), и 11069 ток/слот проходит только при закрытом браузере. `cfg_scale 1.0` = 1 слот, KV 1.18 ГиБ.
- Запуск из msys2 с `/mingw64/bin` в PATH, иначе bash отдаёт 127.

## tools/abc — партитура для YuE2

| прибор | что делает |
|---|---|
| `sobrat_partituru.py` | **главный**: ноты MuScriptor + сетка/аккорды/тональность SheetSage2 + число слотов и слоги ручной расшифровки → `score.abc` в диалекте YuE2 и `lyrics.txt` с инвариантом «токен на ноту». Квантует через кусочно-линейную карту `beat.lab` (не формулой `секунды × BPM`), режет длительности на множители закрытого списка с таем, ставит метки секций на тактовые черты, разводит лирику по блокам. Ключи: `--setka` (единиц 1/32 в шаге, по умолчанию 2 = 1/16), `--sdvig 12` (YuE2 поёт октавой ниже написанного), `--sekcii`, `--temp`, `--metr`, `--kluch`. Ключи `--slit-unisony`, `--spasat`, и прореживание (по умолчанию выключено) — **по замерам портят мелодию**, оставлены для повторяемости измерений. |
| `sverit_lirku.py` | независимая проверка шага 9: читает `score.abc` и лирику, считает ноты по меткам секций против токенов по блокам, падает на первом расхождении. Тай-цепочка считается одной нотой. Рассогласование здесь не даёт ни ошибки, ни предупреждения — только плохое пение. |
| `vysoty_vokala.py` | ноты линии `V: Vocal` с временем и реально звучащей высотой (октавой ниже написанного). |
| `oktava_vokala.py` | октавный сдвиг только линии `V: Vocal` с проверкой каждой ноты. |
| `midi_v_partituru.py` | простой MIDI → ABC формата YuE2 (читает ноты **в долях**, не в секундах). |

Три обязательных проверки собранной партитуры (порядок важен, первая стоит десять секунд и в прошлый раз её отсутствие стоило девяти прогонов):

```bash
abc2midi score.abc -o p.mid && fluidsynth -ni -F p.wav /usr/share/sounds/sf2/FluidR3_GM.sf2 p.mid   # 1. озвучить и послушать
python3 tools/abc/sverit_lirku.py score.abc lyrics.txt                                              # 2. токенов = нот
python3 tools/analysis/sravnit_melodii.py score.mid etalon.mid --dorozhka 1                         # 3. интервалы
```

`abc2midi` не установлен в системе — распаковывается из пакета без установки:
`apt-get download abcmidi && dpkg-deb -x abcmidi_*.deb <куда>` → `<куда>/usr/bin/abc2midi`.

## Ремонт конвейера, шаг 0 (13.11.2026) — `REMONT_KONVEYERA.md`

| скрипт | команда | среда | проверка | итог |
|---|---|---|---|---|
| `baza/arbitr.py` | `python3 tools/baza/arbitr.py <папка трека>...` (печатает арбитраж); как модуль — из `izvlech.py` и `progon.py` | WSL python3, только чтение JSON | самотест `tools/baza/test_arbitr.py` 38/38; прогон по 260 | голос — голосование 4 судей; темп — 3 уровня с кратностью; тональность/лад/размер — большинство; согласие нот без пар «партитура <путь> партитура»; Flamingo — один свидетель |
| `analysis/sloi.py` | `python3 tools/analysis/sloi.py <папка стемов htdemucs_6s> --out sloi.json [--uvr <вокал UVR.wav>]` | WSL python3 (numpy, soundfile) | самотест `tools/analysis/test_sloi.py` 6/6 на синтетике; стемы Divano (10 с) | кривые стемов окнами 1 с и события «вход / уход слоя»; шаг `sloi` драйвера |
| `baza/dosschitat_librosa.py` | `python3 tools/baza/dosschitat_librosa.py --vse-pustye` или `<папка трека>...` | WSL python3 + ffmpeg, аудио из библиотеки | 29 треков из 369 | досчитывает только пустой блок librosa в `full_analysis.json`; прежний файл — `_to_delete/bak_131126/full_analysis_librosa/` |
| правки | `progon.py` (est_golos, шаг sloi, непустой SheetSage2 в сверке, свидетель по смеси без голосовых), `izvlech.py` (поля арбитража), `full_analysis.py` (`bpm_сетки_точный`, код возврата блока), `puls_i_roli.py` (перескок уровня), `flamingo.py` (бриф без подсказок), `env/kaggle/flamingo_baza/sobrat.py` (счёт окон) | | | прежние версии — `bak_131126` |
| `analysis/manera_golosa.py` | `python tools/analysis/manera_golosa.py <вокал UVR.wav> --out manera_golosa.json [--krivaya f0.npz]` | venv `pilot` (swift-f0 0.3.0, scipy) | самотест `test_manera_golosa.py` 6/6; 8 треков пилота | вибрато, прямой тон, скольжения, фразы, регистр по SwiftF0 |
| `analysis/priznaki_melodii.py` | `python tools/analysis/priznaki_melodii.py <мелодия.mid> --out priznaki_melodii.json` | venv `pilot` (melody-features 1.3.3) | 8 треков пилота | 232–235 признаков мелодии; MIDI сводится к верхнему голосу |
| `analysis/pilot_slushat.py` | `python3 tools/analysis/pilot_slushat.py` | WSL python3 | 8 треков | страница `baza/_pilot/SLUSHAT.html` для проверки слоёв ухом |
| `env/kaggle/pilot/sobrat.py`, `doma_stemy.py` | `sobrat.py pilot-001 [--tolko-songformer] [--mikhails26]`; `doma_stemy.py` | Kaggle / WSL | собран, не запускался (квота) / 8 треков дома | ноутбук пилота (стемы, слои, SwiftF0, SongFormer) и домашний вариант |
| `analysis/opisanie_po_chastyam.py` | `python3 tools/analysis/opisanie_po_chastyam.py baza/<трек>...` | WSL python3 | самотест `test_opisanie_po_chastyam.py` 4/4; 8 треков; сверка с ухом Divano 15/19, Pie Jesu 9/9 границ | описание трека по частям → `OPISANIE_PO_CHASTYAM.md|.json` (шаг 2 ремонта) |
| `analysis/chto_v_dorozhke.py` | `python3 tools/analysis/chto_v_dorozhke.py <дорожка.mp3>... --imena … --out …json` | WSL python3, ключи Gemini | 29 дорожек 8 треков | Gemini называет, что на отдельной дорожке; один ответ — не название (выдумывает на классике, нестабилен) |
| `env/kaggle/pilot/sobrat2.py` | `sobrat2.py pilot-002` → push на ealexina | Kaggle T4 | 8 треков, 2.9 ч | разделение голосов: BS-1297, Fullness, солист/хор, муж./жен., без эха |
| `analysis/pasport_i_promt.py` | `python3 tools/analysis/pasport_i_promt.py baza/<трек>...` | WSL python3 | самотест `test_pasport_i_promt.py` 7/7; Divano, Pie Jesu | паспорт трека (8 строк) и проза для Treblo из описания по частям + `SOSTAV.json` → `PASPORT_I_PROMT.md|.json` |
| `prompt/validate_package.py` (22.11.2026) | новое: `--slova-laimis <DEC_…>` и `lyrics_author: "laimis:<DEC_…>"` — слова дал Laimis по записанному решению; 3-граммы считаются и пишутся в отчёт, но не валят | WSL | самотест 29/29 | отступление от закона №2 только по решению в журнале |
| `abc/slova_uha_na_noty.py` | `python3 tools/abc/slova_uha_na_noty.py --abc score.abc --midi мелодия.mid --razmetka RAZMETKA_UHA.json --vyhod lyrics.txt` | WSL python3 | самотест `test_slova_uha_na_noty.py` 5/5; Divano 365/365, Pie Jesu 218/218 (sverit_lirku) | слова уха по слогу на ноту; распев гласной; строки «~» (эхо/подголосок) не на основную мелодию |

| `abc/mxl_v_abc.py` (26.11.2026) | `python3 tools/abc/mxl_v_abc.py <mxl> --vyhod DIR --partii Soprano,Women --tolko-pervaya-s-doli 167 [--oktava 1] [--hvost 1]` | WSL python3 (music21, abc2midi) | Pie Jesu: 142/142 нот солистки и 48/48 женщин до финала, две сверки (abc2midi и правило ACE «знак на ноту») | точная партитура YuE2/ACE прямо из MusicXML: размеры inline `[M:]`, темп партитуры, аккорды полными именами, слоги из-под нот; **ACE с ней спела Pie Jesu «почти как оригинал»** |
| `abc/abc_dlya_ace.py` (26.11.2026) | `python3 tools/abc/abc_dlya_ace.py score.abc score_ace.abc` | WSL | ноты и аккорды не меняются (проверка) | смена размера отдельной строкой `M:` (запись самой ACE); не обязательна — ACE читает и inline `[M:]` |
| `abc/slova_ace_po_sekciyam.py` (26.11.2026) | `python3 tools/abc/slova_ace_po_sekciyam.py lyrics_yue2.txt obrazec.txt > lyrics_ace.txt` | WSL | Pie Jesu, Divano | слоги YuE2 → целые слова и строки по частям партитуры для ACE v1.1 |
| `analysis/sverka_s_partituroj.py` (26.11.2026) | `python3 tools/analysis/sverka_s_partituroj.py score.abc krivaya.npz --sdvig -12` (кривая — `manera_golosa.py --krivaya`) | WSL | ACE q2gp 94 %, оригинал 78 % (хор с мужчинами) | доля нот партитуры, спетых точно, темп, где кончилась партитура; **не оценка качества на слух** (YuE2 с 94 % забракован ухом) |
