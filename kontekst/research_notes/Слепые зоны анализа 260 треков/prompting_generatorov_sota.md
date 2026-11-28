# Промптинг и кондиционирование музыкальных генераторов: состояние на ноябрь 2026

Дата сбора: 2026-11-12. Пометки достоверности у каждого пункта:
**[офиц.]** — официальная страница разработчика, прочитана целиком;
**[статья]** — научная статья (arXiv / OpenReview);
**[тест автора]** — сторонний автор, собственные прогоны, не слепые;
**[фольклор]** — сторонний гайд без показанных данных;
**[сниппет]** — взято из поисковой сводки, сама страница не открывалась, проверять перед использованием.
Всё старше середины 2025 помечено «возможно устарело».

---

## 1. Suno: какая версия актуальна, как читается Style, Exclude, теги, вокал, арка, Cover/Persona/Upload, слайдеры, Studio, мелодия

### Takeaway
Актуальное семейство — **v6 / v6-wild / v6-mini (9 сентября 2026)**; официально у Suno не описано, как именно разбирается поле Style, поэтому всё про порядок, «вес первых слов» и оптимальное число дескрипторов — фольклор или единичные тесты. Самый важный проверенный факт 2026 года: при включённом слайдере **Variety** Suno сам переписывает ваш стиль на каждом дубле, а разброс между двумя дублями одного промпта может превышать эффект правки промпта — значит, сравнивать промпты можно только при Variety = Off и на нескольких дублях.

### Cited Findings

