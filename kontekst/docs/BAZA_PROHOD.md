# BAZA_PROHOD.md — массовый проход всей фонотеки (регламент для агента)

**Решение Laimis 03.11.2026.** Собрать о каждом треке как можно больше знания — приборами и головами, так же,
как разбирали Largo, — **без генерации**. YuE2, Treblo и Suno запускаются только тогда, когда Laimis сам
возьмётся за трек. Цель — база, по которой Laimis потом анализирует свой вкус и делает промпты под «острова вкуса».
Память агента: `massovyy-prohod-bazy`.

Laimis запускает агента сам. Агент, открыв сессию с задачей «продолжай базу», делает ровно это:

## 1. Посмотреть состояние

```bash
cd clap2
python3 tools/baza/progon.py status --s 0 --n 30      # ✓ готово, – не нужно, К ждёт квоты, ✗ ошибка, · не начат
ps aux | grep '[p]rogon.py'                            # не запущен ли уже
tail -n 20 _logi*.log
```

## 2. Запустить машинную часть (если не идёт)

```bash
nohup python3 tools/baza/progon.py cpu   --s <с какой позиции> --n <сколько> > baza/_logi/cpu_<дата>.log 2>&1 &
nohup python3 tools/baza/progon.py kvoty --s 0 --n <до куда дошёл cpu> --zhdat > baza/_logi/kvoty_<дата>.log 2>&1 &
```

- `cpu` — тяжёлые шаги строго по одному (MuScriptor large берёт ~11 ГБ — всю память WSL). Час–полтора на трек.
- `kvoty` — Flamingo (обе модели, 6 ключей HF с ротацией) и Gemini (слова/слоги). Лёгкий, сеть. Квота кончилась —
  шаг «К», процесс ждёт 30 мин и пробует снова, **cpu не останавливается**.
- Упавший шаг (✗) сам не повторяется. Прочитать причину (`status`, `baza/<трек>/progon.log`), устранить,
  затем `cpu --tolko <шаг> --povtor` (или `kvoty --povtor`).
- Список треков — `SPISOK.json` (2562 уникальных, дубли по пометке и по sha256 пропускаются).
  Порядок: пройденные раньше (per_track) → очередь плейлистов → остальная библиотека по рангу.

## 3. Машинные шаги (драйвер `progon.py`)

| шаг | прибор | выход в `baza/<ранг>_<имя>/` |
|---|---|---|
| istochnik | sha256, длительность | `istochnik.json` |
| stemy | htdemucs 4, htdemucs_6s, UVR MDX Voc_FT; доли энергии; есть ли голос | `stemy.json` |
| full_analysis | beat_this, librosa, Essentia-головы, MAEST, allin1, 5 профилей тональности, аккорды, вокал-стем f0 | `full_analysis.json` |
| opisanie | автотеги Essentia (жанр 400, инструменты, mtt, настроение) | `opisanie.json` |
| logika | возврат темы, повторяемость, тональный центр | `melodicheskaya_logika.json` |
| pianino | рояль и слоёность вокала (6 стемов) | `pianino_i_sloi.json` |
| pereklichka | перекличка голосов | `pereklichka.json` |
| puls | ровность пульса, роли по фазе | `puls_i_roli.txt` |
| sheetsage2 | мелодия, аккорды, тональность, ABC | `sheetsage2/` |
| crepe | спетая мелодия из вокального стема | `crepe/melodiya.mid` |
| muscriptor_vokal | MuScriptor **large** по вокальному стему | `muscriptor/vokal_large.mid` |
| muscriptor_smes | MuScriptor **large** по смеси — все голоса | `muscriptor/smes_large.mid` |
| dvizhenie | громкость, атаки, центроид окнами 10 с (по смеси; по стемам — если они ещё есть) | `dvizhenie.json` |
| sloi | **с 13.11.2026:** кривая каждого стема htdemucs_6s окнами 1 с, события «вход / уход слоя», вокал UVR вторым свидетелем (`tools/analysis/sloi.py`). Идёт до uborka | `sloi.json` |
| sverka_not | согласие свидетелей по интервалам → уровень доверия | `sverka_not.json` |
| flamingo | Music Flamingo + Audio Flamingo Next, один промпт | `flamingo/standart_*.json` |
| gemini | что поёт ведущий голос: слова/слоги по фразам, 2 прохода | `gemini/out_t0.txt`, `out_t0.5.txt` |
| uborka | стемы и WAV удаляются (~1 ГБ), остаются JSON/MIDI/ABC/тексты | — |
| svodka | плоские признаки для анализа базы | `SVODKA.json` |

