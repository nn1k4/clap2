# TASTE.md — вкус Laimis: указатель на скилл + выжимка для промпт-писателя

Полный профиль — скилл `musical-essence-laimis` (v5.5; три CLAP-валидированных ядра, промпты ядер в `references/core_prompts*.md`) и память Cowork (`naire-core-v4-canon`, `piano-allergy-morning-review`, `blind-ear-findings-phase2`, `crack-pole-sweet-spot`, `third-core-dark-sacral`, `second-core-downtempo-groove`, `taste-is-mood-dependent`). Здесь — только то, что нужно `prompt_writer` и `analyst` каждый день, с пометкой источника. Составлено в Сессии C (15.09.2026). Ничего из этого не заменяет ухо (закон №1): всё ниже — рецепт для ворот и промпта, не предсказатель.

## 1. Три ядра (генеративные рецепты; в CLAP они — один кластер, различие генеративное)

| ядро | что это | измеренные опоры | платформа |
|---|---|---|---|
| **Enaíra** — «сердце» (решение Laimis, июнь 2026) | аутентичный грув ERA (Ameno / Enae Volare): ~104 BPM (не 140), модальный A→C / Gm→Bb, дрон тоники, **halftime frame drum, не four-on-the-floor**, SATB псевдо-латинский распев, boys treble + женский хор как слой, без соло-сопрано | CLAP 0.87–0.89 (соседи Libera/Prizeman/ERA); эталон «Enaíra — Enae Volare (Tēma+audio) #2» 9.2/10 (describemusic), рекорд близости +0.949 (`Enaira_PROVEN_Aminor_PROMPT.txt`, W12/S50/A25) [Ж память] | SUNO Cover + референс; Sonauto/Treblo дрейфует в оперу/клуб |
| **Naíre** — сакральная грань-спутник | sacred Baltic neoclassical choral / ethereal requiem art-pop, ~72 BPM, A minor→C major, парящее сопрано + ghostly boys treble, без ударных, warm dark timbre, wide dynamics, intimate chapel scale | CLAP 0.90–0.92; HF-порог 0.16 % — **только для этого полюса** | SUNO Mode A |
| **Naktéa** — ночной европейский электро-шансон (канон 04.08.2026) | промпт Treblo зафиксирован Laimis **без EXCLUDE**; слепо три «зашло» | память `naktea-fourth-core`; батч с piano-словами в EXCLUDE — все «3» (словарное отравление) | Treblo |

Измеренные константы favorites против библиотеки (atomize, 50 треков, [И] июнь): центроид 1330 Гц vs 1927 (теплее/темнее — главный маркер), percussive 0.14 vs 0.41 (втрое меньше ударных), DR 14 vs 19; тональности Gm/Bb (Enaíra) + Am/C (Naíre) = 62 %.

## 2. Позитивный рецепт (что заводит — по слепым тестам 13–14.07 и вердиктам)

- **Слоёный перекличный вокал** (несколько женских голосов, call-and-response, хор как слой) + **мелодическая логика**: тональный центр, мотив 3–5 нот, повтор с вариацией (AAA/ABA), плавное движение — «рваная» мелодия без центра читается как эксперимент и не заходит.
- **Движение побеждает статику** (v4 «движение» 4/5 в плюс против v3.1 2/5).
- **Грув** с повторяющейся фразой + оркестровка — «что-то новенькое, даже зашло».
- **Оперный вокал — плюс при связной мелодии** (Callas «Pace, pace mio dio», Delibes «Lakmé», Paul Schwartz, Emma Shapplin); враг — не оперность, а бессвязность. Запрет `operatic vibrato, belting` в EXCLUDE пересмотрен.
- Медитативный убаюкивающий вокал, hauntology-призрачность (Preisner «Song for the Unification of Europe»), сакральный хор (ERA «Ameno»).
- Ведёт **виолончель / струнные / оркестр**; богатая ткань; cathedral depth с **чистым концом** (ANTI-HUM: не писать `long reverb tail`/`sustained drone`; финал `clear final chord, short tail, clean stop`; Audio Influence ≤ 25 % с дроновым референсом).

## 3. Что ломает

- **Рояль на переднем плане** — «аллергия на фортепиано», но **не абсолютная**: `p2_iter01_treblo_v2_06` зашёл полностью даже с ведущим роялем, потому что вокал слоёный и мелодия логичная. Формулировка Laimis (правило для промпта): враг — тонкая аранжировка + бессвязная мелодия; рычаг — не «убрать рояль», а «добавить слоёный вокал + мелодическую логику». Ворота рояля — `tools/analysis/pianino_i_sloi.py` (POL007), не слово `piano` в тегах (Л13).
- Цифровой песок (HF 8–11 кГц выше порога полюса) — грубый тормоз, не тонкий указатель: ниже 0.16 % HF не ловит тонкий песок (D 0.06 и J 0.07 с песком, B/L 0.11 без).
- Voices/persona SUNO поверх Cover — верхний шум.
- Чужая идиома сервиса (house/trance/edm/dance pop) при сакральной цели — era4 отвергнута воротами тегов и ухом одинаково.
- Артисты, поддерживающие российскую агрессию, — исключены (скилл).

## 4. Что НЕ предсказывает «зайдёт» (не писать «понравится» на основании этого)