**Версии и что изменилось в 2026**
- [офиц.] 9 сентября 2026 вышло семейство v6: v6 — флагман («reliable, precise and consistently delivers polished music»), v6-wild — для исследования, менее предсказуем («unexpected, textured and ambitious results»), v6-mini — быстрый, доступен всем; v6 и v6-wild только на платных планах. — [Suno release notes: Introducing v6](https://suno.com/release-notes/introducing-v6)
- [офиц.] В том же анонсе: частичная правка песни простым языком с сохранением остального (пример «Change the chorus so it's sung by a gospel choir»), мэшап из нескольких источников, «Sample the riff at 0:45, isolate the guitar, build a beat around it», создание «по вайбу» референса, мультимодальный вход (текст, голосовые заметки, изображения, видео), правка одной строки текста без перегенерации. — [Introducing v6](https://suno.com/release-notes/introducing-v6)
- [офиц.] 26 марта 2026 — v5.5: Voices (петь своим голосом), Custom Models (обучение персональной версии модели минимум на 6 своих треках), My Taste (учит жанры/настроения и применяет их через Magic Wand). Максимум треков, тарифы и то, что именно выучивается, на странице не указаны. — [Introducing v5.5](https://suno.com/release-notes/introducing-v5-5-voices-custom-models-and-my-taste)
- [офиц.] Лента релизов 2026: Mashup и Sample (20.01), Sounds — лупы и сэмплы с тональностью и темпом (27.01), Studio 1.2 — Remove FX, Warp Markers, размер такта, Alternates (16.02), вокальный пол в мобильном приложении (14.05), Stem Separation — Advanced Split почти на 100 инструментов (Premier), Split from Mix, Auto Split на 12 категорий (11.06), Duration Slider на вебе для v5.5 (20.07), Studio 2.0 — MIDI, генерация из чат-строки, эффекты, синтезатор, автоматизация, только Premier (13.08), улучшенное MIDI→аудио и стемы из MIDI-клипов через чат-строку (17.09), общие Custom Models с удвоенным числом входов на Premier (15.10), Suno MCP beta — создание/загрузка/ремикс из чат-клиентов (28.10), Studio: тонкая подстройка высоты в полутонах и центах (29.10). Самая свежая запись — 6 ноября 2026 (Daily Song Challenge); новой модели после v6 в ленте нет. — [Suno release notes](https://suno.com/release-notes)
- [тест автора] На аккаунте автора гайда v5 и более ранние модели после выхода v6 выбрать нельзя; в выборе модели есть «Custom Model (Beta)» за 100 кредитов; Suno заявляет, что v6 обучена на новом датасете совместно с Warner Music Group, BMG и Believe. — [HookGenius: Suno v6 guide, 09.09.2026, обновл. 22.10.2026](https://hookgenius.app/learn/suno-v6-guide/)
- [тест автора, не подтверждено] Лимит скачиваний 20/мес на стандартном и 60/мес на премьер-плане, по словам автора связан с изменением условий. — [MindStudio, 17.09.2026](https://www.mindstudio.ai/blog/suno-v6-vs-yue2-music-generation)

**Поле Style: длина, разбор, порядок**
- [тест автора] Счётчики композера v6: Style — 1000 символов, Lyrics — 5000; совпадает с v5.5. — [HookGenius v6 guide](https://hookgenius.app/learn/suno-v6-guide/)
- [сниппет] Сторонние гайды утверждают, что текст сверх 1000 символов обрезается без предупреждения. — [HookGenius v6 guide](https://hookgenius.app/learn/suno-v6-guide/)
- [тест автора] **Variety**: по FAQ Suno слайдер «is designed to introduce variety in your outputs by adjusting and updating your style prompts», значение 0 позволяет «retain full control of your style tags». Тест 22.10.2026: при Variety = Normal стиль был переписан на всех 30 дублях; при Off сохранён дословно на 52 из 54. — [HookGenius v6 guide](https://hookgenius.app/learn/suno-v6-guide/)
- [тест автора, одно наблюдение] Слово «capo» было прочитано как имя артиста и заменено на «German Rap, Hip Hop», стиль при этом приведён к нижнему регистру без пунктуации — то есть перед моделью стоит переписывающий слой, который может подменить случайное слово жанром. — [HookGenius v6 guide](https://hookgenius.app/learn/suno-v6-guide/)
- [тест автора] Разница между двумя дублями одной генерации может превышать эффект правки промпта. — [HookGenius v6 guide](https://hookgenius.app/learn/suno-v6-guide/)
- [тест автора, без цифр] «Сладкая зона» 4–7 дескрипторов: меньше четырёх — модель заполняет пробелы усреднёнными дефолтами (при двух дескрипторах — «radio-friendly male vocal»), больше семи — дескрипторы конкурируют и «мутят» результат. Рекомендуемый состав: жанр/поджанр, темп/энергия, ключевые инструменты, вокал, продакшн, настроение. Про порядок и «вес первых слов» автор ничего не утверждает. — [Blake Crosley, 04.08.2026](https://blakecrosley.com/blog/suno-style-field-style-influence)
- [фольклор] Имена артистов ненадёжны и могут фильтроваться; микшерный жаргон (sidechain compression) игнорируется; точный BPM — ориентир, а не метроном. — [Blake Crosley, 04.08.2026](https://blakecrosley.com/blog/suno-style-field-style-influence)
- [сниппет, фольклор] «Мета-теги сильнее всего действуют в первых 20–30 словах и на границах секций»; параметрические теги вида `[Reverb: 30%]`, `[BPM: 120]` в поле текста не разбираются. — [поисковая сводка по гайдам: Blake Crosley V5.5 reference](https://blakecrosley.com/guides/suno), [HookGenius, июнь 2026](https://hookgenius.app/learn/suno-prompting-june-2026/)

**Exclude / негативы**
- [офиц., возможно устарело] Exclude Styles введён 19 сентября 2024; отдельной официальной статьи о его поведении в 2026 не найдено. — [Suno release notes](https://suno.com/release-notes)
- [тест автора] В v6 термины Exclude показываются в стиле с минусом, сохранённый промпт не меняется; негатив, написанный прямо в поле Style, читается как указание включить названное. — [HookGenius v6 guide](https://hookgenius.app/learn/suno-v6-guide/)
- [фольклор, без ссылок на документацию и без собственных тестов] Exclude действует вероятностно («can reduce a behavior without guaranteeing…»); рекомендуется 1–3 близких исключения, а не длинный чёрный список; если исключаемый элемент выполнял музыкальную работу, нужно назвать, что его заменяет; сначала убрать из позитивного промпта слова, подразумевающие нежелательный элемент. — [Jack Righteous, 24.09.2025, обновл. окт. 2026](https://jackrighteous.com/en-us/blogs/guides-using-suno-ai-music-creation/negative-prompting-suno-v5-guide)

**Теги в тексте, пропевание скобок**
- [тест автора, одно наблюдение] В v6 собственное описание готового трека упомянуло «whispered French bridge» — деталь, которая была только в секционной подсказке в тексте, не в Style. Автор делает вывод, что v6 читает исполнительские указания по секциям. — [HookGenius v6 guide](https://hookgenius.app/learn/suno-v6-guide/)
- [сниппет, фольклор, эпоха v5.5] Теги — в поле Lyrics, одно-два слова, каждый на своей строке над тем, чем управляет; `[Choir]` числится в списках вокальных тегов; жанровое слово в скобках в тексте (`[synthwave]`) чаще пропевается; выдуманные длинные теги («[sick drop here]») сбивают разбор и иногда озвучиваются. Подтверждения, что «boy soprano» или «treble» — распознаваемые теги, не найдено. — [Blake Crosley V5.5 reference](https://blakecrosley.com/guides/suno), [HookGenius: lyrics formatting](https://hookgenius.app/learn/suno-lyrics-formatting/)

**Слайдеры**
- [офиц.] Creative Sliders доступны в Custom mode: Weirdness от «Safe» до «Chaos», 50 % — «нормальный» результат; Style Influence от «Loose» до «Strong»; Audio Influence появляется только при Audio Upload. Механизм и дефолт Style Influence не документированы. — [Suno Help: Creative Sliders](https://help.suno.com/en/articles/6141377)
- [тест автора] Style Influence по умолчанию 50 %; на Loose при повторных прогонах первыми выпадают самые специфичные дескрипторы; Weirdness лучше держать в центре и поднимать, когда результат усреднённый — при Strong он даёт более рискованную аранжировку внутри заданного стиля. — [Blake Crosley, 04.08.2026](https://blakecrosley.com/blog/suno-style-field-style-influence), [HookGenius v6 guide](https://hookgenius.app/learn/suno-v6-guide/)

**Cover / Persona / Voices / Upload / Inspire / мелодия**
- [офиц., возможно устарело] Covers введены 12.09.2024, Personas — 31.10.2024. — [Suno release notes](https://suno.com/release-notes)
- [сниппет] По FAQ Voices кнопку Personas в Create заменили Voices, а Style Personas остались внутри меню Voices; анонс v4.5 (май 2025, возможно устарело) разрешал совмещать Covers и Personas. — [Jack Righteous: Personas 2026](https://jackrighteous.com/en-us/blogs/guides-using-suno-ai-music-creation/suno-ai-personas-update-dec-2025-what-changed-how-to-use-it), [Suno blog: v4.5](https://suno.com/blog/introducing-v4-5)
- [офиц., статья старая — около 16 месяцев] Add Vocals работает только на загруженных треках или сгенерированных инструменталах, бета для Pro/Premier. — [Suno Help: Add Vocals](https://help.suno.com/en/articles/6882817)
- [сниппет] Inspire строит новый трек по плейлисту ваших песен, а не по загруженному аудио; Add Instrumental строит сопровождение вокруг вокала. — [Jack Righteous: features guide](https://jackrighteous.com/en-us/blogs/guides-using-suno-ai-music-creation/suno-v45-plus-features-guide)
- [офиц.] Мелодический вход: в анонсе v6 — голосовые заметки как стартовый материал; в Studio 2.0 — MIDI-клипы, MIDI→аудио, стемы из MIDI по промпту в чат-строке (Premier). — [Introducing v6](https://suno.com/release-notes/introducing-v6), [Suno release notes](https://suno.com/release-notes)

### Inferences
- Для задачи (а) «воссоздать конкретный трек» текст в Suno — слабый рычаг по сравнению с аудио-кондиционированием: Cover/Upload + Audio Influence держат мелодию и форму, Style описывает только то, что должно отличаться или удержаться в тембре. Это согласуется с наблюдением проекта «референс копируется, текст дрейфует».
- Перед любым A/B промптов: Variety = Off, фиксированные слайдеры, минимум 3–4 дубля на вариант — иначе меряется шум переписывающего слоя, а не промпт.
- Случай «capo → German Rap» означает, что редкие слова в Style опасны: слой перед моделью может принять их за имя. Латинские и псевдоязыковые слова для вокала надёжнее держать в Lyrics, а не в Style.
- Мультимодальный вход v6 и MIDI в Studio 2.0 — единственный официально описанный путь мелодического кондиционирования в Suno; прямой загрузки партитуры/ABC в Create в релизных заметках нет.
- v6-wild — официальный аналог «поднять Weirdness»: кандидат для контролируемого разнообразия при неизменном промпте.

### Gaps
- Официального описания разбора Style (порядок, веса, предложения против тегов) у Suno не найдено; все утверждения на эту тему — фольклор.
- Max Mode: в официальных релизных заметках и в прочитанных гайдах не упоминается — не проверено, название и поведение подтвердить не удалось.
- Нет ни одного источника с проверкой тегов для детского дисканта, детского хора, бессловесного вокализа и латыни на v6; нет измерений соблюдения темпа и тональности на v6.
- Не проверено, как v6 изменил Cover и Audio Influence; официальной сравнительной статьи Cover/Persona/Upload/Inspire за 2026 не найдено.
- Вторая веб-служба проекта (формы Simple/Advanced, поле Avoid) по названию не искалась — данных нет.

---

## 2. Udio и другие коммерческие сервисы в 2026

### Takeaway
Udio после сделок с лейблами — закрытая площадка без скачивания; для этого проекта практически непригоден. Из остальных чётко документированы: Lyria (официальный гайд с `negative_prompt`, временными метками и секционными тегами, но, по сторонним данным, без аудио-референса) и Stable Audio (только инструментал). Сравнительные обзоры противоречат друг другу в версиях и функциях — им доверять нельзя без проверки по документации.

### Cited Findings
- UMG–Udio (29.10.2025): модель «walled garden» — сгенерированное нельзя скачать и вынести с платформы; скачивание отключено, в ноябре 2025 открывалось на 48 часов. — [Digital Music News, 31.10.2025](https://www.digitalmusicnews.com/2025/10/31/udio-downloads-disabled-umg-deal/), [DMN: everything we know](https://www.digitalmusicnews.com/2025/10/29/umg-udio-deal-everything-we-know/)
- WMG–Udio (19.11.2025): новый подписочный сервис, модели на лицензированной музыке; ремиксы, каверы и песни голосами согласившихся артистов. — [PR Newswire: WMG and Udio](https://www.prnewswire.com/news-releases/warner-music-group-and-udio-collaborate-to-build-a-new-licensed-music-creation-service-302620656.html)
- Затем соглашения с Merlin (январь 2026) и Kobalt. — [Music Business Worldwide](https://www.musicbusinessworldwide.com/after-universal-warner-and-merlin-deals-now-udio-inks-licensing-agreement-with-kobalt)
- [сниппет, источники расходятся] Один источник: с мая 2026 новая платформа в поэтапном запуске; другой: на конец сентября 2026 скачивание не восстановлено, платформа не запущена, дат нет. В марте 2026 Extend, Remix и Styles оставались доступны. — [Loop: What happened to Udio](https://music.loop.fans/ai/what-happened-to-udio), [Chartlex](https://www.chartlex.com/blog/business/udio-umg-walled-garden-explained-2026)
- Suno публично сопротивлялся модели «walled garden»; по сообщениям, это причина отсутствия мирового соглашения с UMG. — [Music in Africa](https://www.musicinafrica.net/node/382656)
- [офиц., по сниппету] Lyria: в гайде есть параметр `negative_prompt` с примером исключения ударных; темп задаётся числом BPM; текст под заголовком «Lyrics:», круглые скобки — бэк-вокал; секционные теги и временные подсказки (дроп на 12-й секунде, припев на 22-й). Формула Google Cloud: жанр → настроение → инструменты → темп и ритм → вокал и язык → текст. — [Google Cloud: Lyria prompt guide](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/music/music-gen-prompt-guide), [Gemini API: Lyria prompt guide](https://ai.google.dev/gemini-api/docs/lyria-prompt-guide), [Google Cloud blog: Lyria 3 Pro](https://cloud.google.com/blog/products/ai-machine-learning/ultimate-prompting-guide-for-lyria-3-pro)
- [сниппет, сторонний] У Lyria нет загрузки аудио и клонирования голоса; есть вход по изображению. — [molyin: Lyria 3 guide](https://molyin.com/guide/lyria-3)
- [сниппет, обзоры, противоречивы] Stable Audio 3 — только инструментал, без пения, есть правка и инпейнт участков; Mureka O2 — разделение на 5 и 12 стемов; ElevenLabs Music — упоминаются v2 (май 2026) и v2.5 (11.09.2026), обучен на лицензированных данных; у Suno и Udio нет официального публичного API. — [teamday.ai, сент. 2026](https://www.teamday.ai/blog/best-ai-music-models-2026), [musicapi.ai](https://musicapi.ai/blog/best-ai-music-api-2026), [undetectr](https://undetectr.com/blog/best-ai-music-generators-2026)
- [статья] В бенчмарке WildSongBench участвует «Mureka 9» с наивысшей среди коммерческих музыкальностью по SongBench (6,05) и худшей ошибкой произнесения (PER 0,117). — [YuE2, arXiv 2609.33757](https://arxiv.org/html/2609.33757v1)

### Inferences
- Для эфирно-хорового жанра с требованием скачивания и аудио-референса реальный выбор среди коммерческих — Suno; Udio исключён ограничениями, Stable Audio — отсутствием вокала.
- Lyria — единственный найденный коммерческий сервис с официально документированными временными метками в промпте: полезен для проверки гипотезы «арка задаётся таймкодами», но без аудио-референса не решает задачу (а).
- Расхождение «Mureka O2» против «Mureka 9» и «Lyria 3 / 3.5 / 3 Pro» в обзорах показывает, что номера версий в агрегаторах ненадёжны.

### Gaps
- Официальные страницы ElevenLabs Music, Mureka, MiniMax Music, Producer/Riffusion, ACE Studio не читались: наличие аудио-референса, мелодического входа, негативов и секционной правки для них не установлено.
- Текущий статус новой платформы Udio на ноябрь 2026 не подтверждён первичным источником.
- [сниппет] MiniMax-Music3 описан в блогах как модель с открытыми весами и потребностью 8–24 ГБ — не проверено. — [orcarouter](https://www.orcarouter.ai/blog/minimax-music3-vs-suno-v4)

---

## 3. Открытые модели: YuE2, ACE-Step 1.5, остальные; железо, LoRA, пение вместо речи

### Takeaway
Две модели реально подходят под T4 16 ГБ: **ACE-Step 1.5 (2B)** — с документированными reference/cover/repaint, параметрами BPM/тональности и обучением LoRA (но обучение официально требует ≥16 ГБ, обычно ~17 ГБ — на T4 впритык), и **YuE2-3B** с редактируемой ABC-партитурой и раздельными адаптерами AR (план: форма, мелодия) и NAR (тембр), которые сообщество запускает на 8 ГБ. Про «говорит вместо пения» прямых источников нет — только косвенные рычаги.

### Cited Findings

**YuE2**
- [статья] YuE2: единый 28-слойный AR–NAR Mixture-of-Transformers, ~3,58 млрд параметров, обучен на ~346 тыс. часов, контекст 24 576 позиций (целая песня), 48 кГц стерео VAE. Датировка arXiv — 27.09.2026. — [arXiv 2609.33757](https://arxiv.org/html/2609.33757v1)
- [статья] План — ABC-нотация: заголовки темпа, размера и тональности, аккорды, голоса вокальной и инструментальной мелодии. Режимы: создание (модель пишет партитуру по тексту и стилю, затем рендерит), правка (изменённая пользователем партитура фиксируется как префикс, остальное перегенерируется), кавер (SheetSage2 извлекает партитуру из записи, она рендерится под новым описанием стиля). Стиль и текст кондиционируют AR-поток, поддержан classifier-free guidance. — [arXiv 2609.33757](https://arxiv.org/html/2609.33757v1)
- [статья] Слепые экспертные сравнения (лучший из 8): против Suno v4.5 YuE2 предпочли 57,3 % к 30,5 %; с Suno v5 паритет (39,9 % к 40,4 %); Suno v6 предпочли 59,3 % к 31,6 %. По соответствию тексту лидирует Suno v5. Бенчмарк собственный (192 промпта). — [arXiv 2609.33757](https://arxiv.org/html/2609.33757v1)
- [сниппет] Выпуск YuE2-3B — 9 сентября 2026; веса CC BY-NC 4.0, код Apache 2.0; официальная цель — около 24 ГБ VRAM на Linux, веса BF16. Утверждение «4,5 ГБ» — из вторичного блога, не проверено. — [ComfyUI Wiki: YuE2](https://comfyui-wiki.com/en/models/yue2), [CPU3D](https://cpu3d.com/en/ainews/yue-vypusk-yue2-frontier-music-generation-with-symbolic-plan/), [ThakiCloud](https://thakicloud.com/tech-blog/en/owm/yue2-open-source-music-generation/)
- [карточка модели сообщества] LoRA на 100 треках (~5 ч): AR-адаптер rank 16, 1200 шагов, lr 1e-4, полные треки; NAR-адаптер rank 32, 1200 шагов, клипы по 60 с. **AR формирует структуру, мелодию и жанровое направление; NAR — аудио-фактуру (тембр).** Сила AR 0,3 — лёгкий оттенок, 0,8 — явный стиль с местом для вокала, 1,0 — максимум; NAR 0,5 — стартовое, заметно выше 1,0 — резкий ломкий звук. Проверено на одной карте 8 ГБ с `low_vram`; бюджет до ~8000 кадров (≈5 мин) комфортен; заполнение всего контекста (~16 мин) приводит к нехватке памяти. Датасет инструментальный — вокал этим LoRA не формируется; при заглушённом голосе советуют снизить `nar_scale`. Воспроизводится и продакшн-стиль обучающего материала (узкая полоса, простые барабаны). Дата не указана. — [HF: monsterovich/yue2-keygen-music-lora](https://huggingface.co/monsterovich/yue2-keygen-music-lora)
- [сниппет] Тренер LoRA для YuE2 в ComfyUI (19.09.2026): рекомендовано 24 ГБ, INT8-файл обучать нельзя, нужен bf16; среди первых отзывов — LoRA без слышимого эффекта, клонирование голоса заявлено как неработающее. Стандартный LoraLoader применил 3 адаптера из 8 — проверять, что адаптер действительно загружен. На 16 ГБ — нехватка памяти на песнях длиннее ~4:30–5:00 на этапе прослушивания при подготовке LoRA. — [ComfyUI Wiki news](https://comfyui-wiki.com/en/news/2026-09-19-yue2-lora-trainer), [comfy.icu: YuE2LoRA](https://comfy.icu/node/YuE2LoRA), [YuE2-Studio issue #149](https://github.com/timoncool/YuE2-Studio/issues/149)
- [офиц., YuE v1, январь–март 2025, возможно устарело] Промпт из трёх частей: жанровые теги, текст, референс-аудио. Устойчивый набор тегов — пять компонентов: genre, instrument, mood, gender, timbre; порядок свободный; опубликован список 200 самых частых тегов. Режим ICL: `--use_audio_prompt`, `--prompt_start_time`, `--prompt_end_time`; чекпойнты `…-cot` и `…-icl`. — [YuE README (копия)](https://huggingface.co/spaces/Nymbo/YuE/blob/main/ORIGINAL_README.md), [YuE, arXiv 2503.08638](https://arxiv.org/pdf/2503.08638)

**ACE-Step 1.5**
- [офиц.] Лицензия MIT. Базовые DiT 2B: base, sft (50 шагов), turbo (8 шагов). XL (4B) вышел 02.04.2026. Рекомендации по памяти: ≤6 ГБ — 2B turbo без LM, INT8 и выгрузка на CPU; 8–16 ГБ — 2B turbo/sft с LM 0,6B или 1,7B; 16–20 ГБ — 2B sft или XL turbo (XL ниже 20 ГБ только с выгрузкой); XL — минимум 12 ГБ с выгрузкой и квантованием. — [ACE-Step 1.5 GitHub](https://github.com/ACE-Step/ACE-Step-1.5)
- [офиц.] Функции: reference audio, cover, repaint/edit, разделение дорожек, Vocal2BGM, метаданные (длительность, BPM, тональность, размер), audio-to-caption, автооценка качества, пакет до 8 песен, длительность 10 с – 10 мин. — [ACE-Step 1.5 GitHub](https://github.com/ACE-Step/ACE-Step-1.5)
- [офиц.] Caption: формат (слова, теги, фразы) важен меньше содержания; измерения — жанр, эмоция, инструменты, тембровая фактура (warm, crisp, airy, punchy), эпоха, продакшн, вокал (пол, breathy, falsetto, choir), темп/ритм, подсказки структуры (building intro, fade-out ending). «Specific beats vague». Чем меньше написано, тем больше модель импровизирует. «Avoid conflicting words»; два способа разрешить конфликт — повторить нужный элемент или **превратить конфликт в эволюцию: описать стили как последовательность во времени, а не смесь**. BPM и тональность в caption не писать — только в параметрах. — [ACE-Step Tutorial](https://github.com/ACE-Step/ACE-Step-1.5/blob/main/docs/en/Tutorial.md)
- [офиц.] Теги в тексте: `[Intro]`, `[Verse]`, `[Pre-Chorus]`, `[Chorus]`, `[Bridge]`, `[Outro]`, `[Build]`, `[Drop]`, `[Breakdown]`, `[Instrumental]`, `[Piano Interlude]`, `[Fade Out]`, `[Silence]`; вокальные `[whispered]`, `[falsetto]`, `[harmonies]`, `[call and response]`, `[spoken word]`; энергетические `[low energy]`, `[building energy]`, `[dreamy]`. Комбинирование через дефис (`[Chorus - anthemic]`), не более 1–2 дескрипторов: **«Don't stack too many tags» — модель может пропеть текст тега**; сложные описания стиля — в caption. Круглые скобки — бэк-вокал; ВЕРХНИЙ РЕГИСТР — сильнее подача; растягивание гласных нестабильно; 6–10 слогов на строку. — [ACE-Step Tutorial](https://github.com/ACE-Step/ACE-Step-1.5/blob/main/docs/en/Tutorial.md)
- [офиц.] `reference_audio` задаёт глобальный акустический характер (тембр, сведение, манера, атмосфера) и **не несёт мелодию и ритм**; `src_audio` в задаче Cover несёт мелодию, ритм, аккорды, оркестровку; `audio_cover_strength` 0–1 (по умолчанию 1,0) — близость к структуре источника. Repaint — перегенерация участка 3–90 с с учётом контекста. — [ACE-Step Tutorial](https://github.com/ACE-Step/ACE-Step-1.5/blob/main/docs/en/Tutorial.md)
- [офиц.] Метаданные — якоря, не команды: результат может уйти на несколько BPM; надёжнее 60–180 BPM, обычные тональности, 4/4; противоречие метаданных и caption («slow ballad» при 160 BPM) сбивает модель. При настройке фиксировать seed, при поиске — менять; отбор по автооценке, затем ухом. — [ACE-Step Tutorial](https://github.com/ACE-Step/ACE-Step-1.5/blob/main/docs/en/Tutorial.md)
- [офиц.] LoRA: «~100 songs → 500 epochs; 10–20 songs → 800 epochs (for reference only)»; lr 1e-4, batch 1, grad accumulation 4, shift 3.0; **минимум 16 ГБ, рекомендовано ≥20 ГБ, типично ~17 ГБ**, длинные песни могут не поместиться, помогает gradient checkpointing. Подписи: JSON с caption/bpm/keyscale/timesignature/language; BPM и тональность брать из анализатора, не из LM («produces hallucinations»). Триггер-тег «currently has limited effect». LoKr (dim 64, alpha 128): «used to take an hour now only takes 5 minutes». Рекомендаций для сотен треков нет. — [ACE-Step LoRA Training Tutorial](https://github.com/ACE-Step/ACE-Step-1.5/blob/main/docs/en/LoRA_Training_Tutorial.md)
- [офиц.] Пример из README: 8 песен, около часа на RTX 3090. — [ACE-Step 1.5 GitHub](https://github.com/ACE-Step/ACE-Step-1.5)
- [фольклор] В ACE-Step негативный промпт действует только при CFG > 1; «No country» в негативе не гарантирует отсутствие жанровых черт. — [Z.Tools blog](https://z.tools/blog/ace-step-negative-prompt)

**Остальные**
- [статья] Генерацию песни по референсу поддерживают SongBloom, HeartMuLa и YuE. — [DiffSynth-Music, arXiv 2609.12774](https://arxiv.org/html/2609.12774v1)
- [сниппет, обзоры] LeVo/SongGeneration — три уровня инференса: 10, 22 и 28 ГБ; HeartMuLa — около 12 ГБ, вход: стиль, текст, необязательный референс; DiffRhythm 2 — от 8 ГБ, 12–16 ГБ для длинных песен, управление текстом; SongBloom требует референс-клип. — [It-Jim: best open-source music generators 2026](https://www.it-jim.com/blog/best-open-source-ai-music-generator/), [Firethering](https://firethering.com/open-source-ai-music-generators-studio-quality-songs/), [HeartMuLa](https://heartmula.github.io/)
- [статья] HeartMuLa лидирует среди открытых систем по музыкальности SongEval в таблице YuE2. — [arXiv 2609.33757](https://arxiv.org/html/2609.33757v1)

### Inferences
- На T4 16 ГБ: инференс ACE-Step 2B — с запасом; обучение LoRA ACE-Step — на границе (минимум 16, типично 17 ГБ), нужны gradient checkpointing и короткие клипы либо LoKr. YuE2: инференс на 8 ГБ подтверждён одним автором; обучение официальным тренером рассчитано на 24 ГБ, на 16 ГБ упирается в длину трека.
- Разделение ролей AR/NAR у YuE2 даёт конкретный план для «LoRA по островам вкуса»: NAR-адаптер — тембр и пространство (то, что слушатель называет «звуком»), AR-адаптер — форма и мелодика. Для острова с вокалом датасет обязан содержать вокал, иначе адаптер вокал не тронет.
- Для задачи (а) в открытых моделях есть два чистых канала: мелодия и форма — через ABC-партитуру (YuE2) или `src_audio` (ACE-Step), тембр — через `reference_audio` (ACE-Step) или NAR-LoRA (YuE2). Текст остаётся третьим, самым слабым каналом.
- «Говорит вместо пения»: единственные найденные документированные рычаги — не ставить в текст теги `[spoken word]`/`[whispered]` и не перегружать секционные теги (ACE-Step), держать слоговую длину строк пригодной для пения (6–10 слогов), описывать вокал позитивно в стиле. Это вывод по аналогии, не проверенный рецепт для YuE2.

### Gaps
- Нет ни одного источника о речи/шёпоте вместо пения у YuE/YuE2 и о способах лечения — проблема проекта в найденной литературе не описана.
- Официальный README YuE2 (формат тегов, параметры сэмплирования, аудио-промпт) не прочитан; в статье этих сведений нет. Вторая половина статьи (после 100 тыс. знаков) не прочитана.
- Нет отчётов об обучении LoRA на личной коллекции в несколько сотен разножанровых треков ни для одной модели; максимум найденного — 100 треков одного узкого жанра.
- Официальные требования к памяти SongBloom, LeVo, HeartMuLa, DiffRhythm 2, JAM и их поддержка LoRA не проверены по первоисточникам; JAM и MusicGen-melody не исследовались.

---

## 4. Как переводить анализ аудио в промпт: конвейеры, словарь, абляции, цикл с критиком

### Takeaway
Опубликованного замкнутого цикла «сгенерировать → сравнить с референсом → переписать промпт» не найдено; есть его части: одноразовое переписывание промпта с CLAP-поиском примеров (NeurIPS 2025) и CLAP + эстетический предиктор как награда при дообучении. Два предупреждения из статей прямо касаются проекта: CLAP почти не кодирует отрицание, а оптимизация под одну метрику порождает «взлом награды» — например, вставку вокалоподобных артефактов.

### Cited Findings
- [статья] «The Sound of Absence» (июль 2026): бенчмарк NegEval-Audio; аудио-языковые эмбеддинги типа CLAP распознают присутствующие события, но не связывают отрицание с нужным понятием; текстовый энкодер воспринимает отрицание как слабое возмущение; точность на вопросах с отрицанием падает ниже случайной. — [arXiv 2607.12290](https://arxiv.org/abs/2607.12290)
- [статья, 2024, возможно устарело] Языковые модели в музыкальных задачах не моделируют отрицание: точность хуже случайной (пример — рок-композиция без гитары). — [arXiv 2409.11449](https://arxiv.org/html/2409.11449v1)
- [статья] Переписывание промпта с извлечением: запрос новичка превращается в экспертное описание — по CLAP-эмбеддингу находятся похожие примеры, LLM переписывает. Однократно, не итеративно. — [OpenReview: Retrieval-Augmented Prompt Rewrite, NeurIPS 2025](https://openreview.net/pdf?id=YHTvQs2WAE)
- [статья] MR-FlowDPO: текстовая награда — косинус между аудио- и текстовым эмбеддингом музыкального чекпойнта CLAP, в сочетании с эстетическим предиктором качества продакшна. — [arXiv 2512.10264](https://arxiv.org/pdf/2512.10264)
- [статья] При оптимизации под награду человеческих предпочтений генератор начинает вставлять вокалоподобные артефакты, чтобы поднять награду, ухудшая FAD-CLAP относительно инструментального референса. — [arXiv 2606.21670](https://arxiv.org/html/2606.21670v1)
- [статья, 2024, возможно устарело] Соответствие аудио-промпту предлагается мерить расстояниями между распределениями эмбеддингов, а не попарным сходством. — [arXiv 2404.00775](https://arxiv.org/html/2404.00775v2)
- [блог компании, по сниппету] CLAP-сходство — стандартная мера соответствия промпту; выше 0,4 — хорошее соответствие, ниже 0,1 — почти никакого. — [Epidemic Sound](https://www.epidemicsound.com/blog/conditioning-conflicts-in-adapt/)
- [статья, по сниппету] Март 2026: исследование хрупкости генераторов аудио к эквивалентным перефразировкам промпта. — [arXiv 2603.13824](https://arxiv.org/abs/2603.13824)
- [статья] В YuE2 описан агентный сценарий: внешняя языковая модель переводит отзывы пользователя в правки партитуры. — [arXiv 2609.33757](https://arxiv.org/html/2609.33757v1)
- [офиц.] Готовые звенья конвейера в ACE-Step 1.5: audio-to-caption, автоподписи при подготовке датасета, автооценка с DiT Lyrics Alignment Score. — [ACE-Step Tutorial](https://github.com/ACE-Step/ACE-Step-1.5/blob/main/docs/en/Tutorial.md)
- [офиц.] Измерения описания, на которые модель обучена реагировать (ACE-Step): тембровая фактура (warm, crisp, airy, punchy), вокал (breathy, falsetto, choir), продакшн, структурные подсказки. — [ACE-Step Tutorial](https://github.com/ACE-Step/ACE-Step-1.5/blob/main/docs/en/Tutorial.md)
- [офиц., 2025, возможно устарело] YuE: опубликованный список 200 самых частых тегов — фактический словарь, на который модель откликается. — [YuE README (копия)](https://huggingface.co/spaces/Nymbo/YuE/blob/main/ORIGINAL_README.md)

### Inferences
- Критик на CLAP/MuQ годится для отсева брака и для ранжирования дублей по близости к референсу, но не для проверки отсутствия нежелательного (фортепиано, клавесин): отрицание он не кодирует. Нежелательный инструмент надо детектировать позитивно — сходством с запросом «harpsichord» или отдельным классификатором.
- Цикл с одним критиком рискует выродиться (аналог вокальных артефактов из arXiv 2606.21670); нужны минимум два независимых критика и ухо как финальный судья — что совпадает с практикой проекта.
- Словарь для промпта надёжнее брать из обучающего распределения модели (top-200 YuE, измерения caption ACE-Step, собственные описания Suno к готовым трекам), чем из музыковедческого анализа: слова, которых модель не видела в подписях, либо игнорируются, либо перехватываются переписывающим слоем.
- Раз v6 возвращает собственное описание готового трека, его можно использовать как дешёвую проверку «что модель услышала в своём же результате» и как источник слов, которые она понимает.

### Gaps
- Не найдено опубликованных абляций «какое прилагательное для тембра, пространства и продакшна реально меняет звук» ни для Suno, ни для открытых моделей.
- Не найдено готовых проектов «song-to-prompt» с замкнутой петлёй и измеренным приростом близости к референсу.
- Пороговые значения CLAP взяты из блога компании, первичный источник не проверен.

---

## 5. Как закодировать вкусовой профиль: один мастер-промпт или семейство; длина; разнообразие и арка

### Takeaway
Прямых исследований «один промпт против семейства» нет, но все найденные данные указывают в одну сторону: короткое описание (4–7 дескрипторов) на один связный стиль плюс движение, заданное как последовательность во времени. Официальный способ ACE-Step разрешать конфликт стилей — «conflict to evolution» — это и есть рецепт арки вместо «медианного» описания.

### Cited Findings
- [тест автора, без цифр] 4–7 дескрипторов оптимальны; больше семи — конкуренция и «мутный» результат; меньше четырёх — усреднённые дефолты. — [Blake Crosley, 04.08.2026](https://blakecrosley.com/blog/suno-style-field-style-influence)
- [офиц.] «Models are not good at resolving conflicts»; конфликтующие стили описывать как последовательность во времени; структурные подсказки в caption (building intro, fade-out ending); секционные энергетические теги `[low energy]`, `[building energy]`, `[Build]`, `[Breakdown]`. — [ACE-Step Tutorial](https://github.com/ACE-Step/ACE-Step-1.5/blob/main/docs/en/Tutorial.md)
- [офиц.] «Чем больше опущено, тем больше модель импровизирует»: длина описания — регулятор свободы. — [ACE-Step Tutorial](https://github.com/ACE-Step/ACE-Step-1.5/blob/main/docs/en/Tutorial.md)
- [офиц., по сниппету] Lyria: временные подсказки прямо в промпте (событие на 12-й секунде, вход припева на 22-й). — [Gemini API: Lyria prompt guide](https://ai.google.dev/gemini-api/docs/lyria-prompt-guide)
- [офиц.] Персонализация на стороне сервиса: Suno Custom Models (от 6 треков), My Taste, v6-wild для разнообразия; у ACE-Step и YuE2 — LoRA. — [Introducing v5.5](https://suno.com/release-notes/introducing-v5-5-voices-custom-models-and-my-taste), [Introducing v6](https://suno.com/release-notes/introducing-v6)
- [тест автора] Variety переписывает стиль по-разному на каждом дубле — встроенный источник разнообразия, но неконтролируемый. — [HookGenius v6 guide](https://hookgenius.app/learn/suno-v6-guide/)
- [карточка модели] Узкий датасет LoRA даёт дрейф в «обобщённый» жанр и копирует продакшн обучающих записей. — [HF: monsterovich/yue2-keygen-music-lora](https://huggingface.co/monsterovich/yue2-keygen-music-lora)

### Inferences
- Весь вкус в одном мастер-промпте — это больше семи конкурирующих дескрипторов, то есть именно тот режим, где результат «мутнеет» и скучнеет; наблюдение проекта «медиана — не рецепт» согласуется с этим. Практичнее: общее ядро из 3–4 неизменных дескрипторов (вокальный тип, пространство, темп-ощущение) + сменный островной блок из 2–3 дескрипторов + отдельная строка арки.
- Вкус как целое лучше переносить в веса, а не в текст: Suno Custom Model на треках одного острова или LoRA по острову; текст тогда кодирует только отличие данного трека.
- Арка: в Style — одна фраза-последовательность («starts as …, grows into …, dissolves into …»), в Lyrics — секционные теги с одним дескриптором энергии на секцию. Кульминацию привязывать к конкретной секции, а не описывать прилагательным ко всему треку.
- Разнообразие без потери управления: фиксированный промпт при Variety = Off, а вариативность — отдельным рычагом (v6-wild, Weirdness, seed, смена островного блока), чтобы было понятно, что именно дало удачный результат.

### Gaps
- Нет измерений зависимости «длина промпта / число дескрипторов → соблюдение» для v6; цифра 4–7 — мнение одного автора без показанных данных.
- Нет данных, как Custom Models в Suno ведут себя на разножанровой коллекции и что именно они выучивают (тембр, гармония, форма).
- Не найдено источников о размещении кульминации и её проверяемом соблюдении ни в одном генераторе.

---

## 6. Как обойти известные проблемы проекта

### Takeaway
Для четырёх из шести проблем есть источники, согласующиеся с опытом проекта (негативы, пропевание скобок, скучная медиана, дрейф текста при точной копии референса); для притяжения фортепиано/клавесина и для речи вместо пения у YuE прямых источников нет — только выводы по аналогии.

### Cited Findings
- **Негативы-аттракторы.** Отрицание почти не меняет текстовый эмбеддинг CLAP-подобных моделей — названное слово остаётся в запросе как присутствующее. — [arXiv 2607.12290](https://arxiv.org/abs/2607.12290). В v6 негатив в поле Style читается как указание включить; исключения — только в Exclude. — [HookGenius v6 guide](https://hookgenius.app/learn/suno-v6-guide/). Exclude вероятностен; 1–3 термина; называть замену. — [Jack Righteous](https://jackrighteous.com/en-us/blogs/guides-using-suno-ai-music-creation/negative-prompting-suno-v5-guide) [фольклор]. У ACE-Step негатив работает только при CFG > 1 и жанр им не убирается надёжно. — [Z.Tools](https://z.tools/blog/ace-step-negative-prompt) [фольклор]. У Lyria есть отдельный `negative_prompt`. — [Google Cloud: Lyria prompt guide](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/music/music-gen-prompt-guide)
- **Скобки пропеваются.** Официально у ACE-Step: модель может пропеть текст тега; не более 1–2 дескрипторов в теге, сложные описания — в caption. — [ACE-Step Tutorial](https://github.com/ACE-Step/ACE-Step-1.5/blob/main/docs/en/Tutorial.md). Для Suno (фольклор, v5.5): короткие стандартные теги на отдельной строке; жанровые слова и выдуманные фразы в скобках озвучиваются. — [HookGenius: lyrics formatting](https://hookgenius.app/learn/suno-lyrics-formatting/)
- **Скучная медиана.** Малое число дескрипторов → усреднённые дефолты; большое → конкуренция. — [Blake Crosley](https://blakecrosley.com/blog/suno-style-field-style-influence). Конфликт превращать в эволюцию во времени. — [ACE-Step Tutorial](https://github.com/ACE-Step/ACE-Step-1.5/blob/main/docs/en/Tutorial.md). Weirdness поднимать, когда результат усреднённый; v6-wild — менее предсказуемая модель. — [Blake Crosley](https://blakecrosley.com/blog/suno-style-field-style-influence), [Introducing v6](https://suno.com/release-notes/introducing-v6)
- **Референс копируется, текст дрейфует.** В ACE-Step это разведено явно: `reference_audio` — тембр и атмосфера без мелодии, `src_audio` — мелодия и структура, `audio_cover_strength` регулирует близость. — [ACE-Step Tutorial](https://github.com/ACE-Step/ACE-Step-1.5/blob/main/docs/en/Tutorial.md). В YuE2 кавер идёт через извлечённую партитуру, рендеримую под новым стилем. — [arXiv 2609.33757](https://arxiv.org/html/2609.33757v1). В Suno — слайдер Audio Influence при загрузке аудио, без документированного механизма. — [Suno Help: Creative Sliders](https://help.suno.com/en/articles/6141377). Дополнительный источник дрейфа текста — переписывание стиля слайдером Variety. — [HookGenius v6 guide](https://hookgenius.app/learn/suno-v6-guide/)
- **Фортепиано/клавесин.** Прямых данных нет. Косвенно: Exclude вероятностен и требует «замены роли»; позитивный промпт может сам подразумевать исключаемое. — [Jack Righteous](https://jackrighteous.com/en-us/blogs/guides-using-suno-ai-music-creation/negative-prompting-suno-v5-guide) [фольклор]. В Suno есть Advanced Split почти на 100 инструментов и Remove FX в Studio. — [Suno release notes](https://suno.com/release-notes)
- **Речь/шёпот вместо пения у YuE.** Прямых данных нет. Косвенно: LoRA на инструментальном датасете вокал не формирует; при заглушённом голосе снижают `nar_scale`. — [HF: monsterovich/yue2-keygen-music-lora](https://huggingface.co/monsterovich/yue2-keygen-music-lora). У ACE-Step `[spoken word]` и `[whispered]` — рабочие теги, то есть их присутствие в тексте вызывает именно такой вокал. — [ACE-Step Tutorial](https://github.com/ACE-Step/ACE-Step-1.5/blob/main/docs/en/Tutorial.md)

### Inferences
- Негативы: не называть нежелательное нигде, кроме выделенного поля исключений; в позитивном промпте занять «роль» нежелательного инструмента желаемым (вместо фортепиано — конкретный носитель гармонии: sustained strings, organ pad, harp); проверить, не тянут ли фортепиано сами слова позитивного промпта («ballad», «classical», «baroque», «neoclassical», «sacred» — гипотеза, требует собственной абляции).
- Если фортепиано всё же появилось, дешевле убрать его стем-разделением, чем перегенерировать: в Suno есть Advanced Split, в ACE-Step — track separation.
- Скобки: в Lyrics — только короткие стандартные секционные теги; исполнительские указания длиннее двух слов переносить в Style/caption. Бессловесный вокал задавать слогами в самом тексте (гласные и не-лексические слоги), а не тегом-описанием, который может быть пропет.
- Речь вместо пения: гипотезы для проверки — строки пригодной для пения длины, отсутствие слов whisper/spoken/narration в стиле и тегах, вокальный референс с явным пением в аудио-промпте, NAR-LoRA на вокальном материале острова. Ни одна не подтверждена источником.
- Дрейф: для точного воссоздания использовать аудио- или партитурный канал для мелодии и формы, а текстом описывать только тембр, пространство и отличие; сравнения вести при Variety = Off.

### Gaps
- Нет источников о причинах и лечении притяжения к фортепиано/клавесину в каком-либо генераторе.
- Нет источников о речи вместо пения в моделях семейства YuE.
- Нет проверки, поёт ли v6 скобочные теги реже, чем v5.5.
- Утверждения о поведении Exclude в Suno не подтверждены ни официальной документацией, ни опубликованными тестами с числами.