**Голос есть/нет — с 13.11.2026 голосованием** (`arbitr.py`, `golos()`): UVR ≥ 5 %, vocals
htdemucs_6s ≥ 8 %, голова Essentia voice > 0.5, Flamingo (обе модели — один судья). Голос есть, если «за» не меньше
половины высказавшихся судей или UVR ≥ 5 %. Поле `stemy.json → _golos.est_golos` — по-прежнему ответ одного UVR;
решает `progon.est_golos`. Шаги crepe, muscriptor_vokal, gemini с отметкой «пропущено» драйвер пересматривает сам,
если голосование нашло голос. **Темп, тональность, лад, размер, согласие нот** в `SVODKA.json` — тоже через `arbitr.py`
(поля `temp_*`, `ton_*`, `razmer*`, `soglasie_*`); ремонт описан в `REMONT_KONVEYERA.md`.

MuScriptor — **только large** (решение Laimis). Демо muscriptor.kyutai.org работает на **medium** (проверено 04.11.2026) — для базы не годится: по смеси теряет инструменты и голос, верх смеси совпадает с large на 16–42 %. Клиент `tools/baza/muscriptor_web.py` — только для быстрых проб. Без голоса (`stemy.json → _golos.est_golos=false`) шаги
crepe, muscriptor_vokal, gemini помечаются «–».

Расшифровка слов оригинала (`gemini/out_t0.txt`, `out_t0.5.txt`) **хранится** — для будущего анализа текстов
(решение Laimis 04.11.2026). Закон №2 действует на генерацию: свой текст под YuE2/Suno, 3-граммы против оригинала = 0.

**Починка приборов 04.11.2026** (после пилота; копии старых версий — `_to_delete/bak_041126/`):
- `melodicheskaya_logika` — `повтор_*` был ≈0.25 у всех по построению (порог = 25-й процентиль самого профиля).
  Теперь фон — тот же ряд, перемешанный блоками по 1 с; порог 5-й процентиль. Divano/Jane 0.73 … Largo 0.26.
- `pereklichka` — «вокала 100 %» у инструментальных: порог тишины был от максимума самого стема vocals.
  Теперь окно — голос, если доля вокала в энергии смеси ≥15 %.
- `pianino_i_sloi` — MultiPitchKlapuri всегда даёт 2 высоты (синтетика 1–4 ноты → 2). Заменён на basic-pitch
  (синтетика 1/2/3/4 → 1/2/3/4). MuScriptor на вокальном стеме для слоёв не годится (Largo: 8 голосов → одна линия).
- `full_analysis` вокал-стем — вибрато v2 по выдержанным нотам (старое: 3.0–3.4 Гц у всех). Синтетика 5.5/6.5 Гц → 5.55/6.48.
- `izvlech` — без голоса (`est_golos=false`) признаки голоса, переклички, слоёв и `ess_gender` = None;
  старое вибрато и Klapuri в сводку не берутся; `fa_vibrato_*` (по смеси) отключены.

## 4. Шаги агента (машина их не делает)

Делать для треков, где машинные шаги уже готовы. Отметка — файл `baza/<трек>/.shagi/<шаг>.json`
со статусом `gotovo`.

