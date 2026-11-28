# Аудит описания вкуса (TASTE §6) и промптов трёх островов — что не подтверждается данными, вердиктами и поведением сервисов

Проверено 28.11.2026. Все числа ниже я пересчитал сам по сырым замерам: `baza/<трек>/sloi.json`, `manera_golosa.json`, `songformer.json`, `SVODKA.json` (поля `priznaki.temp_setka_bpm`, `temp_oshch_bpm`, `ton_lad`), первые 260 из `baza/SPISOK.json`, BoB = `best_of_the_best` в `pozicii` (30 треков). Скрипт: `ostr.py`, строки треков: `.../r2/rows.json`. Логика громкости (пик, «начало тише середины», размах) повторяет прибор промежуточного анализа (`.../scratchpad/prom.py`).

Состав островов взят по README:
- «гипнотическая электроника» — 9 треков: ERA ×7 (Divano, Don't Go Away, Enae Volare mezzo remix, Ameno, Misere Mani, The Mass, Sentence), Enigma ×2 (Mea Culpa, Sadeness). **6 из 9 — BoB**.
- «dream-pop» — по именам артистов из README у меня вышло 34 трека, у README 32. **Morcheeba — 10 из 34**, BoB только 2: Jane Weaver, Torrini. Julee Cruise, на которую ссылается README, в 260 нет.

Слово «медиана» ниже — медиана по группе, «остальные» — остальные треки из 260.

## Вопрос 1. Какие числа и утверждения неверны или перенесены слишком широко

### Takeaway
Почти все цифры BoB в §6 воспроизводятся. Но в §6 и в промптах есть три серьёзные ошибки:
1. **«Minimal vibrato» противоречит обоим приборам.** У BoB нот с вибрато больше, а не меньше.
2. **В README гипнотического острова неверны цифры ударных, пика и диапазона темпа.** Ещё он упускает главное: голос на этом острове вступает почти сразу.
3. **Правила ядра перенесены на dream-pop.** «Пик в последней трети» и «бас не громче голоса» на этом острове не работают. А «голос скользит вдвое чаще» держится в основном на одном артисте, Morcheeba.

### Cited Findings

**TASTE §6 — что подтверждается**
- Цифры BoB против остальных воспроизвелись по медианам:
  - пик громкости 0.71 против 0.36 (в §6 0.72/0.37);
  - начало тише середины 4.19 против 1.06 дБ;
  - размах 9.05 против 5.91 дБ;
  - скольжений голоса 4.28 против 8.76 в минуту;
  - «всё остальное» 16.7 против 7.3 %;
  - низ 16.5 против 28.7 %;
  - ударные звучат 77 против 89 % времени;
  - у 22 из 30 ударные звучат больше 60 % времени, совсем без ударных 4.
  
  Источники: [TASTE.md:57-59](file://TASTE.md), пересчёт `r2/ostr.py`.
- **Концовка «2.6 % против 7.9 %» не воспроизвелась** ([TASTE.md:60](file://TASTE.md)). По `songformer.json` доля outro у BoB в среднем 4.4 %, у остальных 6.3 %. Медианы 0 и 7.1 %. Отдельной концовки нет у 52 % BoB против 32 %. Направление верное, цифры в §6 взяты из другого счёта — из какого, не нашёл. Промежуточный отчёт формулирует это иначе: «у половины любимых отдельной концовки нет вовсе, у остальных — 7 %», p = 0.05 ([Промежуточный анализ:22](file://Промежуточный%20анализ%20260%20по%20пересчёту.md)).

**TASTE §6 — что противоречит данным**
- **Вибрато.** §6 пишет «preferably clear straight tone with minimal vibrato» и «Avoids … constant vibrato» ([TASTE.md:52,54](file://TASTE.md)). По SwiftF0 (`manera_golosa.json`, `vibrato_dolya_not`) у BoB доля нот с вибрато: медиана 12 % против 6.3 %, среднее 17.5 % против 10.5 %, p = 0.10. Значит, у любимого вибрато **больше**, а не меньше. Прямой тон тоже чаще (33 % против 24 %, p = 0.07): у BoB больше долгих нот, и на них бывает и то и другое.
  - Отчёт «Слепые зоны» относит «вибрато, классическую постановку» к отличиям ядра по словам Flamingo, а в образце паспорта голоса пишет «natural tone, clear diction, gentle vibrato» ([Слепые зоны:74,127](file://Слепые%20зоны%20анализа%20260%20треков.md)).
  - Вибрато есть даже у любимых сакральных голосов: Pie Jesu 14.6 % нот, Swingle Largo 24 %. У Piaf 84 %, у Musumarra 69 %, у Petra Černocká до 75 % (`r2/rows.json`).
  - Слух Laimis формулирует это так: «вибрато только как украшение» ([vkus-pryamoj-ton-barochnaya-manera.md](file://vkus-pryamoj-ton-barochnaya-manera.md)). Это не «minimal vibrato».
- **Поздний пик.** §6 называет его надёжным ([TASTE.md:53,57](file://TASTE.md)). Отчёт по 260 предупреждает: внутри половин связь пика с любовью исчезает (ρ = 0.10 и 0.05), а без хорового острова эффект незначим (p = 0.10) ([Вкус Laimis по 260:15](file://Вкус%20Laimis%20по%20260%20трекам.md)). Мой пересчёт BoB без 6 треков ERA/Enigma всё же даёт медиану пика 0.66 против 0.36, так что по категории BoB признак держится. Но шкалой «чем позже пик, тем любимее» он не является.
- **§6 — «описание эстетики всего вкуса» ([TASTE.md:45](file://TASTE.md)).** Из 30 BoB три мира профиля (храм/хор + ERA, гипнотическая электроника, ночной dream-pop) покрывают примерно половину:
  - ERA/Enigma — 6;
  - сакральный хор (Swingle, Rutter, Prizeman, Savae) — 4;
  - близкое к dream/art-pop (Jane Weaver, Torrini, Broadcast, Vanishing Twin) — 4.
  
  Вне профиля:
  - оркестровое переложение (Mauriat, James Last, Rondò Veneziano, Vanessa-Mae, Musumarra) — 5;
  - Petra Černocká — 5;
  - латышские (Prauliņa, Balčus ×2, Sprogis) — 4;
  - Piaf, Ehla, Ora — 3.
  
  Список BoB — из `r2/rows.json`. Оговорка §6 «не покрывает шансон и эстраду 70-х» ([TASTE.md:64](file://TASTE.md)) не упоминает **оркестровое переложение знакомой темы без голоса**. А в рейтинге v2 этот мир стоит на местах 2, 4, 5, 8, 9, 12, 27, и 6 из 9 безголосых треков — в верхней четверти, p = 0.009 ([Вкус Laimis по 260:37](file://Вкус%20Laimis%20по%20260%20трекам.md); [Слепые зоны:93-98](file://Слепые%20зоны%20анализа%20260%20треков.md)).
- **«Avoids … aggressive dance beats … long static passages»** ([TASTE.md:54](file://TASTE.md)) рисует только одну сторону U-формы. Совсем ровное по громкости (меньше 2.3 дБ, «в основном синти-поп») любимо так же часто, как широкая арка: 40 % верхней четверти. Хуже всего «полудыхание» ([Вкус Laimis по 260:49](file://Вкус%20Laimis%20по%20260%20трекам.md)). Мира «пульс, который стоит» в профиле нет.

**Ядро, v1–v3** ([README](file://README.md))
- **«around 70 bpm felt» (v1) и «around 74 bpm felt» (v2/v3) не имеют опоры в замерах.**
  - У BoB ощущаемый темп: медиана 50.9, разброс 31–200. Сетка: медиана 115.4, как у остальных (p = 0.37 и 0.77).
  - Отчёты прямо называют темп «свободной ручкой» ([Слепые зоны:75](file://Слепые%20зоны%20анализа%20260%20треков.md); [Вкус Laimis по 260:45](file://Вкус%20Laimis%20по%20260%20трекам.md)).
  - Цифра 74 в README подана без источника ([README:44](file://README.md); [v3_suno_style.txt:1](file://v3_suno_style.txt)). Ошибкой это не является, но и «по замеру» не является.
- **v3 «warm major key shadowed by borrowed minor chords»** ([v3_suno_style.txt:1](file://v3_suno_style.txt)) верно для BoB в целом: мажор 17 из 30, «мажор с тенью» 12 из 19 ([Слепые зоны:76](file://Слепые%20зоны%20анализа%20260%20треков.md)). Но v3 по названию — пресет «Hypnotic Sacred Electronica», а у его опорного мира ERA/Enigma минор у 8 из 9. В расширенной версии того же пресета стоит минор ([TASTE.md:70](file://TASTE.md)).
- **v1: «раскат литавр убран»** ([README:9](file://README.md)). По словам Flamingo литавры у BoB в 26 % против 5 % ([Слепые зоны:77](file://Слепые%20зоны%20анализа%20260%20треков.md)). Литавры убраны не по данным, а по уроку «литавры в стиле без ударных» ([cheklist-pered-generaciej.md](file://cheklist-pered-generaciej.md)). Это правило сервиса, и README стоит так его и называть.
- **v3: «арфа реже»** ([README:71](file://README.md)). Обоснование «слоёв у любимого меньше (3.1 против 3.3)» — это намёк, а не надёжный признак ([Промежуточный анализ:21](file://Промежуточный%20анализ%20260%20по%20пересчёту.md)). Против него стоит единственный признак, общий для всех зашедших «под вкус»: плотность атак в гармонической части от 3.6 в секунду при почти полном отсутствии ударных ([Слепые зоны:113](file://Слепые%20зоны%20анализа%20260%20треков.md)) и 4.3 атаки/с у удачного варианта ([mediana-ne-recept.md](file://mediana-ne-recept.md)). В v3 первую треть движение несут «a few shimmering harp notes» и «faint synth arpeggio» ([v3_treblo_style.txt:1](file://v3_treblo_style.txt)), то есть движения ткани в начале почти нет.
- **«Synth drone» и «synth arpeggio» в ядре против словаря BoB.** «Синт-лиды и lush pads — 0 из 30», анти-словарь BoB: «loop, groove, … lead synth, lush pads, hook, steady, processed» ([Слепые зоны:77,88](file://Слепые%20зоны%20анализа%20260%20треков.md)). Это слова Flamingo, на звуке не проверены, но в v2/v3 этого никто не учёл. Слово «ethereal» стоит в тегах v3 и обоих островов, а по отчёту это медиана базы (60–85 % у всех групп) и ядро оно не различает ([Слепые зоны:88](file://Слепые%20зоны%20анализа%20260%20треков.md)).

**Остров «гипнотическая электроника»** ([README:8-10](file://README.md))
- **Сетка «95–111 BPM» — неверно.** Фактически 83.3 (Don't Go Away) — 115.4 (Misere Mani), медиана 103.4. Ощущаемый темп: медиана 51.7, у Ameno 34.5. «about 100 BPM» в промпте ([treblo_style.txt:1](file://treblo_style.txt)) годится как центр.
- **«ударные … энергия 27 % против 32 %» — не воспроизвелось.** По всем 9 трекам медиана 32.3 % против 31.7 % (p = 0.33), среднее 38.7 против 30.4. У Enigma ударные дают 69–73 % энергии: Sadeness 68.9, Mea Culpa 72.9. Цифра 27 совпадает с медианой одних ERA (26.9), то есть Enigma в неё не вошли. Оговорка: у Enigma бас 0.5–1.5 %, значит Demucs, скорее всего, увёл часть низа в «ударные». Но фраза «percussion … far behind» на всём острове данными не подкреплена.
- **«низ 20 % против 27 %»: у меня 22.4 против 26.8, p = 0.38 — различия нет.** При этом у самого Divano, по которому собран рецепт, бас 34.9 %, у Sentence 47.3 %, у Misere Mani и The Mass по 32 %. «Не принято deep bass (низ у острова меньше)» ([README:18](file://README.md)) и «warm unobtrusive bass» / «Low end stays soft» ([gemini_prompt.txt:1](file://gemini_prompt.txt)) переносят правило ядра «лёгкий низ» на остров, где оно не доказано. Урок Divano прямо говорит: «скучно без пульса … пульс оставлять (бас)» и «ритм задать мягко и конкретно (бас восьмыми, тихие щётки)» ([ISTORIYA_GENERACIJ Divano:12-13](file://ISTORIYA_GENERACIJ.md)).
- **«пик на 0.61 длины» — у меня медиана 0.79, среднее 0.64.** Ранний пик у Enae Volare (0.19) и Don't Go Away (0.31). Похоже, README взял среднее или 4-е значение из 9.
- Подтвердились:
  - «всё остальное» 12.7 против 7.7 % (в README 13/8);
  - начало тише середины на 5.47 дБ (p = 0.007);
  - прямой тон 50 % против 24 %;
  - скольжений 2.96 против 8.44 (p = 0.001);
  - минор 8 из 9.
- **Пропущено главное отличие острова: голос вступает почти сразу.** Медиана первого входа голоса 4 с против 16 с у остальных, p = 0.01: Divano 4, Ameno 4, Sadeness 1, Enae Volare 0, Don't Go Away 3, Sentence 3; позже только Mea Culpa (28 с). В Treblo/Suno-промптах трек «begins almost in silence: warm pads, a subtle synth drone, a shimmering bell-like arpeggio. Then soft, rounded percussion…», а хор появляется только после этого ([treblo_style.txt:1](file://treblo_style.txt)). У оригиналов тихое начало **с голосом**. Gemini и ACE ставят «distant voices» во вступление ([gemini_prompt.txt:4](file://gemini_prompt.txt); [ace_lyrics.txt:1-2](file://ace_lyrics.txt)), Treblo и Suno — нет.
- **Регистр.** Медиана высоты голоса на острове MIDI 62 (около D4), у Divano 57.8 (около A♭3/A3) против 64 у BoB. Слух Laimis о Divano: «низкий тёмный альт (не детский, не мужской)» ([ISTORIYA_GENERACIJ Divano:6](file://ISTORIYA_GENERACIJ.md)). Промпт ставит вперёд «a clear upper line answered by warm low altos», то есть ведёт верх. Это обратный порядок ролей.
- **«детский хор не запрещён»** ([README:16](file://README.md)). Пункт 4а чек-листа запрещает переносить уроки одного трека на другой ([cheklist-pered-generaciej.md](file://cheklist-pered-generaciej.md)). Но этот остров и есть Divano/ERA, а у Divano «детский хор» — повторяющаяся проблема, лечение — «adult women, mature» ([ISTORIYA_GENERACIJ Divano:15](file://ISTORIYA_GENERACIJ.md); [registr-merit-po-solistu.md](file://registr-merit-po-solistu.md)). Здесь урок Divano прямой, а не перенесённый.

**Остров «dream-pop»** ([README:9-13](file://README.md))
- Подтвердились:
  - низ 33.3 против 24.8 % (p = 0.05);
  - вибрато 14 против 5 % нот (p < 0.001);
  - фраза 3.6 против 2.9 с;
  - сетка медиана 100, ощущаемый 48;
  - лад: минор 18, мажор 16 (в README 17/15, разница в составе на 2 трека);
  - размах 7.0 против 6.0 дБ.
- **«начало тише середины на 2.1 дБ против 1.3»:** у меня 1.8 против 1.3, p = 0.39 — различия нет. «Opens almost bare» держится не на громкости, а на позднем входе голоса: медиана 21.5 с против 15 с, но и это различие незначимо (p = 0.46).
- **«скольжений голоса 15 в минуту против 8» — эффект одного артиста.** Без Morcheeba (24 трека) получается 9.3 против 7.9. Вибрато (14 %) и бас (36 %) без Morcheeba держатся. Значит, «fluid glides» — это манера Morcheeba и Torrini (24.4/мин), а не острова. Отчёт по 260 уже ловил такую же «трещину одного артиста» на хоровом острове ([Вкус Laimis по 260:13](file://Вкус%20Laimis%20по%20260%20трекам.md)).
- **Правило ядра «пик в последней трети» перенесено на остров, где его нет.** Медиана пика 0.47 против 0.45 у остальных (p = 0.80), пик в последней трети только у 29 % треков. У Torrini, на котором стоит рецепт, пик на 0.10. Промпт: «then the fullest final refrain, its hook rising highest» ([treblo_style.txt:1](file://treblo_style.txt)). §6 оговаривает для острова только бас и скольжения ([TASTE.md:72](file://TASTE.md)), арку — нет.
- **Мерка «не стал ли бас громче голоса»** ([README:39](file://README.md)) противоречит оригиналам. Бас по энергии громче голоса у 24 из 34 треков острова. У Torrini бас 50–52 %, голос 6–11 %: «голос — слой внутри грува, а не солист» ([Torrini REPORT_RU:23-24](file://REPORT_RU.md)).
- **«soft brushed kit far back».** Ударные на острове по энергии не тише остальных (31.5 против 32.3 %). У Torrini 28–32 % — в три-пять раз громче голоса. «Far back» описывает ощущение, а не замер.
- **Остров собран не на любимом.** Из 34 треков в BoB только 2. Мир «арт-поп и электроника с женским голосом» внутри BoB — это Jane Weaver, Torrini, Broadcast, Vanishing Twin, Ehla, Ora, Balčus. Там «латышский, французский, английский», бит есть, а трек входит тихо и набирает ([Слепые зоны:96](file://Слепые%20зоны%20анализа%20260%20треков.md)). Это не ночной trip-hop Morcheeba/Hooverphonic. Пресет №3 описывает «любимый остров из 260», а не ядро.
- **«зашло 9 дублей из 12»** ([README:7](file://README.md)) — это вердикт по ушному отбору. В плейлисте Laimis оставил один клип, «Melting Into Afternoon #6» ([Torrini REPORT_RU:44-47,102-104](file://REPORT_RU.md)).

### Inferences
- §6 нужно поправить в строке Vocals: «clear straight tone on long notes, vibrato only as a light ornament, clean diction» вместо «minimal vibrato». Так согласуются и слух Laimis, и оба прибора.
- README гипнотического острова нужно переписать по цифрам: темп 83–115, ударные не тише, бас не ниже, пик 0.79. Ключевой признак, который сейчас не используется, — голос с первых секунд в тишине.
- Пресет dream-pop опирается на Morcheeba и на один рецепт Torrini. Для любимого (BoB) он почти ничего не говорит. Требовать от него поздний пик — значит переносить правило ядра, против чего сам §6 предупреждает на строке 72.

### Gaps
- Откуда в §6 цифра концовки «2.6 % против 7.9 %», не установил: по `songformer.json` не воспроизводится.
- Почему в README dream-pop 32 трека, а у меня по тому же списку артистов 34, не установил: состав в README не перечислен.
- Доля «нот с вибрато» SwiftF0 и «прямой тон» считаются на разных знаменателях. Насколько «вибрато как украшение» отличается от «постоянного вибрато», прибор не говорит.

## Вопрос 2. Внутренние противоречия: стиль, теги, запреты, разметка, README

### Takeaway
Самые опасные противоречия такие:
1. BPM в стиле Treblo у гипнотического острова, хотя по README ядра «Treblo единицы не парсит».
2. «Synth drone» в позитиве при уроке ANTI-HUM и вердикте «органный бурдон — не нравится».
3. «Растворение в эхе» перед финальным аккордом при правиле «растворение уходит в гул».
4. ACE-стили, у которых нет поля запретов, а значит, нечем отсечь мужской голос, шёпот и бочку.

### Cited Findings
- **BPM в Treblo.** README ядра: «темп около 74 (только в Suno/Gemini, Treblo единицы не парсит)» ([README ядра:44](file://README.md)). README dream-pop: «в Treblo цифр нет» ([README dream:19](file://README.md)). А у гипнотического острова в Treblo стоит «about 100 BPM, steady 4/4» ([treblo_style.txt:1](file://treblo_style.txt)). Валидатор BPM не ловит: проверка «единицы DSP» ищет только дБ/Гц/RMS/центы ([validate_package.py:57](file://validate_package.py)). Treblo Divano уже уезжал в 122 BPM вместо 103 ([ISTORIYA_GENERACIJ Divano:22](file://ISTORIYA_GENERACIJ.md)). Слова «steady» и «4/4» из анти-словаря BoB ([Слепые зоны:88](file://Слепые%20зоны%20анализа%20260%20треков.md)).
- **Дрон.** TASTE §2: «ANTI-HUM: не писать `long reverb tail`/`sustained drone`» ([TASTE.md:22](file://TASTE.md)). Вердикт по Divano: «органный бурдон — не нравится … слово organ drone — не писать» ([ISTORIYA_GENERACIJ Divano:20](file://ISTORIYA_GENERACIJ.md)). При этом:
  - v3 ядра открывается «a soft synth drone» ([v3_treblo_style.txt:1](file://v3_treblo_style.txt));
  - гипнотический остров — «a subtle synth drone», хотя в его же Suno Exclude стоит «organ drone» ([suno_style.txt:1](file://suno_style.txt); [suno_exclude.txt:1](file://suno_exclude.txt)).
  
  Валидатор проверяет только точную фразу «sustained drone» ([validate_package.py:59](file://validate_package.py)), поэтому «synth drone» проходит.
- **Растворение перед финалом.** §6 говорит: «“растворение” у сервисов уходит в гул», финал — только «clear final chord, clean stop» ([TASTE.md:63](file://TASTE.md)). v3 пишет «the voices fall away into the cathedral echo, then a clear final chord, clean stop» ([v3_suno_style.txt:1](file://v3_suno_style.txt)), а в разметке ACE и Gemini — «Outro - Voices fall away into the echo» ([v3_ace_lyrics.txt:36](file://v3_ace_lyrics.txt)). Валидатор проверяет только последние слова, поэтому середина фразы проходит. В Suno Exclude v3 стоит «fade out» ([v3_suno_exclude.txt:1](file://v3_suno_exclude.txt)). Получается, что стиль просит затухание голосов, а запрет его отсекает.
- **Шёпот.** Против шёпота у ACE работает только позитивная фраза «every word sung on pitch to the very end»: на Divano ACE шептал в конце ([ISTORIYA_GENERACIJ Divano:14](file://ISTORIYA_GENERACIJ.md); [acemusic-recept-po-partiture.md](file://acemusic-recept-po-partiture.md) п.5). Эту фразу содержит только dream-pop («sings every word on pitch», [ace_style.txt:1](file://ace_style.txt)). В v3 ядра и у гипнотического острова её нет ни в одном сервисе. Гипнотический Suno держит «whisper» в Exclude, а Treblo и ACE — нет. Кроме того, в ACE-разметке гипнотического острова стоит «[Verse 2 - Breathy flute theme, …]» ([ace_lyrics.txt:16](file://ace_lyrics.txt)): слово «breathy» рядом с куплетом может уйти в голос. Это моё предположение, не проверено.
- **У ACE нет поля запретов.** Валидатор: «acemusic: поля exclude нет — запреты в style» ([validate_package.py:49,158](file://validate_package.py)). Навык сервиса велит писать «no …» в style ([ACE skill lyrics](https://acemusic.ai), получено через `get_skill lyrics`). Опыт проекта: «no drums» тянет барабаны ([acemusic-recept-po-partiture.md](file://acemusic-recept-po-partiture.md) п.5). Ни один ACE-стиль не закрывает мужской голос, а для v3 и гипнотического острова это главный известный риск: у Divano голос пропадал и выходил мужской ([ISTORIYA_GENERACIJ Divano:16](file://ISTORIYA_GENERACIJ.md)). Документация сервиса и опыт проекта противоречат друг другу. Позитивная замена — «adult female soprano lead in front, choir behind» ([registr-merit-po-solistu.md](file://registr-merit-po-solistu.md)).
- **Предел длины ACE.** README и память говорят «≤ 512» ([cheklist-pered-generaciej.md](file://cheklist-pered-generaciej.md)). Валидатор считает до 1000 (`ЛИМИТ … "acemusic": {"style": 1000}`, [validate_package.py:50](file://validate_package.py)); в `v3_VALIDATION_ace.json` записано «512 / 1000». Документация открытой ACE-Step 1.5 даёт 512 знаков на caption ([ACE-Step 1.5 INFERENCE.md](https://huggingface.co/TTS-AGI/ACE-Step-1.5-Backup/blob/main/code/docs/en/INFERENCE.md); [fal.ai ACE-Step 1.5](https://fal.ai/models/fal-ai/ace-step-1.5/api)). Промпты укладываются (v3 ровно 512), но валидатор лишнюю длину не поймает.
- **Мужской голос в Treblo.** В v1–v3 ядра «male vocalist» убран из Avoid ([README:11](file://README.md); [v3_treblo_avoid.txt:1](file://v3_treblo_avoid.txt)). У островов он есть ([treblo_avoid.txt острова:1](file://treblo_avoid.txt)). В Suno ядра «male vocals» исключён. Политика по мужскому голосу между сервисами одного пакета разная, и для v3 Suno пишет «обязательно Vocal Gender Female — без него мужской вокал в хоре» ([README:24](file://README.md)).
- **Гипнотический Gemini расходится с остальными сервисами.**
  - «strings rising under the choir» есть только в Gemini, в Treblo, Suno и ACE струнных нет ([gemini_prompt.txt:1](file://gemini_prompt.txt)).
  - «Low end stays soft» и «warm unobtrusive bass» спорят с уроком Divano «пульс — басом».
  - В v3 Treblo в бридже нет «the pulse recedes», а в Suno, ACE и Gemini это есть ([v3_treblo_style.txt:1](file://v3_treblo_style.txt)).
- **Гипнотический остров: «synth lead», «bell-like arpeggio» в позитиве при «80s synth», «italo disco» в Exclude.** Гайды по Suno советуют проверять, не просит ли позитив то, что исключено, и держать список коротким ([Suno help: exclude](https://help.suno.com/en/articles/3161921); [jackrighteous guide](https://jackrighteous.com/blogs/guides-using-suno-ai-music-creation/negative-prompting-suno-v5-guide) — блог, не официально). Exclude: 22 пункта у гипнотического острова, 26 у dream-pop.
- **Короткие части в лирике.** Навык ACE: «about 4 lines a section. Too few lines makes the model ramble or end early» ([ACE skill lyrics](https://acemusic.ai)). Припев ядра — 3 строки, бридж — 2 ([lyrics.txt:10-13,26-28](file://lyrics.txt)). Бридж dream-pop — 2 строки ([ace_lyrics.txt:27-29](file://ace_lyrics.txt)).
- **Gemini и длина.** Lyria 3 Pro делает треки «up to approximately three minutes», Lyria 3 Clip — 30 с ([Google: Build with Lyria 3](https://blog.google/innovation-and-ai/technology/developers-tools/lyria-3-developers/)). Нумерованного BPM в документации нет, только «Set a specific tempo (e.g., Fast, slow)» и параметры «Tempo or Key» в текстовом режиме. Значит, «around 74 bpm», «about 100 bpm», «About 96 bpm» в Gemini — неподтверждённый рычаг. 3:00 короче «полосы» любимой длины 230–260 с ([Вкус Laimis по 260:49](file://Вкус%20Laimis%20по%20260%20трекам.md)), а ACE и Suno заказаны на 225–240 с. Сравнивать дубли разных сервисов по арке на разной длине некорректно.

### Inferences
- Для Treblo у гипнотического острова BPM нужно убрать и ощущение задавать событием («slow ceremonial sway»). «Synth drone» заменить на то, что движется: «warm pads breathing slowly». «Fall away into the echo» убрать, финал оставить только из белого списка.
- В каждый ACE-стиль, где поют, нужна одна позитивная строка роли голоса и «every word sung on pitch to the very end».
- Валидатору стоит добавить проверку «drone» в любом виде, BPM для Treblo и предел ACE 512. Это предложение, файлы не менялись.

### Gaps
- Парсит ли Treblo BPM на деле, документации не нашёл. Известен только случай с 122 BPM против 103.
- Есть ли у acemusic.ai свой предел caption, отличный от 512 открытой ACE-Step, публичной страницы сервиса я не нашёл. Цифра 1000 в валидаторе ничем не подтверждена.

## Вопрос 3. Где промпты описывают медиану вместо движения и арки

### Takeaway
Лучше всего урок «медиана — не рецепт» усвоен в арке: тихий вход, волны, затишье в бридже, большой последний припев. Хуже — в фактуре и прилагательных: v3 сознательно разредил движение в начале, тихие прилагательные повторяются в каждой фразе, а dream-pop переносит медиану ядра (поздний пик) вместо собственной формы острова.

### Cited Findings
- **Урок.** Промпт по статистике дал «то, что хотели, но скучно». Удачный вариант — тот, где есть движение фактуры (4.3 атаки/с против 3.4), арка от интимного к кульминации и контраст. «Не повторять “тихие” прилагательные в каждой строке» ([mediana-ne-recept.md](file://mediana-ne-recept.md)).
- **v3 ядра — счёт тихих слов.** В Suno-стиле: «almost in silence», «soft synth drone», «a few shimmering harp notes», «faint synth arpeggio», «soft, rounded», «gentle», «far behind», «hush», «long echoes», «from afar» ([v3_suno_style.txt:1](file://v3_suno_style.txt)). Глаголов непрерывного движения нет. В v1 был «a harp rippling quietly, the harp keeps moving all the way» ([treblo_style.txt:1](file://treblo_style.txt)) — именно та формула, которую отчёт приводит как образец носителя движения ([Слепые зоны:126](file://Слепые%20зоны%20анализа%20260%20треков.md)). В v3 она заменена на «a few shimmering harp notes».
- **Медианные цифры вместо событий.** «around 74 bpm felt» и «about 100 bpm» — медианы, а не события. Первое правило перевода: «событие вместо координаты» ([Слепые зоны:117](file://Слепые%20зоны%20анализа%20260%20треков.md)).
- **Dream-pop.** «Each section adds one colour» — хорошее событие. «slow half-time groove that sways rather than drives», «hazy», «soft», «gentle», «soft-edged», «softly breathy», «soft brushed kit», «soft harmony» ([treblo_style.txt:1](file://treblo_style.txt)) — снова череда тихих прилагательных. Финал «hook rising highest» перенесён из ядра, а не взят из формы острова (вопрос 1). У рецепта Torrini, который зашёл, были конкретные события: «Opens bright in A major and settles into A minor from the chorus onward», «harmony turning only twice a minute», «two instrumental stretches inside» ([TREBLO_PROMPT Torrini](file://TREBLO_PROMPT.txt)). В пресете острова их нет.
- **Гипнотический остров — движение есть:** «synth layers evolve and drift across the stereo field», «flute and synth lead carry the theme», «flute theme returning». Есть и рисунок из слуха Laimis: «куплеты отрывисто, припевы в полёте» ([README:12](file://README.md)). Не хватает события, которое отличает остров по данным: голос с первых секунд в тишине (вопрос 1). Нет и единичного удара: «огромные барабаны один раз 1:08–1:10» ([ISTORIYA_GENERACIJ Divano:7](file://ISTORIYA_GENERACIJ.md)). Такое событие работает против монотонности.
- **Gemini везде размечен ровными кусками по 20–30 с.** Вступление 0:00–0:20/0:25 — это 11–14 % от 3:00. «Интро у верхней четверти лежит в узком коридоре около 6–10 % длины» ([Вкус Laimis по 260:49](file://Вкус%20Laimis%20по%20260%20трекам.md)), так что это немного длиннее коридора.

### Inferences
- В v3 нужно вернуть непрерывно движущийся носитель с первых секунд: арфа или щипковые «keeps rippling all the way», арпеджио растёт поверх, а не вместо. Тихих прилагательных — не больше одного на фразу.
- Dream-pop нужно строить на событиях Torrini и острова (смена лада, медленная гармония, инструментальные отрезки), а не на кульминации ядра.

### Gaps
- Порог 3.6–4.3 атаки/с измерен на 5–6 треках без контрольной группы ([Слепые зоны:113](file://Слепые%20зоны%20анализа%20260%20треков.md)). Что он верен для электронных островов, не проверено.

## Вопрос 4. Что менять в caption для запуска ACE v1.1 по партитуре

### Takeaway
Когда подана партитура, мелодию, ритм, темп, тональность, гармонию и длину задают ноты: `Q:`, `K:`, аккорды, `% section`. Из caption нужно убрать всё, что их дублирует или может им противоречить. Остаются тембр, манера голоса, роли инструментов, пространство, кто поёт и кто отвечает, а также арка по частям. Разметку лирики нужно упростить до голых меток в порядке `% section`.

### Cited Findings
- **Навык ACE, с партитурой:**
  - «The lyric sections must match the score's `% section` comments in the same order … Plain tags work best here: `[verse]`, `[chorus]`»;
  - «About one lyric line per 2 bars … roughly as many syllables as the phrase has notes»;
  - «A section with no words (intro, solo) still gets its tag, with no lines under it»;
  - длина «follows the score (max 450 s)», `duration_sec` — «for v1 only, with no score».
  
  Источник: `get_skill lyrics` ([ACE Music](https://acemusic.ai)).
- **Формат партитуры:** только голоса `Vocal` и `Ins` («Nothing else — no `V:1`, `V:Piano`, `V:Bass`»); «Chords make v1.1 follow your harmony»; темп `Q:1/4=<bpm>` ([get_skill score-format](https://acemusic.ai)). Отсюда: хор, эхо и второй голос в ноты не записать, их держит только caption.
- **Опыт проекта:** «темп только в Q:»; не называть ненужное; ACE пишет голос на октаву выше звучания, регистр строки = нужный голос; «every word sung on pitch to the very end» против шёпота; концовка из белого списка ([acemusic-recept-po-partiture.md](file://acemusic-recept-po-partiture.md) п.2–5; [partitura-reshaet-kto-poyot.md](file://partitura-reshaet-kto-poyot.md)). В зашедшем Pie Jesu стиль описывал «adult female soprano» ([там же](file://acemusic-recept-po-partiture.md)).

**Что убрать из caption**
- Темп и метр: «about 100 BPM, steady 4/4», «slow, unhurried», «half-time feel». Темп — в `Q:`; ощущение половинного счёта — нотами (крупные длительности), а не словом. Для Treblo этот путь не годится: из ABC он берёт тональность, темп, форму и длину, а мелодию пишет свою ([Слепые зоны:107](file://Слепые%20зоны%20анализа%20260%20треков.md)).
- Лад и гармонию, если они не совпадают с аккордами: «warm major key with minor shadows» (v3), «dark minor key with a luminous lift» (гипнотический), «soft minor turning major» (dream). Оставлять только когда аккорды партитуры действительно это делают (bVI/iv в мажоре, поворот в мажор).
- Рисунок мелодии, который задают ноты:
  - «notes struck cleanly and held», «long legato lines», «clean held notes», «moving between notes in clean direct steps» (ядро);
  - «verses short and detached, choruses long legato» (гипнотический);
  - «its hook rising highest» (dream).
  
  Если партитура не такая, подпись спорит с нотами. Если такая — повторяет их. Манеру звука (прямой тон, лёгкость) оставить: это тембр, а не ноты.
- Указания в метках частей ([v3_ace_lyrics.txt](file://v3_ace_lyrics.txt), [ace_lyrics.txt гипн.](file://ace_lyrics.txt), [ace_lyrics.txt dream](file://ace_lyrics.txt)): «[Verse 1 - Soprano alone over harp and strings]» → «[verse]». Порядок и имена — строго как `% section` (verse / chorus / bridge / outro / intro). Арка по частям переходит в caption одной фразой.
- Ответы в скобках «(veni)», «(ora)», «(hallway)» поются тем же голосом и занимают ноты строки `Vocal` ([lyrics.txt ядра:11-13](file://lyrics.txt)). Их нужно либо прописать нотами в `Vocal`, либо убрать из лирики и отдать хору словами в caption.
- Гласные во вступлении «A... a... o... e...» поются, только если под ними есть ноты в `Vocal`. Иначе intro — тег без строк, мелодия в `Ins`.
- `duration_sec` 225/240 в README ([README ядра:27](file://README.md); [README гипн.:33](file://README.md); [README dream:35](file://README.md)) для v1.1 с партитурой не действует. Длину задают такты × доли ÷ темп.

**Что добавить в caption**
- Кто ведёт: «adult female soprano lead in front, choir behind/answering» (ядро); у гипнотического острова — «warm low female alto lead, a high choir answers» по слуху о Divano «низкий тёмный альт» ([ISTORIYA_GENERACIJ Divano:6](file://ISTORIYA_GENERACIJ.md)). Плюс проверка регистра строки `Vocal`: медиана острова MIDI 62, у Divano 57.8. Слишком низкая строка даёт мужской голос, слишком высокая — детский ([registr-merit-po-solistu.md](file://registr-merit-po-solistu.md)).
- Роль строки `Ins`, названная инструментом:
  - у гипнотического — «a soft flute carries the instrumental theme between choruses» (это и есть `V: Ins`);
  - у dream — вибрафон или гитара с тремоло во вступлении;
  - у ядра — арфа или щипковые.
  
  В caption эта мелодия называется инструментом, иначе модель выберет тембр сама.
- То, чего нет в нотах: хор, эхо, пространство («cathedral reverb»), пульс и бас как роли (у гипнотического — «a soft bass pulse in eighths, gentle brushes» по уроку Divano), движение фактуры («harp keeps rippling all the way»).
- «every word sung on pitch to the very end» — во все три caption.
- Финал из белого списка ANTI-HUM, без «fall away into the echo».
- Для ударных при партитуре правило то же, что для v1: в «храм без ударных» не писать ни drum, ни pulse, ни groove ([acemusic-recept-po-partiture.md](file://acemusic-recept-po-partiture.md) п.5).

### Inferences
- После чистки caption каждого острова станет заметно короче 512 знаков. Освободившееся место лучше отдать ролям и движению, чем вернуть прилагательные.
- Одна партитура не сможет передать «куплеты отрывисто — припевы в полёте с эхом» целиком. Отрывистость задают ноты, эхо и хор — caption, то есть нужны оба канала.

### Gaps
- Как v1.1 решает спор, если caption говорит одно, а аккорды или `Q:` другое, документация не говорит. Есть только наблюдение проекта, что ACE отклонялся от заказанных параметров на v1.
- Inline `[M:]` против отдельной строки `M:` — противоречие не разрешено (см. соседнюю заметку [ace_partitura.md:36](file://ace_partitura.md)).

## Вопрос 5. Чего в описании и промптах не хватает

### Takeaway
Не хватает:
- безголосого оркестрового мира и мира «ровный пульс»;
- «clear diction»;
- голоса с первых секунд у гипнотического острова;
- событий формы Torrini у dream-pop;
- явной роли голоса в ACE;
- одинаковой длины для сравнения сервисов.

### Cited Findings
- Рабочий словарь ядра: «timeless, traditional, resonant, warm, rich, gentle, solemn, sacred, woodwinds, strings and cellos, clear diction, crescendos, climactic finale, returning home, melancholic yet» ([Слепые зоны:88](file://Слепые%20зоны%20анализа%20260%20треков.md)). «Clear diction» (27 % против 2 %) и «returning home» в §6 и в v3 не вошли. «comes home» был в v1 ([treblo_style.txt ядра:1](file://treblo_style.txt)).
- Голос у BoB весомее в миксе (24.5 % энергии против 15.6 %) ([Слепые зоны:74](file://Слепые%20зоны%20анализа%20260%20треков.md)). В v3 «far behind the voices» сказано про ударные, а прямого «voice in front» нет.
- Оркестровое переложение знакомой темы и безголосые треки — места 2–27 рейтинга v2 ([Вкус Laimis по 260:37](file://Вкус%20Laimis%20по%20260%20трекам.md)). В §6 пресета для них нет.
- Ровный по громкости пульс (синти-поп) любим наравне с аркой ([Вкус Laimis по 260:49](file://Вкус%20Laimis%20по%20260%20трекам.md)). В §6 он стоит только как то, чего вкус избегает.
- Любимые треки короче: 3.8 мин против 4.1 ([Промежуточный анализ:23](file://Промежуточный%20анализ%20260%20по%20пересчёту.md)). По моему пересчёту медиана длины у BoB 227 с, у гипнотического острова 254 с, у dream-pop 264 с. ACE заказан на 225/240 с, Gemini на 180 с.
- Язык: §6 — «Preferably Latin, other European languages» ([TASTE.md:51](file://TASTE.md)). У dream-pop английская лирика: для острова это верно (Morcheeba, Hooverphonic), но для BoB-мира арт-попа (латышский, французский) — нет ([Слепые зоны:96](file://Слепые%20зоны%20анализа%20260%20треков.md)). README острова этого выбора не объясняет.
- Мерки «что мерить на дублях» в README островов не учитывают пересчитанные признаки:
  - у гипнотического нет «когда вступает голос»;
  - у dream-pop «бас не громче голоса» противоречит оригиналам.
  
  Источники: [README гипн.:36-37](file://README.md); [README dream:38-39](file://README.md).

### Inferences
- §6 честнее называть «описанием трёх миров вкуса», а не «всего вкуса», и добавить в оговорки оркестровое переложение и латышский мир. В BoB их вместе 9 из 30.
- Для сравнения пресетов между сервисами нужна одна длина, около 225–240 с. Gemini до неё не дотягивает по пределу Lyria 3 Pro (около 3 мин).

### Gaps
- Почему в профиль не вошли латышский и чешский миры (это 9 из 30 BoB), из документов не видно. Решение Laimis по §6 «утвердил текст» не объясняет, был ли выбор осознанным.
- Языки Lyria 3 в Gemini-приложении: блог Google говорит только «different languages» без списка. Утверждение README «латыни нет в списке» я не проверил.
