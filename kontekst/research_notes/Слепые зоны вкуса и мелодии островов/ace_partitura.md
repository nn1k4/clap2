# ACE Music v1.1 Preview по партитуре ABC: точная спецификация и уроки проекта

Источники: навыки MCP-сервера ace-music (`get_skill` score-format / lyrics / cover, прочитаны 28.11.2026), схема инструмента `create_song` (загружена через ToolSearch, НЕ вызывалась), `get_account` (28.11.2026), файлы проекта clap2 (пути ниже), память агента. Кредиты не тратились.

Обозначения источников:
- [skill score-format] = `mcp__ace-music__get_skill name=score-format`
- [skill lyrics] = `mcp__ace-music__get_skill name=lyrics`
- [skill cover] = `mcp__ace-music__get_skill name=cover`
- [create_song schema] = JSONSchema `mcp__ace-music__create_song`
- [MCP instructions] = инструкции сервера ace-music в сессии

## 1. Точный формат ABC, который ждёт ACE (заголовки, голоса, части, такты, аккорды, длина)

### Takeaway
ABC особого диалекта: заголовки `X T M L Q K` строго по порядку, только два голоса `Vocal` и `Ins`, каждая часть — комментарий `% <имя>` и затем блок `V: Vocal` и блок `V: Ins` одинаковой длины в тактах; никаких `w:`-строк — слова идут отдельным полем `lyrics` с метками частей в том же порядке. Такты должны точно сходиться с размером, повторов и `|]` нет, длина ≤450 с. Неверная партитура отклоняется ДО списания кредитов.