1. **flamingo_voprosy** — прочитать `full_analysis.json`, `stemy.json`, `sverka_not.json`, стандартные ответы Flamingo;
   составить 4–8 своих вопросов про то, чего приборы не берут (кто поёт низ, сколько слоёв, артикуляция, зал,
   откуда взялся инструмент, который назвал один прибор и не назвал другой) и задать **обеим** моделям одним текстом:
   ```bash
   python3 tools/analysis/flamingo.py <zadanie.json> --out baza/<трек>/flamingo/voprosy.json --space обе --vopros "<текст>"
   ```
   Audio Flamingo Next по опыту точнее; вторым источником согласие двух моделей **не считается** (закон №7).
   **Вопросы — по одному, коротко, с «Answer yes or no first, then … in one sentence»** (Divano 04.11.2026:
   список из 8 вопросов модели не держат — Next отрицал голос, Music Flamingo рассуждал по тексту; по одному
   вопросу обе верно услышали голос). Каждый вопрос — отдельный вызов `--vopros`, файл `korotkijN_*.json`.
   Сверка ответов с приборами — `flamingo/VOPROSY_SVERKA.md`.
2. **poisk_partitury** — искать самому всегда, даже если Laimis что-то прислал (он присылает редко — это трудно).
   **Только то, что бесплатно скачивается и открывается.** Источники не только MuseScore: открытые каталоги
   («Index of» на серверах с MIDI-коллекциями), IMSLP, CPDL (хоровое), Mutopia, freemidi/bitmidi/midiworld,
   kunstderfuge, архивы форумов и университетов, GitHub-коллекции MIDI.
   Запросы — не «на уровне чайника», а операторами и всеми вариантами написания имени файла, например:
   `intext:"Index of" (era-divano OR era_divano OR divano-era OR divano_era OR "Era_-_Divano" OR "Divano_-_Era") (mid OR mxl OR musicxml)`,
   `filetype:mid "divano"`, `inurl:midi "nights in white satin"`, `site:cpdl.org`, `site:imslp.org`;
   **FTP-серверы**: `inurl:ftp (era-divano OR era_divano OR divano-era OR divano_era) (mid OR mxl OR musicxml)`.
   **Google Dorking** (требование Laimis 04.11.2026). Набор дорков, ИМЯ = все варианты написания
   (`era-divano OR era_divano OR divano-era OR divano_era OR "Era_-_Divano" OR "Divano_-_Era"`):
   - `intitle:"index of" (ИМЯ) (mid OR mxl OR musicxml OR kar)` и `intext:"Index of" (ИМЯ) (mid OR mxl OR musicxml)`
   - `inurl:ftp (ИМЯ) (mid OR mxl OR musicxml)`
   - `filetype:mid (ИМЯ)`, `ext:mxl (ИМЯ)`, `ext:musicxml (ИМЯ)`, `ext:kar (ИМЯ)`
   - `inurl:midi (ИМЯ)`, `inurl:mid (ИМЯ)`
   - `site:cpdl.org`, `site:imslp.org`, `site:mutopiaproject.org`, `site:bitmidi.com`, `site:freemidi.org`,
     `site:midiworld.com`, `site:mididb.com`, `site:midis101.com`, `site:github.com (ИМЯ) mid`
   - без операторов каталога: `(ИМЯ) (mid OR mxl OR musicxml OR midi)`
   Найденный ОТКРЫТЫЙ каталог MIDI (как storth.com/midi, 852 файла) — сверить целиком со всей библиотекой
   (SPISOK.json), а не только с текущим треком: 04.11.2026 так одним каталогом нашлись MIDI для 16 треков.
   Многодорожечный MIDI → `tools/baza/midi_v_kandidaty.py ВХОД.mid ПАПКА ПРЕФИКС` (каждая нотная дорожка —
   кандидат; формат 0 делится по каналам); мелодию выбирает sverka_not по совпадению с записью.
   Порядок для каждого трека: 1) `intext:"Index of" (варианты имени) (mid OR mxl OR musicxml)`;
   2) `inurl:ftp (варианты имени) (mid OR mxl OR musicxml)`; 3) варианты имени без операторов каталога;
   4) название + (bitmidi OR freemidi OR midiworld OR "free midi"); 5) MuseScore/CPDL/IMSLP.
   Встроенный WebSearch операторы игнорирует — искать Google в браузере (CDP). **Не чаще одного запроса в 30–60 с**:
   при частых запросах Google ставит капчу (04.11.2026 — на пятом запросе подряд); капчу не обходить, ждать.
   Многодорожечный MIDI: мелодию вынуть `tools/baza/dorozhka_iz_midi.py ВХОД.mid НОМЕР ВЫХОД.mid`, полный файл —
   `*.mid.ref`. Аккорды (Ultimate Guitar и т.п.) — второй свидетель гармонии, `partitura/akkordy_*.txt`.
   Записать `partitura/POISK.json` (что искали, какими запросами, что нашли, что платно).
   Свободный MIDI/MusicXML — положить `partitura/*.mid` и перезапустить `cpu --tolko sverka_not --povtor`.
   **Платное не покупать** — кандидаты в POISK.json, решение за Laimis.
   Ноты от Laimis или из сети — часто другая версия, аранжировка (гитара, фортепиано, хор вместо оригинала),
   импровизация, с шуточными словами. Из них берётся **только мелодия** (высоты, интервалы). Состав, регистр,
   фактура, бас и слова — только со звука. Доверие к нотам меряет `sverka_not`: ≥50 % интервалов со свидетелем
   со звука — «подтверждена записью» (память `noty-priblizitelnye-doverie-meryat`). Повторы music21 часто не
   разворачивает — развернуть вручную по знакам и сверить длину с записью; в `partitura/ISTOCHNIK.md` записать
   откуда ноты, состав аранжировки, порядок тактов и что из них НЕ брать.