CLAP-близость к ядру (AUC 0.594, p=0.149; «полюса трещины» провалили тест — память `crack-pole-sweet-spot`), crest, джиттер, порядок в LISTEN_LIST (Divano #5/#18 на местах 1–2 — совпадение). Единственный измеренный предиктор брака — HF % (AUC 0.955), и то как отсев. Ворота — сортировка показа, не отсев: весь батч идёт Laimis (память `gates-calibrate-to-original`). Вкус зависит от настроения: единичное высказывание — наблюдение с датой, не закон (`taste-is-mood-dependent`).

## 5. Открытые вопросы вкуса (для Сессии F и дальше)

- Яркость ERA-ядра: мерить по стемам оригинала **до** промпта (центроид `other` ≥ оригинала при `drums` ≤); слово `bright` без замера — без носителя.
- Divano/Aveluma как рабочий пример Enaíra: промпт, переписанный под измеренную Aveluma, против копии Treblo-промпта — даёт ли больше «зашло» (n мал — наблюдение).
- Модель SUNO для ERA-грува: «master v5» vs «v6 Pro» vs кастомная «Aveluma Serani 6» + Max — по метаданным клипов и вердиктам.

## 6. Общий профиль вкуса (27.11.2026)

Собран из промежуточного анализа 260 треков по пересчёту (`reports/Промежуточный анализ 260 по пересчёту.md`; 30 треков best_of_the_best против 230),
прежних отчётов по 260 и двух раундов отзыва внешнего агента; Laimis утвердил текст. Это **описание эстетики всего вкуса**, а не промпт одного трека:
для генерации брать пресеты ниже, острова не смешивать в одном промпте (память `mediana-ne-recept`).

```
Core sound: Sacred neoclassical choral music blended with atmospheric, hypnotic electronica and ethereal European dream-pop. Melodic, immersive and otherworldly: ancient sacred beauty suspended inside modern electronic space.
Production: Natural, open and spacious, with wide dynamics and vast cathedral-like depth. Layered choirs, expressive strings, soft organ, atmospheric synth drones and shimmering arpeggios. Gentle, rounded rhythmic pulses and warm, controlled low frequencies. Every layer has its own space; nothing feels crowded or overly processed.
Lyrics & mood: Preferably Latin, other European languages (French, Italian, Latvian and others), or wordless vocals. Contemplative longing, mystery, luminous melancholy and quiet hope. Beautiful, emotionally expressive melodies rather than darkness or solemnity for its own sake.
Vocals: Light, pure, crystalline voices of any gender or age; preferably clear straight tone with minimal vibrato. Clean note attacks, sustained notes and expressive legato phrases. The choir answers, overlaps and gradually surrounds the lead.
Structure: Quiet atmospheric entrance, gradual growth in waves, steady hypnotic movement beneath long melodic lines, emotional peak in the last third. A memorable melodic resolution, with either a short, full final chord or a spacious, natural dissolution, depending on the composition.
Avoids: Autotune, vocoder, rap, aggressive dance beats, harsh or dominant bass, excessive vocal slides and melisma, constant vibrato, harsh transients, overcrowded arrangements, and long static passages without melodic or rhythmic development.
```

Опоры в замерах (BoB против остальных 260): пик громкости на 0.72 длины против 0.37; начало тише середины на 4.2 дБ против 1.1; размах громкости
9.0 против 5.9 дБ; скольжений голоса 4.3 против 8.8 в минуту; «всё остальное» (струнные/синт/орган) 16.7 % энергии против 7.3 %; низ 16.5 % против 28.7 %;
ударные звучат 77 % времени против 89 % (у 22 из 30 — больше 60 %, совсем без ударных 4); неанглийский голос 65 % против 24 %; обработка голоса 20 % против 50 %.
Концовка короче (2.6 % длины против 7.9 %) — признак слабый, поэтому в профиле два вида финала.

Оговорки:
- **В генерации финал — всегда из белого списка ANTI-HUM** («then a clear final chord, clean stop»): «растворение» у сервисов уходит в гул. Это правило сервиса, не вкуса.
- Профиль не покрывает острова французского шансона и эстрады 70-х.
- Хор не обязателен: голос с электронным пульсом без хора — тоже внутри профиля.

Пресеты (промпты — `per_track/2026-11-27_yadro_vkusa_260/`, README там же; не запускались на 27.11):
1. **Sacred Neoclassical Choral** — без ударных, оркестр и хор, полный финал → `v1` (`treblo_style.txt` и др.).
2. **Hypnotic Sacred Electronica** — хор + мягкий ритуальный half-time пульс, синт-пространство → `v3_*` (рекомендуемый).
   Расширенный вариант под ERA / Enigma / Deep Forest (минор, ~100 BPM в half-time, хор то ведёт, то слоем, тему несут флейта и синт) → `per_track/2026-11-27_ostrov_gipnoticheskaya_elektronika/`.
3. **Nocturnal Dream-Pop / Ethereal Trip-Hop** — близкий женский голос внутри мягкого half-time грува, ведущий мягкий бас, вибрафон, гитара с тремоло → `per_track/2026-11-27_ostrov_dream_pop/`.
   Замер 32 треков острова: бас громче (32 % против 25 %), голос скользит вдвое чаще и с вибрато — правила ядра «лёгкий низ» и «без скольжений» к этому острову НЕ применять.