### Cited Findings
- Партитура не по формату «turned back before anything is charged, with the problems listed» — [skill score-format]
- Шаблон: `X:1 / T: / M:4/4 / L:1/16 / Q:1/4=96 / V: Vocal clef=treble name="Vocal Melody" snm="Vocal" / V: Ins clef=treble name="Ins Melody" snm="Inst." / K:C`, затем `% intro`, `V: Vocal`, строка тактов, `V: Ins`, строка тактов; и т.д. по частям — [skill score-format]
- Заголовки `X T M L Q K` в этом порядке, голоса объявлены до `K:`. `L:1/16` (L:1/32 — только для очень мелкого ритма). Темп `Q:1/4=<bpm>` — [skill score-format]
- Голоса — только `Vocal` (поющаяся мелодия) и `Ins` (инструментальная мелодическая линия); нельзя `V:1`, `V:Piano`, `V:Bass`. Нет инструментальной линии — `V: Ins` убрать целиком (и объявление, и блоки) — [skill score-format]
- Части: один комментарий `% <name>` на часть (intro, verse, pre-chorus, chorus, bridge, solo, outro…); при двух голосах в каждой части сначала блок `V: Vocal`, потом `V: Ins` на то же число тактов. Метки `[section]` в словах идут в том же порядке — [skill score-format]
- Такт точно равен размеру: 4/4 при L:1/16 = 16 единиц. Длины нот (в единицах L): 1, 2, 3, 4, 6, 8, 12, 16, 24, 32, 48. Лиги: `c8-c4` — [skill score-format]
- Паузы: `z4`; `Z` — целый такт; `Z4` — четыре такта — [skill score-format]
- Без знаков повтора `|:` `:|` и без финального `|]` — повторы выписывать полностью — [skill score-format]
- Аккорды в двойных кавычках перед нотой, с которой начинаются. Поддерживаются: мажор, `m`, `7`, `maj7`, `m7`, `dim`, `dim7`, `aug`, `m7b5`, `sus2`, `sus4`, `6`, `m6`, `7sus4`, `m(maj7)`, плюс `/бас` (`"F/A"`, `"Bbmaj7"`). С аккордами v1.1 следует вашей гармонии, без них выбирает свою — [skill score-format]
- Высоты: `C,` … `C D E F G A B` … `c d e f g a b` … `c'`. Знаки `^ _ =` «for that note only (the key signature applies otherwise)» — [skill score-format]
- Длина: минимум 4 ноты; максимум 450 с музыки (такты × доли ÷ bpm) — [skill score-format]
- Фразировка: примерно одна строка слов на 2 такта `Vocal` и примерно столько нот, сколько слогов в строке — [skill score-format]; то же в [skill lyrics] («More words than notes get crammed; fewer get stretched»)
- Вступление/соло: часть, где `V: Vocal` молчит (`Z4|`), а `V: Ins` играет. Затакт — его ноты стоят в конце предыдущего такта — [skill score-format]
- Темп: меняется только `Q:`; при большом изменении (70↔140) — вдвое удлинить/укоротить все длительности — [skill score-format]
- MIDI тоже принимается (`midi_base64`, ≤2 МБ): мелодией становится дорожка со словами, иначе самая высокая одноголосная; для контроля «кто поёт» и аккордов — самому перевести в ABC — [skill score-format]
- Поле `score.abc` — до 60000 знаков; `lyrics` — до 5000; `style` — 1…1000 знаков; `title` — до 80; `duration_sec` — только для v1 без партитуры — [create_song schema]
- MusicXML сервис не принимает — только ABC/MIDI; проект переводит MusicXML сам (`tools/abc/mxl_v_abc.py`) — [память acemusic-recept-po-partiture](file://acemusic-recept-po-partiture.md); [baza/0208…/ISTORIYA_POLNAYA.md, стр. 88](file://ISTORIYA_POLNAYA.md)
- Темп `Q:` — только целое число (Pie Jesu запуск 1 округлён до 54, «сервис требует целое») — [ISTORIYA_POLNAYA Pie Jesu, стр. 81](file://ISTORIYA_POLNAYA.md); [память acemusic-recept-po-partiture]
- Смена размера: зашедший рецепт Pie Jesu (94 %) использовал inline `[M:4/4]` / `[M:3/4]` внутри строки тактов, L:1/32 — [ZASHLO_q2gpjnpbqsmi/SCORE.abc](file://SCORE.abc); при этом `tools/abc/abc_dlya_ace.py` утверждает, что ACE прочёл inline `[M:4/4]` неверно в песне so_78b33f… (потеря 2 тактов, сдвиг аккордов) и в собственной записи ACE смена размера стоит отдельной строкой `M:x/y` после `V: Vocal` и `V: Ins` — [tools/abc/abc_dlya_ace.py](file://abc_dlya_ace.py); запуск 3 в «формате ACE» (отдельные строки M:, знаки исправлены) дал 83 % и вторую версию «со второго куплета другое» — [ISTORIYA_POLNAYA Pie Jesu, стр. 97–98](file://ISTORIYA_POLNAYA.md). Противоречие не разрешено.
- Знаки альтерации: навык говорит «знак — на одну ноту»; зашедший SCORE.abc Pie Jesu — версия, где в 9 нотах знак не повторён внутри такта, и ACE прочла их по обычному правилу ABC (до конца такта): расшифровка спетого показывает верные ля-бемоль — [ZASHLO README](file://README.md). `mxl_v_abc.py` теперь ставит явный знак у каждой ноты — [tools/abc/mxl_v_abc.py](file://mxl_v_abc.py)

### Inferences
- Для трёх рукописных мелодий проще и безопаснее: одна тактовая черта на 4/4 (или 3/4) без смены размера, `L:1/16`, длины только из списка, явный знак у КАЖДОЙ альтерированной ноты (так обе трактовки — «на ноту» и «до конца такта» — дают одно и то же).
- Без смены размера вопрос inline `[M:]` против строки `M:` не возникает; если смена нужна — inline `[M:]` единственный вариант с доказанным успехом (94 %).
- Аккорды ставить в `Vocal` (так в обоих зашедших рецептах) — они управляют гармонией; `V: Ins` можно оставить паузами `Z`, если отдельной инструментальной мелодии нет (оба зашедших рецепта держат Ins = `Z` во всех частях).
- Проверку тактов делать кодом до отправки (сумма единиц в такте = размер), хотя сервис и сам отклонит без списания.

### Gaps
- Как ACE интерпретирует несколько частей с одинаковым именем (verse/verse) — работает на практике (Pie Jesu: 4 verse + 3 chorus), но в документации не описано.
- Требуется ли пустая строка между частями, допустимы ли комментарии кроме `% section` — не документировано.
- Поддержка триолей, форшлагов, `(3` — в навыке не упомянуто; не проверялось.

## 2. Связь партитуры, слов и стиля; длительность

### Takeaway
Слова — отдельное поле: метки частей `[verse]`, `[chorus]`… ровно в том порядке и количестве, что `% части` партитуры, ~1 строка на 2 такта и столько слогов, сколько нот; части без слов (intro, solo) — метка без строк. Стиль — английская проза-описание продакшна. Длина песни следует партитуре (≤450 с); на практике ACE поёт немного быстрее заданного темпа и добавляет хвост.

### Cited Findings
- «The lyric sections must match the score's `% section` comments in the same order — same count, same names… Plain tags work best here: `[verse]`, `[chorus]`» — [skill lyrics]
- «A section with no words (intro, solo) still gets its tag, with no lines under it» — [skill lyrics]
- Слова в скобках поются (бэк-вокал); производственные пометки в скобки не ставить — [skill lyrics]
- Слишком мало строк — модель «rambles or ends early»; язык слов любой, стиль — по-английски — [skill lyrics]
- v1.1: «sings your score as written»; длина «follows the score (max 450 s) or the lyrics»; `duration_sec` — только v1 без партитуры — [skill lyrics]; [create_song schema]
- Рецепт проекта: слова целыми словами по частям в порядке `% частей` (`tools/abc/slova_ace_po_sekciyam.py`); Pie Jesu: [intro] пустой, затем verse 5 строк / chorus 2 / verse 5 / chorus 2 / verse 7 / chorus 2 / verse 3 — [ZASHLO LYRICS.txt](file://LYRICS.txt)
- Pie Jesu q2gp: длина 3:00; ноты спеты за 0:18–2:36, темп спетого 0.83 от партитурной длительности (быстрее отметки 66); после партитуры ~23 с — финальный аккорд и тишина; оригинал 3:36 — [ZASHLO README](file://README.md); [SVERKA.json](file://SVERKA.json) (partitura_s 184.5, dubl_s 179.6, temp 0.83, posle_partitury_s 23.3)
- Divano ace_F1: обе версии 3:59 — [ace_F1/ZAPUSKI.md](file://ZAPUSKI.md)
- `get_song include_score` отдаёт РАСШИФРОВКУ спетого, а не присланную партитуру — сверять с нашими нотами — [память acemusic-recept-po-partiture]
- Метки частей с указаниями состава («[verse - choir over pads]», «[verse - low energy]») использовались в Divano «Naléya» — [ISTORIYA_POLNAYA Divano, стр. 203, 212](file://ISTORIYA_POLNAYA.md); навык же для режима с партитурой советует простые метки — [skill lyrics]

### Inferences
- Для своей мелодии: сначала писать слова (слоги), потом ноты под слоги (1 нота = 1 слог, распев — лигой/несколькими нотами на одной гласной), либо наоборот подгонять текст под число нот; урок Divano — «ноты не дробить под слоги, подгонять текст» — [память divano-uho-vybralo-sheetsage2](file://divano-uho-vybralo-sheetsage2.md).
- Планировать длину партитуры с запасом: спетое выходит ~0.83 от расчёта плюс ~20 с хвоста; для песни ~3:30 нужна партитура ≈ 4 мин по расчёту (но ≤450 с).
- В конце партитуры оставить 1–2 такта пауз в Vocal (опыт YuE2: без такта тишины модель «допевала своё») — для ACE не проверено, но рецепт Pie Jesu кончается длинной нотой a'48-a'16 и ACE сам дал аккорд и стоп.

### Gaps
- Почему ACE поёт быстрее отметки темпа (0.83) — не выяснено; на Divano сверка темпа ненадёжна (0.51 — ошибка выравнивания).
- Ведёт ли ACE себя лучше с простыми метками или с метками-указаниями в режиме партитуры — A/B не делалось.

## 3. Октава и регистр: как писать женское сопрано

### Takeaway
По опыту проекта ACE (как и YuE2) поёт голос на октаву НИЖЕ записанного: строку женского сопрано писать на октаву выше желаемого звучания (звучащее F4–A5 → в ABC `f`…`a'`). Сдвиг партитуры на октаву вниз в первом запуске Pie Jesu дал «голос то мужской, то женский». Пол голоса решает регистр строки `Vocal`, стиль лишь уточняет.

### Cited Findings
- «ACE, как и YuE2, пишет голос на октаву выше звучания (проверено расшифровкой ACE нашего дубля)»; «первые два запуска я испортил: опустил партитуру на октаву и положил в строку мужские ответы хора → „голос то мужской, то женский“» — [память acemusic-recept-po-partiture]; [память partitura-reshaet-kto-poyot](file://partitura-reshaet-kto-poyot.md)
- Прибор сверки проекта по умолчанию сдвигает партитуру на −12: «YuE2 и ACE поют на октаву ниже записанного: --sdvig -12» — [tools/analysis/sverka_s_partituroj.py, стр. 11](file://sverka_s_partituroj.py)
- Зашедший Pie Jesu: строка куплета записана `c'4f4 g8d'8 …`, вершина `a'48` (т.е. записано F5–A6); спетый голос низ/середина/верх MIDI 61.9 / 67.0 / 74.1 (≈C#4 / G4 / D5), оригинал 52.9 / 67.2 / 74.3 — [ZASHLO SCORE.abc](file://SCORE.abc); [ZASHLO README](file://README.md)
- Divano ace_F1 (женский хор, альт): строка записана в районе `B`–`c'` (B4–C6), спетый голос kq9s 62.3/67.2/70.1 — «женский регистр» — [ace_F1/SCORE.abc](file://SCORE.abc); [ace_F1/ZAPUSKI.md](file://ZAPUSKI.md)
- В строку `Vocal` — только ведущий голос + партия того же регистра в его паузах; мужские ответы на октаву ниже в строку не класть, а называть стилем («the men echo them an octave lower») — [ISTORIYA_GENERACIJ Pie Jesu](file://ISTORIYA_GENERACIJ.md); [tools/abc/mxl_v_abc.py](file://mxl_v_abc.py)
- Октавный сдвиг всей мелодии меняет пол голоса (Divano v2A, YuE2): «детский» лечить манерой и стилем (adult, dark), а не октавой — [память registr-merit-po-solistu](file://registr-merit-po-solistu.md)
- Навык сервиса: держать вокал в певческом диапазоне ~полторы октавы; женский голос часто на 3–5 полутонов выше мужского; в шаблоне навыка `Vocal` записан в `E`–`c` — [skill score-format]; [skill cover]
- Детский/светлый голос в Pie Jesu НЕ запрещать — Laimis любит прямой светлый тон «как у Libera»; запрет «children» был ошибочно перенесён из Divano — [ISTORIYA_GENERACIJ Pie Jesu](file://ISTORIYA_GENERACIJ.md); [память cheklist-pered-generaciej, п.4а](file://cheklist-pered-generaciej.md)

### Inferences
- Практическое правило для сопрано-соло: задумать звучащий диапазон (типично C4–A5, тесситура E4–E5), затем записать в ABC на октаву выше: звучащее C4 → `c`, E4 → `e`, C5 → `c'`, A5 → `a'`. Т.е. основная часть мелодии сидит в `e`…`e'`.
- Нижнее «сырое» прочтение навыка (писать в звучащей октаве, `E`–`c`) по опыту проекта, вероятно, даст низкий/мужской голос — не делать.
- Регистр строки и фраза «adult female soprano» в стиле должны согласовываться; противоречие (низкая строка + female в стиле) — путь к «то мужской, то женский».

### Gaps
- Чистого теста «та же мелодия в звучащей октаве + female vocal в стиле» не было: запуск 1 Pie Jesu смешивал два фактора (октава вниз + мужские ответы в строке).
- Документация ACE октавное правило не описывает; вывод сделан только по расшифровке ACE и замерам проекта (2 трека).

## 4. Что сработало и что провалилось в прошлых запусках ACE (настройки, вердикты, кредиты)

### Takeaway
Зашли: Pie Jesu q2gp («звучит почти как оригинал», 94 % нот) и обе версии Divano ace_F1 (kq9s, besc). Главные провалы: октава вниз + мужские ответы в строке; барабаны/«бочки», которые ACE подтягивает при любом упоминании ударных, ритма, pulse/pop и даже при «no drums»; шёпот в конце; литавры и органный бурдон, названные самим агентом; правки стиля сверх просьбы. Один create_song = 2 версии = 4 кредита; версии сильно различаются.

### Cited Findings
- Стоимость: «create_song makes two versions together for 4 credits»; continue_score — 1 кредит; поллинг get_song раз в 20–30 с; после сбоя не повторять create_song без проверки list_songs — [MCP instructions]
- Аккаунт сейчас: план Free, кредиты обновляются 2026-11-29T08:00Z, upload 10 мин, модели acemusic-v1 и acemusic-v1.1 (reads_scores) — [get_account, 28.11.2026]. Число оставшихся кредитов get_account не показал. Проект: «тариф Free, 20 кредитов/день», скачивание на Free закрыто (скачивает Laimis сам); использовалась и вторая учётная запись Laimis — [ISTORIYA_POLNAYA Pie Jesu, стр. 78](file://ISTORIYA_POLNAYA.md); [ace_F1/ZAPUSKI.md](file://ZAPUSKI.md)
- Pie Jesu, запуск 1 (54 bpm, ноты старой линии опущены на октаву, мужские ответы в строке, аккорды огрублены до мажор/минор): «Голос вокалистки какой-то мужской то женский» — jwuy53mm4u38, egqf5jezqiey — [ISTORIYA_POLNAYA Pie Jesu, стр. 80–85](file://ISTORIYA_POLNAYA.md)
- Pie Jesu, запуск 2 (ноты прямо из MusicXML через mxl_v_abc.py, 66 bpm, L:1/32, inline [M:], аккорды полными именами, стиль 876 зн.): версия 1 99ejzwu7yd9t — второй куплет сильно другой; версия 2 q2gpjnpbqsmi — 179/190 нот (94 %), куплеты 93 %, хор 98 %; «звучит почти как оригинал» (Laimis 26.11 05:54) — [ISTORIYA_POLNAYA Pie Jesu, стр. 90–95](file://ISTORIYA_POLNAYA.md); [ZASHLO README](file://README.md); журнал `VERD_piejesu_ace_zashlo_20261126` — [db/favorites_master.jsonl](file://favorites_master.jsonl)
- Pie Jesu, запуск 3 («формат ACE»: размер отдельными строками, знаки исправлены): b2k8zadaxvb9 — 83 %, qr3vtsjy9fpq — со второго куплета другое; отзыва нет — [ISTORIYA_POLNAYA Pie Jesu, стр. 97–98](file://ISTORIYA_POLNAYA.md)
- Итог по 4 версиям Pie Jesu: «одна 94 %, одна 83 %, две ушли со второго куплета» — [память acemusic-recept-po-partiture]
- Pie Jesu «Luna clara» (новые латинские слова сочинителя, тот же стиль + «every word sung on pitch to the very end, no whisper, no spoken words»): 2mb9i7jujr5y, y7n5ui3ut5xn — отзыва нет — [ISTORIYA_POLNAYA Pie Jesu, стр. 109–112](file://ISTORIYA_POLNAYA.md)
- Divano ace_F1 (ноты F1, 103 bpm, Cm, L:1/32, слова Laimis, стиль 924 зн. с «No male vocals, no children, no kick drum, no drum fills, no breathy exhales»): обе версии зашли — kq9sgictjnnf «Например этот зашел», bescgjvt2iyw «зашёл больше кажется», но «местами лишние бочки; в конце голос переходит на шёпот» — [ISTORIYA_POLNAYA Divano, стр. 188–196](file://ISTORIYA_POLNAYA.md); [ace_F1/ZAPUSKI.md](file://ZAPUSKI.md)
- Divano «Naléya» (те же ноты, слова сочинителя), серия из 5 запусков 26.11 (=20 кредитов):
  1. ace_F1_novye — «there is no drum kit at all … one deep orchestral timpani roll» → «все равно иногда перебарщивает бочками». Причина: «no drums» само тянет барабаны; противоречие «no drums» + groove/pulse/pop/103 bpm.
  2. ace_F1_bez_udarnyh — ни слова про ударные/темп, «slow organ drone», «single distant orchestral timpani roll» → «литавры … проскакивают… ты убрал пульс, который делал трек похожим на Эру».
  3. ace_F1_puls — пульс синт-басом восьмыми, «never punchy» → «слишком скучный без ритма».
  4. ace_F1_bez_litavr — «убери только литавры» → «убери органный дрон… и бочки опять».
  5. ace_F1_seredina — 507 зн., «laid-back steady rhythm», «gentle brush drums kept quiet and low in the mix», «[verse - low energy]» — отзыва нет.
  — [ISTORIYA_POLNAYA Divano, стр. 198–215](file://ISTORIYA_POLNAYA.md); [ace_F1_seredina/ZAPUSKI.md](file://ZAPUSKI.md)
- Правило из этого: не писать drum/kick/beat/groove/pulse/pop и «no drums»; описывать то, что звучит; инструмент, который не нужен, вообще не называть; шёпот в конце лечить «every word sung on pitch to the very end» — [память acemusic-recept-po-partiture, п.5]
- Сводная таблица Divano: бочки/барабаны/литавры — 10 жалоб; проговор/шёпот — 6 (ACE: «в конце фразы модель дошёптывает») — [ISTORIYA_POLNAYA Divano, стр. 230–231](file://ISTORIYA_POLNAYA.md)
- Статус: «ACE Divano „Naléya“ ждёт кредитов» — [docs/PROJECT_CONTEXT.md, стр. 7](file://PROJECT_CONTEXT.md)
- 27.11 пакеты ACE для «ядра вкуса» и острова «Hypnotic Sacred Electronica» — режим acemusic-v1 без партитуры, duration_sec 225/~240, стиль 510–512 зн., ударные «сознательно не названы» (v1) или «soft rounded ritual percussion, half-time, far behind» (v3) с риском «ACE тянет ударные громче заказанного»; не запускались — [per_track/2026-11-27_yadro_vkusa_260/README.md](file://README.md); [per_track/2026-11-27_ostrov_gipnoticheskaya_elektronika/README.md](file://README.md)
- Ошибки агента (чек-лист): октава для ACE, мужские ответы в строке, литавры в «стиле без ударных», «pop» после вывода, что pop тянет бит, описание ACE 900+ при «пределе 512»; перенос уроков одного трека на другой без его истории — [память cheklist-pered-generaciej](file://cheklist-pered-generaciej.md)

### Inferences
- Две версии одного запуска — по сути два независимых дубля; лучшую выбирать сверкой расшифровки `score_abc` (get_song include_score) с нашими нотами до прослушивания (с 26.11 Laimis промежуточное не слушает — решать приборами).
- Для трёх новых песен бюджет: минимум 3 запуска × 4 = 12 кредитов на один проход; при 20/день — один проход + 2 повтора в день.
- Самый надёжный рецепт — повторить структуру q2gp: Ins = паузы, аккорды в Vocal полными именами, стиль-проза с составом без ударных (если ударные не нужны), «adult female soprano … straight tone», концовка из белого списка.

### Gaps
- Отзыва на ace_F1_seredina (щётки, 507 зн.) нет — неизвестно, работает ли «gentle brush drums … low in the mix» как компромисс.
- Отзывов на Pie Jesu запуск 3 и «Luna clara» нет.

## 5. Стиль (caption) при наличии партитуры: содержание, длина, требования валидатора

### Takeaway
Сервис принимает style до 1000 знаков (схема и validate_package.py), но исходная ACE-Step 1.5 документирует caption ≤512 — проект с 26.11 держит ≤512 (зашедший Pie Jesu был 876, обрезает ли сайт — не установлено). Содержание: жанр/эпоха, темп и тональность словами, инструменты с ролями, «female vocal»/«adult female soprano» и манера, пространство, арка; запреты «no …» разрешены сервисом, но работают слабо; конец строго из белого списка; имён артистов нет.

### Cited Findings
- Состав стиля по навыку: 1) жанр и эпоха; 2) грув и темп; 3) инструменты с работой; 4) вокал — всегда `female vocal`/`male vocal`/choir; 5) микс и пространство; 6) арка (начало, рост, контраст, конец). Влияния артистов — только как музыкальные черты, никогда «in the style of <artist>». Реальные запреты — «no …» в стиле — [skill lyrics]
- `style` maxLength 1000 — [create_song schema]; валидатор проекта: `ЛИМИТ["acemusic"]["style"] = 1000`, поля exclude нет, отрицания в style для acemusic разрешены — [tools/prompt/validate_package.py, стр. 49–50, 157–167](file://validate_package.py)
- ACE-Step 1.5: `caption` — «Max 512 characters»; `lyrics` — «Max 4096 characters» — [ACE-Step-1.5 docs/en/INFERENCE.md, стр. 338–339](https://raw.githubusercontent.com/ace-step/ACE-Step-1.5/main/docs/en/INFERENCE.md); проект принял ≤512 с 26.11 — [ace_F1_seredina/ZAPUSKI.md](file://ZAPUSKI.md); «рецепт q2gp 876 знаков зашёл; режет ли сайт длиннее 512 — не установлено» — [ISTORIYA_POLNAYA Pie Jesu, стр. 164](file://ISTORIYA_POLNAYA.md)
- Концовка (белый список ANTI-HUM, проверка `endswith` после снятия точки): «cathedral reverb with a clean defined ending, clear final chord, short tail, clean stop» | «clear final chord, short tail, clean stop» | «then a clear final chord, clean stop» — [validate_package.py, КОНЦОВКИ](file://validate_package.py)
- Запрещены в стиле: «long reverb tail», «sustained drone», «receding into reverb», «ambient flow», «fade out»; единицы DSP (dB, Hz, LUFS, cents…); кириллица; рояль/piano/keys/harpsichord/celesta/rhodes — только с флагом `--allow-piano` и причиной; имена из ИМЕНА_ФИКС (libera, enya, era, rutter, swingle, enigma, gregorian…) и многословные имена библиотеки — в style и в лирике; `--male-forbidden` — запрет male/tenor/baritone; лирика: `lyrics_author` обязателен, 3-граммы против корпуса = 0, кириллица только с флагом — [validate_package.py](file://validate_package.py)
- Внимание: «era» в ИМЕНА_ФИКС — слово «era» в значении «эпоха» («1990s era») валидатор посчитает именем; зашедший Divano-стиль писал «1990s European sacred new age» без слова era — [validate_package.py](file://validate_package.py); [ace_F1/ZASHLO/STYLE.txt](file://STYLE.txt)
- Зашедший стиль Pie Jesu (876 зн.): «Sacred choral piece for an English college choir and chamber orchestra, tender and still … slow 66 bpm in F major … A light, clear adult female soprano in a pure baroque style leads, straight tone with only a touch of vibrato on the longest notes, long legato phrases … the women of the choir answer her softly and the men echo them an octave lower … opens quietly on strings and organ before the voice; a harp ripples gently, organ and low strings hold the harmony, a flute sings in the interludes. Spacious chapel reverb. No drums, no percussion, no children's choir, no wide vibrato. Near the end the music broadens and slows; the soprano holds the last word long and slow, then a clear final chord, clean stop» — [ZASHLO STYLE.txt](file://STYLE.txt)
- Пример ≤512 (v3 «ядро вкуса», 512 зн.): «Sacred choral song meets hypnotic electronica, slow, swaying, warm major key with minor shadows. Soft synth drone, high strings, sparse harp notes; a faint synth arpeggio grows clearer verse by verse. Light clear female soprano, pure straight tone, clean held notes, Latin legato. From the first chorus soft rounded ritual percussion, half-time, far behind the voices; a high silvery choir rises from afar. Cathedral reverb. Bridge drops to voice alone; last chorus grandest; then a clear final chord, clean stop» — [v3_ace_style.txt](file://v3_ace_style.txt) (не запускался)
- Вкус Laimis: светлый прямой голос (Libera, Clare College, Largo) любим; в промпт — манеру — [MEMORY.md, vkus-pryamoj-ton-barochnaya-manera](file://MEMORY.md)

### Inferences
- Компромисс по длине: держать ≤512 (безопасно и для 1000, и для 512-предела), длину проверять кодом; самое важное — в первых ~300 знаках (жанр, вокал, состав).
- При партитуре темп и тональность в стиле можно назвать словами (Pie Jesu так делал), но для песен без ударных «bpm» и слова ритма — риск подтянуть бит (урок Divano); для таких — темп только в `Q:`.
- «Every word sung on pitch to the very end» — для профилактики шёпота в конце (но тогда слова «whisper/spoken» в позитивном виде не писать). Обратить внимание: эта фраза плюс концовка из белого списка — ориентир «…every word sung on pitch to the very end, then a clear final chord, clean stop».

### Gaps
- Обрезает ли acemusic.ai caption после 512 знаков — не проверено (зашедший 876-знаковый Pie Jesu говорит против жёсткой обрезки, но не доказывает, что хвост читался — концовка «clean stop» стояла в самом конце и финал был чистым).
- Влияние фраз «no …» в ACE v1.1 измерено только косвенно (ухом на Divano).

## 6. Минимальный рабочий пример партитуры из проекта и шаблон для новой песни

### Takeaway
Ниже — фрагмент зашедшего Divano ace_F1 (4/4, без смены размера — ближе к задаче трёх новых песен) и шаблон-скелет для сопрано-соло по всем правилам выше.

### Cited Findings
- Начало зашедшей партитуры Divano ace_F1 (kq9s / besc) — [ace_F1/SCORE.abc](file://SCORE.abc):
```
X:1
T:Divano
M:4/4
L:1/32
Q:1/4=103
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:Cm
% intro
V: Vocal
"Cm"z32|z32|
V: Ins
Z2|
% verse
V: Vocal
z24z4e4|e4e4d8c8z8|z12e4e4e4d8|c8B4c4z16|
V: Ins
Z4|
V: Vocal
"Eb"z12g4g4g4f8|f8g4B4z4f4"Bb/D"f8|z32|z4g2f2"Cm"e8f4g8z4|
V: Ins
Z4|
...
% chorus
V: Vocal
z12a4g4a4"Eb/G"b8|z12b4a4g4"Fm"a8|a8"Cm/Eb"z4a4g4e4"Bb/D"g4f4|f8z12"Eb"g4f4e4|
V: Ins
Z4|
```
  Слова к нему — [ace_F1/LYRICS.txt](file://LYRICS.txt): `[intro]` (пусто), `[verse]` 10 строк, `[chorus]` 7 строк, `[verse]`, `[chorus]`…
- Внутри одной части можно повторять пары блоков `V: Vocal`/`V: Ins` (по 2–4 такта) — так устроены оба зашедших рецепта — [ace_F1/SCORE.abc]; [ZASHLO SCORE.abc]

### Inferences
- Шаблон для новой песни (сопрано, звучит ≈C4–A5, записано октавой выше; 4/4, L:1/16, 72 bpm; ≈1 строка слов на 2 такта; Ins молчит; явные знаки у каждой альтерированной ноты; аккорды из списка):
```
X:1
T:<Название>
M:4/4
L:1/16
Q:1/4=72
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:F
% intro
V: Vocal
"F"Z|"Dm"Z|"Bb"Z|"C"Z|
V: Ins
Z4|
% verse
V: Vocal
"F"z4c4f4g4|"Dm"a8g4f4|"Bb"d4f4g4a4|"C"g12z4|
"F"z4c4f4g4|"Am"a8c'4a4|"Bb"g4f4d4f4|"C"f12z4|
V: Ins
Z8|
% chorus
V: Vocal
"Bb"d'8c'4a4|"F"c'12a4|"Gm7"g4a4_b4g4|"C7"a12z4|
"Bb"d'8c'4a4|"F/A"c'8a4f4|"Gm7"g4a4"C7"g4e4|"F"f16|
V: Ins
Z8|
% outro
V: Vocal
"F"z16|"F"z16|
V: Ins
Z2|
```
  (в ABC при K:F `B` уже бемоль; `_b` — явный знак для единообразия.) Слова: `[intro]` пусто → `[verse]` 4 строки → `[chorus]` 4 строки → `[outro]` пусто. Это иллюстрация формата, не проверенная генерацией. Пауза-такт как `"F"Z` с аккордом — не проверено; в рецептах проекта аккорд ставился на `z32` (`"Cm"z32`), что надёжнее.
- Полная песня (≥4 строки на часть, verse/chorus/verse/chorus/bridge/chorus) нужна, иначе «ends early» — [skill lyrics].
- Перед отправкой: такты проверить кодом; `abc2midi` (`abc2midi`) перечитать партитуру; validate_package.py --package <paket.json> (service "acemusic", lyrics_author обязателен); дифф со стилем ZASHLO; после генерации — get_song include_score и сверка расшифровки с нотами, `tools/analysis/sverka_s_partituroj.py --sdvig -12` по скачанному файлу.

### Gaps
- Нет зашедшего примера ACE по рукописной (не из оригинала) мелодии — все успехи проекта — по нотам существующих треков; как ACE обходится с «сочинённой» мелодией, не проверено.
- `continue_score` (1 кредит) проектом не использовался.