2а. **chernovik_abc** (машинный, дома, секунды; решение Laimis 05.11.2026) — `python3 tools/baza/chernovik_abc.py baza/<трек>`
   (или `--vse`): черновик партитуры YuE2 по SheetSage2 → `yue2_chernovik/score.abc`, слова-заглушка «la»,
   `PARAMS.json` с флагами СПОРНО (ключ SS2 против профилей записи, темп SS2 против full_analysis, длина > 360 с,
   неполный первый такт). Ухом не проверено. Запускается скриптом слияния после каждой партии Kaggle.
3. **zagotovka_yue2** — только когда Laimis берёт трек (05.11.2026: для всей базы не делать) — после gemini: партитура ABC (`tools/abc/sobrat_partituru.py`, ключ из анализа!),
   СВОЙ текст под число слогов фраз (3-граммы против `db/lyrics.csv` = 0, закон №2), style, JSON для yue2.cpp.
   **Не запускать.**
4. **annotaciya** — `ANNOTACIYA.md`: музыка простыми словами, роли голосов, форма, что приборы сказали
   противоречиво, уровень доверия к партитуре.

## 5. Доверие

Партитура массового прохода — **черновик**: `sverka_not.json → doverie`. Ухом Laimis не проверено. Когда Laimis
возьмётся за трек, доверие поднимается вместе с ним (слои озвучить, сверить ухом — память `sloi-proveryat-uhom`).

## 6. Анализ базы

```bash
python3 tools/baza/analiz_bazy.py --out ANALIZ.md
```
Сравнение любимого (позиции в плейлистах) с остальным, мелодический словарь, гармония, форма, голос,
острова вкуса (кластеры/ядра), надёжность приборов.

## 7. Конец сессии

Отчёт в `SESSION`, строка в `docs/PROJECT_CONTEXT.md` и `docs/CONTEXT_INDEX.md`: сколько треков
прошли, где остановились (позиция в SPISOK), что упало и почему.

## 7. Kaggle — машинная часть базы (с 05.11.2026, решение Laimis: дома тяжёлое не считать)

Все шаги `progon.py cpu` (istochnik … svodka, без Flamingo/Gemini — они дома на квотах) идут на Kaggle 2×T4.
Генерации нет. Дома после слияния — только `progon.py kvoty` и `tools/baza/chernovik_abc.py`.

**Датасеты (приватные, laimisilens; учётке mikhails26 открыт просмотр):** `clap-tools` (tools.tar.gz — Kaggle сам
распаковывает в `tools/`; модели: beat_this, MAEST, головы Essentia, UVR `uvr__*`), `muscriptor-large` (gated на HF),
`clap-audio-00…08` (аудио плоско `r<ранг 4 цифры>.mp3`, MANIFEST.json). Ключей и токенов в датасетах нет.

**Скрипты (`env/kaggle/`):**
| скрипт | что делает |
|---|---|
| `sobrat_analiz.py <папка> <имя> --ranki … --audio … [--potokov 2] [--zamok] [--uchetka]` | ноутбук партии: 4 среды через uv (основная py3.10 как дома + torch CUDA; allin1 py3.10 torch 2.1.2 + natten 0.14.6, собирается из исходников под CPU — колёса shi-labs недоступны, сертификат истёк; SheetSage2 py3.11 по пинам; audio-separator[gpu] 0.47.0), MuScriptor через обёртку `uvx` с HF_HUB_OFFLINE; два рабочих потока по картам (CUDA_VISIBLE_DEVICES 0/1) из общей очереди; замер пика ОЗУ/GPU/диска; стоп новых треков после 10.5 ч; `_tmp` каждого трека стирается сразу |
| `ochered_analiz.py <имя> --ranki … --audio … [--uchetka avto]` | push → ждать → скачать → проверить (папок = рангов, отметки читаются) → архив `vyhod/<учётка>__<имя>_v<N>.tar.gz` + sha256 → слияние → `chernovik_abc.py` по каждому треку; лог `vyhod/SLIYANIE.log`. **Push запрещён, если вывод прошлой версии этого ноутбука не скачан и не проверен** (вывод затирается следующим push) — каждой партии своё имя (`analiz-001`, …). `avto` — учётка со свободным слотом (по 2 GPU-сессии на учётку; вторая — `KAGGLE_CONFIG_DIR=acc2`, ключ не печатать) |
| `slit_analiz.py <out>` | слияние в `baza/`: шаги, готовые дома, не затираются; пути Kaggle переписываются; `--suho` — показать без записи |
| `sverit_analiz.py <kaggle_трек> <дом_трек>` | сверка признаков SVODKA, мелодий MIDI и времени шагов |

Правки инструментов (умолчания — домашние): `progon.py` читает `CLAP2_KOREN/BAZA/SPISOK/AN/SS2_PY/UVR/UVR_MODELI/MUSCRIPTOR_DEVICE`;
`sheetsage2.py` — `SS2_REPO`, `SS2_DEVICE`; `opisanie.py` — `CLAP2_MODELS`; `melodiya_iz_zvuka.py` — `CREPE_DEVICE`.
basic-pitch тянет `tflite-runtime`, несовместимый с numpy 2 — в ноутбуке удаляется (дома его нет, берётся ONNX).

**Сверка с домом (05.11.2026, Divano + Torrini, двухпоточно):** MuScriptor по смеси — 1275/1275 и 1275/1248 нот,
онсеты 100 %; по вокалу Divano — тождественно, Torrini 639 против 555 нот (тихий вокальный стем, 5.9 % энергии —
GPU-арифметика сдвигает распознавание; стем UVR тот же, доля вокала совпала до сотых). SheetSage2 — интервалы 97–99 %,
сетка чуть другая (известно с 05.11: темп 103 vs 105). crepe — интервалы 98 % (Divano), 81 % (Torrini). SVODKA:
совпало ±2 % 99/123 и 105/123 признаков; расходятся — то, что дома взято из купленных нот/Flamingo/Gemini
(их на Kaggle нет по построению), разметка allin1 (Divano: третий сегмент chorus↔verse), мелкие доли стемов 6s.

**Время (T4, двухпоточно):** установка сред 10–19 мин на сессию; трек ≈36 мин на карту (full_analysis 10–11,
стемы 9–10, MuScriptor вокал 7–8 + смесь 4, logika 1.5, SheetSage2 1.5, crepe 0.5) → ≈18 мин сессии на трек.
Пик: ОЗУ 8.5 ГБ из 31, GPU 11.3 ГБ на карту, диск рабочий 2 ГБ — замок MuScriptor не нужен.
Партия ≈30 треков на ноутбук (10.5 ч); 30 GPU-ч/нед на учётку ≈ 95 треков, две учётки ≈ 190 треков/нед.
