# Промпты генерации и вердикты уха Laimis: что зашло, что нет и почему (состояние на 12.11.2026)

Обозначения источников: «журнал» = `favorites_master.jsonl` (в скобках id записи и номер строки файла). Все пути — полные пути WSL. Промпты цитируются дословно на языке оригинала. Число знаков у файлов — по `wc -m` (включает завершающий перевод строки, поэтому на 1 больше заявленного в проекте).

Важная оговорка ко всему документу: выборка мала (31 запись `ear_verdict`, около 20 партий). Всё, что ниже названо «связано с зашло», — наблюдение по состоявшимся вердиктам, а не прогноз (закон №1 проекта: судья только ухо).

---

## 1. Для каждого вердикта уха: какой был промпт и что сказал Laimis?

### Takeaway
В журнале 31 запись `ear_verdict` + 1 `verdict` (август). Безоговорочные «зашло» без привязки к оригиналу — три трека Treblo без референса из экспериментов «трек под вкус» (v1 «Sacred Echoes of the North», v2 «Paim Palman'», v3 «Ave Maria — In Paradisum») и два дубля Suno на Largo; провалы — ранние промпты «с нуля из DSP» (дрон на тонике, рояль, клубная идиома, спетые теги) и caption из медианы вкуса («скучно»).

### Cited Findings

Сводная таблица партий (хронологически). «Промпт» — путь к точному тексту; сами тексты лучших промптов — в разделе 5.

| # | дата | трек / партия | сервис, модель, настройки | промпт (файл) | вердикт Laimis (дословно) | что отличало зашедшее |
|---|---|---|---|---|---|---|
| 1 | 10–11.08 | «enaira_kelurima» (ядро Enaíra) | Suno Mode A без референса; Weirdness 13, Style Influence 44, Female; Style 859, Exclude 744 | текст в рабочих файлах не найден (журнал, строка 3078) | оценка «так себе», снят с плейлиста | провал: «Музыка буквально стоит на месте: аккорд ни разу не сменился за 214 с. Причина в моём промпте: 'дрон на тонике'»; дрон был прописан дважды — в Style и в метатегах Lyrics (finding F001) |
| 2 | 12.08 | Libera «Orinoco Flow», Treblo батч-1 (r001_t1…t6) | Treblo v3, Simple | текст не найден в рабочих файлах | «Если бы не пение тегов может быть что-то можно было бы принять за референс… почти голоса Libera ангельские но на тегах… все треки не совсем похожи на исходный трек. И в голосах часто появляется мужской голос которого нет в исходном» | плюс: мальчишечьи голоса «как у либеры», хоровое исполнение; минус: Treblo спел содержимое квадратных скобок («quiet, voices layered, the second half turning darker»), мужской голос, артефакт трубы |
| 3 | 12.08 | тот же трек, батч-2 (8 дублей) | Treblo v3, промпт 1788 знаков, «с нуля из DSP» | текст не найден; разбор — журнал `CORR_vybrosil_validirovannoe_yadro` (3160) | по дублям: d1 «мелодия кажется живой то есть имеющей какую-то логику», d2 «менее интересной», d5 «ничем особенно непримечательная», d6 «вокал кажется красивым и хоровое исполнение тоже», d8 «красиво звучит живое такое хоровое исполнение» (цитаты в `POCHEMU_emu_zashli_te_treki`, 3162) | рояль вылез вперёд в d1, d3, d7 — подложка была описана как «a warm dark low-centred instrumental bed» без названных инструментов → сервис поставил умолчание (рояль). POL007: «не люблю фортопиано на передних планах» |
| 4 | 13.08 | round-trip R2 «Libera style» (8 дублей) | Treblo v3; Style 15 строк: 9 от Flamingo, 4 измерения, 2 от уха; лирика — слоги на открытых гласных | текст не найден; журнал `ROUND_TRIP_R2` (3171), `UHO_R2` (3173) | r2_d3: «самым интересным для референса. интересный вокал исполнение песни. он явно выделяется из всех этим»; r2_d5: «более похож на симфонию что-то более академическое. интересная перекличка голосов»; общий вывод: «идеальных дублей так чтобы были похожи на исходник не достичь через промптинг. но находить интересные мелодии и темы для референса таким образом можно» | передний план занят позитивно (виолончель, струнные, орган, арфа), слово piano запрещено → рояль 0 из 8; теги не поются |
| 5 | 14.08 → вердикт 09.09 | ERA «Enae Volare Mezzo», era4 (8 дублей) | Treblo, Style 991 знак (ERA_v4_STYLE), мужской хор | текст не найден; журнал `ERA_v4_paket` (3182), `era4_ushi` (3198) | «БРАКУЕМ. уже не транс, но такой современный клубнячок. но это точно не era. хотя может если я хотел бы почилить где-то на дискотечке может и зашло бы» | провал по задаче: в Style было заказано `driving electronic dance production` и `bright` без замера по стемам → tech house/trance в тегах сервиса |
| 6 | 07–09.09 | ERA «Divano», Treblo (6 дублей) | Treblo v3-preview, Simple, PROMPT+LYRICS, без EXCLUDE | `TREBLO_PROMPT.txt` | «№5. Aveluma» (причин не назвал) | в рояле d5 нет (ухо и стем); d5 ушёл в 122 BPM и D дорийский вместо заказанных 103 и C minor — ухо не смутило |
| 7 | 09–15.09 | Divano, Suno, 4 плейлиста, 73 WAV | Cover с референсом divano_d5; слайдеры 15/45/65; зашедший #5 — «master v5», Max Mode OFF, без Voices, Exclude 209; зашедший #18 — кастомная модель «Aveluma Serani 6», Max Mode ON, без Voices, Exclude | Style 867 зн. = Treblo-промпт байт-в-байт: `SUNO_STYLE.txt`, `SUNO_EXCLUDE.txt`, `SUNO_LYRICS.txt` | «мне зашли эти два трека» (Aveluma Serani #5 и #18) | общее у обоих: без Voices, Exclude включён, референс d5, 15/45/65; 44 трека с Voices/personas дали устойчивый верхний шум; из 73 «чистых» 15 |
| 8 | 16.09 | Divano, Suno v2 (4 клипа) | v6 Pro, Max Mode On, Female, Personalize Off, 15/45/65, Exclude; Cover d5; промпт написан под измеренный d5 | `SUNO_STYLE_v2.txt`, `SUNO_EXCLUDE_v2.txt` | «мне сложно выбрать из получившися треков лучший потому я оставлю все 4 и не удаляем ничего» | качественного скачка от промпта «под измеренный дубль» ухо не услышало, ухудшения тоже |
| 9 | 16.09 | Jane Weaver «I Need a Connection», Treblo (6 дублей) | v3-preview, Simple, 3×Generate | `TREBLO_PROMPT.txt` (моторик-синт-поп, 130 BPM, A) | «Мне зашел трек №1. Silver Numbers» | d1 вышел 150 BPM и E minor при заказанных 130 и A — ухо не смутило |
| 10 | 16.09 | Jane Weaver, Suno (8 клипов) | v6 Pro, Max Mode On, Female, Personalize Off, 15/45/65, Exclude 366; Cover jw_d1 | `…/prompt/SUNO_STYLE.txt`, `SUNO_EXCLUDE.txt` (под измеренный d1) | выбран «Silver Numbers #1»; «они на слух все почти качественные» | выбор совпал с первым местом приборов чистоты |
| 11 | 16.09 | ERA «Don't Go Away», Treblo (6 дублей) | v3-preview, Simple | `TREBLO_PROMPT.txt` | «Мне зашли `Silver on the Water 5` и `Silver on the Water 6`» | обе половины одной генерации; промпт писался «по числам, а не по ярлыку кластера»: слова gregorian/choral/piano не вошли, так как у них не было носителя в измерениях |
| 12 | 16.09 | Don't Go Away, Suno партия 1 (реф. d5) и 2 (реф. d6) | v6 Pro, Cover, 4+4 клипа | `…/prompt/SUNO_STYLE_d5.txt`, `SUNO_STYLE_d6.txt`, `SUNO_EXCLUDE_d5.txt`, `SUNO_EXCLUDE_d6.txt` | партия 1: «разницы между ними почти нет… оставь чистые 1 и 4»; партия 2: «Оставь самое чистое. `Go Brother 4`» | выбор по чистоте, не по музыке; лучшего в партии 1 нет |
| 13 | 17.09 | Emilíana Torrini «Unemployed in Summertime», Treblo Simple (6) и Advanced (6) | v3, Simple (проза в одно поле) против Advanced (13 тегов Styles, 4 тега Avoid, Lyrics=Custom) | `TREBLO_PROMPT.txt`; Advanced — папка `…/treblo_adv/` | Simple: «мне зашли треки: Melting Into Afternoon 5, 6, 1, 2»; Advanced: «мне зашли: 8, 7, 9, 12, 11»; позже «5ый трек мне действительно кажется лучшим» | зашло 9 из 12 (Simple 4/6, Advanced 5/6); промпт строился по измеренному балансу: «бас ведёт, голос слой внутри грува» |
| 14 | 17.09 | Torrini, Suno (4 клипа, реф. d5) | v6 Pro, Cover | `…/prompt/SUNO_STYLE_d5.txt`, `SUNO_EXCLUDE_d5.txt` | «я оставил в плейлисте … только Melting `Into Afternoon #6`» | #6 первый у всех трёх приборов; но все клипы Suno дальше от оригинала, чем любой дубль Treblo |
| 15 | 01.11 | Swingle Singers «Largo BWV 1056», YuE2 pesnya7 / pesnya8 | yue2.cpp, cfg 1.2 | задания `7_kaver_skat.json`, `8_kaver_slogi_originala.json` | «7ой уже лучше больше похож»; про 8-й: «Помимо женского в главное ведущей мелодии появился мужской вокал. Убери мужской вокал от туда» | замена псевдослов на скэт-слоги дала прирост сходства; формулировка «eight voices, two to a part» прочитана как смешанный состав |
| 16 | 02.11 | Largo, YuE2 pesnya17–21 | yue2.cpp, `cot: melody`, `cfg_scale 1.0`, `seed 1`, `--steps 32` | `18_solo.json` (зашёл), `20_novyy_stil.json` (отвергнут) | «итак 18ый лучше. 20ый стал шумным и потерял почти мелодию»; про 18-й: «мужской вокал иногда начинает петь соло» | перечислительный стиль через «;» победил связную прозу Laimis (Qmax 0.0427 против 0.0643); пустая `V: Ins` |
| 17 | 02–03.11 | Largo, Suno (2 зашедших клипа) | **V6-MINI, бесплатная подписка**; Cover с референсом Treblo (Treblo-Cover на pesnya18); Vocal Gender Female; Max Mode Off; Weirdness залип на 50; Style/Audio Influence заблокированы; Exclude не вносился | `prompt_d1_ref3.txt` и `prompt_d2_ref4.txt` | «короче зашли мне только первые два вартанта»; «они по мелодии не похожи на оригинал но они мне понравились» | версии 3 и 4 стиля; убрана фраза `like a plucked double bass` (в версии 2 она дала оркестровые струнные); Female вырезал мужской вокал |
| 18 | 05.11 | Divano, YuE2 v8 (8 сидов) | Kaggle 2×T4, `cot: full`, cfg 1.0, seed 1–8 | `v8_s1.json` | итог: «divano_v8_s8.flac 4, divano_v8_s2.flac 3-4. Если бы в divano_v8_s8.flac не было голоса который в самом начале проговаривает он вышел бы в 5рочку» | полный разбор — `PRIMER_RAZBORA_LAIMIS_divano_v8.md` |
| 19 | 05.11 | Don't Go Away, YuE2 v1 | Kaggle, `cot: full`, cfg 1.0 | `dga_v1_s1.json` | s6 — 4: «Тут она тоже время от времени разговариват а не поет. Знаешь как секс по телефону… в этом оригинале этого не было»; s1: «твердая 4 была бы если бы не шепот» | проговор/шёпот снимает балл |
| 20 | 05.11 | Torrini, YuE2 v1 | то же | `baza*torrini*/yue2/req/` | s2 — 3: «Звучит как хорошенькая импровизация на тему. В целом стиль уловлен. Иногда тоже проговаривает слова… Если бы не баги то была бы твердая 4»; «боле того это косяк во всех треках с проговариванием» | нет нот → неузнаваемое вступление |
| 21 | 05.11 | Jane Weaver, YuE2 v1 | то же | `jw_v1_s1.json` | s4 — «на тройку c плюсом»; «рассинхроны возникают из за того что нет точных нот и возможно из за квантизации не точной» | мелодия сплющена в одну высоту |
| 22 | 07.11 | «трек под вкус» v1, YuE2 v1 (8 дублей) | Kaggle | `style_vkus_v1.txt` | s1 — 4: «Здесь выигрывает первый трек. Глубина виолончели и вместо ударников другая фигня… она придает ощущение полета и голос похоже что чище от песка» | минусы остальных: песок в голосе/хоре, «ударные делают попсовее», мужской «григорианский» хор, народный выкрик |
| 23 | 07.11 | v1, YuE2 v2 (8 дублей) | Kaggle | `…/yue2/style_vkus_v2.txt` (891 зн.) | s1, s2 — 4.5; но «vkus_v1_s1_bez_vykrika_ref320.mp3 лучше поскольку здесь есть ощущение полета и щелчки пальцем и виалончель глубокая вначале… Это вовсе не означает что мне нужно везде теперь вставлять!» | установка «every word is sung legato on pitch, no spoken or whispered words» сняла проговор в 16 из 16; новый минус — металл на «s» |
| 24 | 08.11 | v1, ACE (acemusic) IDEA против CREATE | ACE-Step, без референса | наш caption: `CAPTION.txt` (это уже версия 2; исходный «скучный» caption в рабочих файлах отдельно не найден) | IDEA — «два очень красивых трека»; CREATE — «неплохо, то, что хотели, но после IDEA наша идея кажется скучной» | у IDEA 4.33 атаки/с в фактуре против 3.45; низ 0.23 против 0.33 |
| 25 | 08.11 | v1, Treblo без референса → «Sacred Echoes of the North» | Treblo, без референса; модель не записана | `PROMPT.txt` (+ TAGS.txt, AVOID.txt, LYRICS.txt) | «Вот отличный промпт получился. Я очень доволен. … Это был очень хороший результат работы над 130 треками. И выводы которые ты сделал судя по всему сработали» | 4.27 атаки/с, размах 21.3 дБ, низ 0.05; ушёл в E♭ major вместо D minor — не помешало |
| 26 | 08.11 | v1, Suno с референсом Treblo → «Na ri nu li va» (2 клипа) | Suno Cover; галочка Female **не была** поставлена; Exclude на бесплатной не вносился | `STYLE.txt`, `EXCLUDE.txt`, `NASTROJKI.txt` | «Результат мне нравится»; затем «ой там в обоих мужской вокал оказался так что одинаковы почти для меня» | без Vocal Gender: Female Suno подмешал мужской вокал в хор |
| 27 | 11.11 | v2, Treblo без референса → «Paim Palman'» | Treblo без референса; подано: стиль YuE2 + вся партитура ABC + слова | по журналу: `style_vkus_v2.txt + score_vkus_v2.abc + lyrics_vkus_v2.txt` в `yue2` | «Этот трек мне зашел хоть здесь и мужской вокал» | регистровая арка куплет→припев, мажорный свет припева при минорном куплете, тишина в бридже, размах 14 дБ |
| 28 | 11.11 | v3, Treblo без референса → «Ave Maria — In Paradisum» | Treblo Simple, без референса; модель не записана | `PROMPT.txt` (+ TAGS, AVOID, LYRICS) | «Мне в требло зашла вот эта музыка» | 4.48 атаки/с (максимум всех экспериментов), пик на 91 %, 4 волны; слов нет — женский хор на гласных |

- Источник строк 1–5: журнал, записи `verdict` (3123), `EAR_batch1_r001` (3148), `UHO_R2` (3173), `era4_ushi` (3198), `POL007…` (3159), `CORR_vybrosil_validirovannoe_yadro` (3160) — [журнал](favorites_master.jsonl)
- Источник строк 6–14: журнал `DIVANO_suno_playlists_1-4_20260909` (3201), `DIVANO_suno_ear_verdict_20260915` (3202), `JANEWEAVER_ear_treblo_20260916` (3230), `JANEWEAVER_ear_suno_20260916` (3238), `DIVANO_ear_suno_v2_20260916` (3250), `DONTGOAWAY_treblo_ear_v2_20260916` (3265), `DONTGOAWAY_suno_ear_d5/d6` (3277, 3283), `TORRINI_treblo_ear_batch1/2` (3293, 3297), `TORRINI_suno_ear_d5` (3305) — [журнал](favorites_master.jsonl)
- Источник строк 15–23: журнал `EAR_yue2_pesnya7_skat` (3319), `EAR_yue2_pesnya8_slogi` (3320), `LARGO_ear_yue2_pesnya18_20261102` (3332), `LARGO_suno_20261103_ear` (3338), `LARGO_suno_20261103_batch1` (3337), `DIVANO_yue2_v8_ear_detailed_20261105` (3341), `DGA_yue2_v1_ear` (3342), `TORRINI_yue2_v1_ear` (3343), `JW_yue2_v1_ear` (3344), `VKUS_yue2_v1_ear` (3346), `VKUS_yue2_v2_ear` (3348) — [журнал](favorites_master.jsonl)
- Источник строк 24–28: [SRAVNENIE_IDEA_vs_CREATE.md](SRAVNENIE_IDEA_vs_CREATE.md); [ITOGI_EKSPERIMENTA.md](ITOGI_EKSPERIMENTA.md); журнал `VKUS_treblo_bezref_01_ear_20261108` (3350), `VKUS_suno_ref_treblo_*` (3351–3353), `vkus_v2_treblo_paim_palman_20261111` (3354), `vkus_v3_treblo_in_paradisum_20261111` (3355)
- Развёрнутые слова Laimis о том, что он слушает (Divano v8): плюсы «Мелодия прослеживается. То есть это Divano сразу узнаваемо», «вокал был такой словно в большом храме», «мне зашли переклички с хором», «первый звук был прямо как из Divano 1:1, эмбиентный такой»; минусы «она просто проговаривает слова, а не поет их», «колотушки. Знаете как будто лошади едут по мостовой», «приглушенная как на дешевом синтезаторе из 80-х», «Голос солистки словно диско из итальяно 80-х», «в попсу тынц-тынц какую-то укатилось», «ведущую роль взяла на себя не вокалистка а подпевка», шёпот «силя-силя… словно нашептывают магические заклинания... но это не в кассу» — [PRIMER_RAZBORA_LAIMIS_divano_v8.md](PRIMER_RAZBORA_LAIMIS_divano_v8.md)
- Laimis о длине трека (август): «мне посрать на длину трека. если он скучный и долгий то 4 минуты я его слушать не буду» — журнал `C002_dlina_ne_kriteriy` (3127)
- Laimis о языке промпта (08.11): «он наконец понял, что музыку можно описывать абстракциями, не только цифрами» — [mediana-ne-recept.md](mediana-ne-recept.md)

### Inferences
- Вердикты делятся на два разных вида задач, и их нельзя мешать. (а) Каверы (строки 6–21): мерка — узнаваемость мелодии и отсутствие «чего не было в оригинале». (б) «Трек под вкус» и Suno на Largo (17, 24–28): мерка — нравится ли как музыка; близость к оригиналу либо не нужна, либо противоречит вкусу.
- На этапе Suno по референсу (строки 8, 10, 12, 14) ухо почти не различает клипы партии («разницы почти нет», «все почти качественные») и выбирает по чистоте. Значит, музыкальное решение принимается раньше — на этапе Treblo; текст Suno Style в режиме Cover слабо влияет на «зашло».
- Все три безоговорочных «зашло» последних дней получены одинаково: Treblo, **без референса**, прозаический промпт с движением фактуры и аркой событий.

### Gaps
- Точные тексты промптов партий 1–5 (август: enaira_kelurima, батч-1, батч-2, R2, era4) в рабочих папках `per_track` и `prompts` не лежат; в журнале есть только описания. Вероятно, тексты в старом проекте `clap` или в архивах `chats/`/`docs/history/` (архивы по условию задания не читались).
- Для «Paim Palman'» не записано, вводились ли теги и Avoid, какая модель Treblo и какая форма; известно только «стиль YuE2 + ABC + слова».
- Для «In Paradisum» модель Treblo не записана («выбрать и записать»), и неизвестно, было ли заполнено поле Custom Lyrics (трек вышел без слов).
- Шесть дублей Treblo «Lehime 1…6» (Largo, 22.09) и два дубля «Largo bez ref» (02.11) вердикта уха в журнале не получили («ухо Laimis не высказывалось»).
- Вердикты ACE (IDEA/CREATE) записаны в памяти и в файле сравнения, отдельной записи `ear_verdict` в журнале нет.

---

## 2. Какими словами зашедшие промпты описывали голос, мелодию, ритм, инструменты, пространство, арку?

### Takeaway
Зашедшие промпты — связная английская проза из событий во времени: один названный голос + отвечающий хор, названные ведущие инструменты с глаголом непрерывного движения, пространство одним-двумя словами и арка как последовательность событий («begins almost in silence… takes half a minute to bloom… bridge falls to a hush… last refrain is the grandest»), с обязательной концовкой «clear final chord, clean stop».

### Cited Findings
Формулировки по осям (дословно из зашедших промптов; полные тексты — раздел 5):

- **Голос (соло).** v1 Treblo: «One warm, close mezzo-soprano with a pure, silky, crystal-clear tone sings every syllable legato on pitch, delicate vibrato on long notes». v2 (стиль YuE2): «One warm, close mezzo-soprano with a pure, smooth tone; every word is sung legato on pitch, no spoken or whispered words, no shouts». v3: «One warm, clear mezzo-soprano sings Latin like a chant». Largo Suno: «One female soprano carries the whole melody alone on scat syllables ba-da-wa-da, long legato phrases, slow gentle vibrato, small embellishments; no other voice ever takes the lead» — файлы [v1](PROMPT.txt), [v2](style_vkus_v2.txt), [v3](PROMPT.txt), [Largo ref3](prompt_d1_ref3.txt)
- **Хор / перекличка.** v1: «In each refrain her voice blooms into rich stacked harmonies with a choir of women and children, high and silvery, answering her lines». v2: «A choir of women and children, high and silvery, answers each refrain line». v3: «a choir of women and children answers her like stained-glass light». Divano: «warm lower male voices answer a clear floating upper female line» — те же файлы и [Divano](SUNO_STYLE.txt)
- **Мелодия.** v3: «many syllables on one note, then a gentle step down; each phrase leaps up a fourth and walks back down». Divano: «Build an original, memorable 3-5 note chant refrain, returning with small variations… Let the vocal refrain carry the motion». В v1/v2 мелодия словами не описана (в v2 её несла партитура ABC, которую Treblo как мелодию не взял) — [v3](PROMPT.txt); [ANALIZ_Paim_Palman.md](ANALIZ_Paim_Palman.md)
- **Ритм / пульс.** v1: «D minor, 100 BPM in a swaying, lilting long-short groove». v2: «D minor, 103 BPM, gently lilting half-time groove». v3: «slow and swaying, about 60 BPM, beatless». Largo: «Very slow and spacious: long unhurried notes, a steady metronomic pulse that never drifts, no rubato, no accelerating». Divano: «steady 4/4 with a restrained half-time ceremonial pulse. Low frame drum and soft toms support the voices on beats 1 and 3» — те же файлы
- **Инструменты и движение ткани.** v1: «A deep bowed cello opens alone, then arpeggiated harp and kokle start rippling under the voice and keep moving throughout, with light pizzicato upright bass, a soft frame drum and fingertip taps on wood». v2: «harp and kokle arpeggios begin rippling and keep flowing all song long; a warm viola joins in the second verse». v3: «a low string drone and soft harpsichord ripples… Strings and harpsichord keep moving all the way» — те же файлы
- **Пространство и тембр.** v1: «Shimmering pads, cathedral reverb, bright airy top end, clean mix». v2: «Cathedral reverb, clean mix». v3: «like a breath drawn in a dark cathedral». Largo: «intimate studio, dark warm top end, restrained sorrow». Divano: «Cathedral depth with human vocal detail, warm mids, rounded attacks» — те же файлы
- **Арка.** v1: «The song grows step by step from an intimate acoustic opening into a majestic, polyphonic climax two thirds in, then falls back to her voice alone over fading harp harmonics». v2: «grows in waves from an intimate opening, thins to a hush in the bridge, then blooms into a majestic polyphonic climax about two thirds in, stays alive to the last refrain, then falls back to her lone voice over harp harmonics». v3: «It begins almost in silence… takes half a minute to bloom… The song breathes in waves, swelling and settling… The bridge falls to a hush, almost still, then the last refrain is the grandest, the climax three quarters in» — те же файлы
- **Свет / ладовый контраст.** v3: «In every refrain the light changes: the harmony opens to C and D major, her voice rises higher». Пакет v2 Treblo (не тот, что запускался): «one bright major chord opens like dawn light» — [v3](PROMPT.txt), [v2 PROMPT](PROMPT.txt)
- **Концовка.** Во всех зашедших Treblo-промптах: «then a clear final chord, clean stop» (правило ANTI-HUM: не писать `long reverb tail` / `sustained drone`) — [docs/TASTE.md](TASTE.md) §2; [agents/prompt_writer.md](prompt_writer.md)
- Что было исполнено из этих слов. «In Paradisum»: тихий вход (старт на 4.5 дБ тише середины), движение (4.5 атаки/с), волны (4), поздняя кульминация (91 %) — исполнено; ми минор, латынь и меццо, «свет C и D мажор в припевах», 4:00 — не исполнено (ля минор, слов нет, припевов нет, 2:48). «Paim Palman'»: тональность, форма, длина, тишина в бридже, кульминация — исполнено; мелодия, женский голос, рамочный барабан — нет — [ANALIZ_In_Paradisum.md](ANALIZ_In_Paradisum.md); [ANALIZ_Paim_Palman.md](ANALIZ_Paim_Palman.md)

### Inferences
- Сервис надёжнее исполняет **динамическую драматургию** (тихий вход, волны, затишье, поздний пик, непрерывное движение ткани), чем **точные параметры** (тональность, BPM, пол голоса, слова, длительность). Оба последних «зашло» не выполнили заказ по ладу/голосу/словам — и зашли. Значит, в промпте работают слова про движение и арку, а точные числа лада и темпа — фон.
- Образные сравнения («like letting a white bird fly from an open palm», «like stained-glass light», «like a breath drawn in a dark cathedral») присутствуют во всех трёх последних зашедших промптах; Laimis отдельно одобрил образный язык. Отделить вклад образов от вклада слов про движение по трём трекам нельзя.

### Gaps
- Нет A/B на одном промпте с образами и без них; нет A/B «числа лада/темпа указаны / не указаны».
- Ни в одном зашедшем промпте нет слов про вибрато/регистр хора, про плотность гармонии в числах, про панораму — неизвестно, повлияли бы они.

---

## 3. Какие сервис, модель и настройки связаны с зашедшим?

### Takeaway
Самые сильные вердикты («очень доволен», «зашло») — Treblo **без референса**, форма с прозаическим промптом, теги + Avoid; на Suno зашедшее всегда шло через **Cover с референсом Treblo**, без Voices, с **Vocal Gender: Female**; при этом лучшие Suno-дубли Largo сделаны на бесплатной V6-MINI без Exclude и с заблокированными слайдерами.

### Cited Findings
- **Treblo.** Модель во всех записанных партиях — v3 (в API `v3-preview`); Simple: одно нажатие Generate = пара треков; 3 нажатия = 6 дублей — [SERVICES_TREBLO.md](SERVICES_TREBLO.md) §1
- Simple против Advanced на одном тексте (Torrini, 12 дублей): Simple 4 из 6 зашло, Advanced 5 из 6; «n=1 трек… НАБЛЮДЕНИЕ, не вывод о превосходстве формы». В Advanced сервис не переписывает лирику (6 из 6 побайтово), но возвращает в тегах эхо ввода — журнал `TORRINI_treblo_ear_batch2_20260917` (3297), `TORRINI_finding_advanced_form_20260917` (3296)
- Форма Treblo по умолчанию — Simple; Advanced «только по прямой просьбе Laimis» — [PIPELINE.md](PIPELINE.md) §4.0-бис
- В Treblo **Create** поле `Custom Style` — не текст, а только теги справочника; «Связную прозу стиля в Create вставить НЕКУДА» (проверено 02.11) — [SERVICES_TREBLO.md](SERVICES_TREBLO.md) §1
- Treblo с референсом на дубль YuE2 копирует акустику YuE2 («зажатый верх, механический пульс»); решение 02.11: Treblo — без референса — [payplayn-yue2-pered-treblo.md](payplayn-yue2-pered-treblo.md)
- Настройки зашедших Treblo «под вкус»: без Upload audio; Duration 3:30 (v2) / 4:00 (v3); «Vocal gender: Female, если поле есть»; модель «выбрать и записать (по умолчанию v3-preview)» — [v2 NASTROJKI.txt](NASTROJKI.txt), [v3 NASTROJKI.txt](NASTROJKI.txt)
- **Suno, Divano (зашли #5 и #18):** Cover divano_d5, слайдеры Weirdness 15 / Style Influence 45 / Audio Influence 65, без Voices, Exclude включён; #5 — «master v5», Max Mode OFF; #18 — кастомная «Aveluma Serani 6» (обучена на 6 чистых треках), Max Mode ON — журнал `DIVANO_suno_ear_verdict_20260915` (3202)
- Voices/personas поверх Cover: «серия „voice …“ первого плейлиста дала устойчивый верхний шум почти без исключений» — [SERVICES_SUNO.md](SERVICES_SUNO.md) §1
- Стандарт сентября: v6 Pro, Max Mode On, Duration Auto, Female, Personalize My Taste Off, 15/45/65, Exclude; 2×Create = 4 клипа — журнал `JANEWEAVER_suno_20260916_batch1` (3236), `DIVANO_suno_20260916_batch2` (3251)
- **Suno, Largo (зашли оба):** «V6-MINI (бесплатная подписка; v6 Pro недоступна)», Max Mode Off, Vocal Gender Female, Weirdness «50 % — ползунок заблокирован подпиской», Exclude «НЕТ — поле негативных стилей недоступно на бесплатной подписке» — журнал `LARGO_suno_20261103_batch1` (3337)
- «Переключатель `Vocal Gender: Female` вырезает мужской вокал жёстче любого слова в промпте» — [suno-promt-largo-chto-srabotalo.md](suno-promt-largo-chto-srabotalo.md)
- Suno копирует референс: клипы держатся к референсу d5 на CLAP 0.817, к оригиналу — 0.611; «Чинить надо промпт Treblo, а не SUNO» — [PROJECT_CONTEXT.md](PROJECT_CONTEXT.md) (запись 17.09)
- Suno после Treblo сжимает динамику (21 → ~8.5 дБ) и возвращает низ (0.05 → 0.30–0.35), сохраняя тональность и движение фактуры — [ANALIZ_Na_ri_nu_li_va.md](ANALIZ_Na_ri_nu_li_va.md)
- **YuE2:** лучший Largo — `cot: melody`, `cfg_scale 1.0`, `seed 1`, `--steps 32`, пустая `V: Ins`; рычаги по силе: «партитура (ноты, РЕГИСТР, Q:, K:, метки) -> структура лирики -> seed -> style -> cfg_scale»; best-of-8 сидов — главный рычаг качества; `negative_style` почти бесполезен без `negative_lyrics` — [largo-swingle-luchshiy-recept.md](largo-swingle-luchshiy-recept.md); журнал `YUE2_rychagi_iz_otcheta_20261101` (3321); [YuE2 промптинг и каверы.md](YuE2%20промптинг%20и%20каверы.md)
- YuE2: пилоты 05.11 шли `cot: full`, cfg 1.0, 8 сидов; победители по уху — разные сиды (Divano s8, DGA s6, Torrini s2, JW s4, vkus v1 s1) — журнал 3341–3346
- Laimis замечал, что дубль №5 Treblo заходит чаще (3 трека из 4); объяснения, кроме качества: первый трек последнего нажатия, порядок прослушивания; не проверено — журнал `OBS_d5_chosen_often_20260917` (3303)

### Inferences
- «Правильные настройки платной подписки» (v6 Pro, Max Mode, Exclude, слайдеры) не являются необходимым условием «зашло»: Largo зашёл на V6-MINI без всего этого. Необходимыми выглядят: референс от Treblo, Female, отсутствие Voices.
- В конвейере «трек под вкус» решающий этап — Treblo без референса. YuE2 в этих экспериментах дал максимум 4–4.5 с системными дефектами; его роль — прибор понимания и источник партитуры-каркаса, но не поставщик звука.

### Gaps
- Нет ни одного вердикта по Suno **без референса** после августа (пакеты есть, не запускались).
- Влияние Max Mode, кастомной модели и версии модели на «зашло» не разделено (n=2 зашедших на Divano при разных настройках).
- Модель Treblo для v1/v2/v3 «под вкус» не записана; Style strength не записан.

---

## 4. Какие ингредиенты промпта связаны с «зашло», а какие с провалом?

### Takeaway
С «зашло» связаны: явное движение ткани (арпеджио, щипковые, «keep moving»), арка событиями с тихим входом и поздней кульминацией, слоёная перекличка солистки с хором, названные ведущие инструменты, ладовый/регистровый контраст. С провалом — статистика вкуса как предписание (монотонность), слова тишины в каждой строке, статика («дрон на тонике»), неназванная подложка (рояль по умолчанию), отрицания в прозе Treblo, заказ чужой идиомы, проговор YuE2.

### Cited Findings

Ингредиенты «зашло»:
- **Движение фактуры.** «~4.3 атаки/с у всех понравившихся против 2.1–3.4 у скучных»; In Paradisum 4.48, v1 Treblo 4.27, Paim Palman' 3.63, ACE IDEA 4.33; скучный ACE CREATE 3.45, YuE2 s1 2.10 — [ITOGI_EKSPERIMENTA.md](ITOGI_EKSPERIMENTA.md); [ANALIZ_In_Paradisum.md](ANALIZ_In_Paradisum.md)
- **Арка и размах.** v1 Treblo размах 21.3 дБ («вдвое больше любого из прошлых»), Paim Palman' 14.0 дБ при 3–6 у YuE2; но In Paradisum зашёл с размахом всего 5.1 дБ при пике на 91 % и 4 волнах — [ANALIZ_treblo_bez_ref_01.md](ANALIZ_treblo_bez_ref_01.md); [ANALIZ_Paim_Palman.md](ANALIZ_Paim_Palman.md)
- **Слоёная перекличка голосов** — «единственный стабильный источник полного зашло» (ядро CORE1_sacred_heart_v3); слова Laimis: «интересная перекличка голосов», «мне зашли переклички с хором» — журнал `CORR_vybrosil_validirovannoe_yadro` (3160), `UHO_R2` (3173); [PRIMER](PRIMER_RAZBORA_LAIMIS_divano_v8.md)
- **Названные ведущие инструменты:** виолончель («Глубина виолончели»), альт, арфа; после позитивного называния переднего плана рояль исчез 8 из 8 — журнал `VKUS_yue2_v1_ear_20261107` (3346), `ROUND_TRIP_R2` (3171)
- **Тихая перкуссия далеко за голосами или её отсутствие:** «вместо ударников другая фигня… придает ощущение полета» (рамочный барабан и щелчки пальцами, верх перкуссии в 2–3 раза тише, чем у отвергнутых); Paim Palman' — ударная доля 0.01; In Paradisum 0.046 — [VERDIKTY.md](VERDIKTY.md); журнал 3354, 3355
- **Ладовый и регистровый контраст:** «регистровая арка куплет→припев, мажорный свет припева при минорном куплете, тишина в бридже» — журнал `vkus_v2_treblo_paim_palman_20261111` (3354)
- **Лёгкий низ:** v1 Treblo 0.05, Paim Palman' 0.041; у скучных 0.33–0.48. Но In Paradisum 0.176 и Suno-клипы 0.30–0.35 тоже понравились — [SRAVNENIE_IDEA_vs_CREATE.md](SRAVNENIE_IDEA_vs_CREATE.md); [ANALIZ_Na_ri_nu_li_va.md](ANALIZ_Na_ri_nu_li_va.md)
- **Suno Largo:** общие слова обоих зашедших — `very slow and spacious`, `steady metronomic pulse that never drifts`, `no rubato, no accelerating`, `long legato phrases`, `slow gentle vibrato`, `dark warm top end`, `Through-composed: each phrase new, nothing looped`; лирика полная (50 строк / 299 слогов, 49 строк различны) — [suno-promt-largo-chto-srabotalo.md](suno-promt-largo-chto-srabotalo.md)
- **YuE2:** скэт-слоги вместо псевдослов для вокализа; перечислительный стиль через «;»; установка «every word is sung legato on pitch, no spoken or whispered words» (сняла проговор в 16 из 16) — журнал 3319, 3332; [yue2-progovor-sistemnyy-minus.md](yue2-progovor-sistemnyy-minus.md)
- **Точность лада/темпа не обязательна:** v1 Treblo ушёл в E♭ major вместо D minor; Jane Weaver d1 — 150 BPM и E minor вместо 130 и A; Divano d5 — 122 BPM, D дорийский вместо 103, C minor; все выбраны ухом — [ITOGI_EKSPERIMENTA.md](ITOGI_EKSPERIMENTA.md); журнал 3230, `DIVANO_d5_source_analysis_partial_20260915` (3219)

Ингредиенты провала:
- **Медиана как рецепт.** «Мы прописали статистику („мелодия маленькими шагами вокруг одной ноты, как молитва“) и много слов тишины (soft, hushed, far, gentle). Модель выполнила это буквально и сделала монотонно»; «У нас „кульминация на двух третях“ — координата, а не событие» — [mediana-ne-recept.md](mediana-ne-recept.md); [SRAVNENIE_IDEA_vs_CREATE.md](SRAVNENIE_IDEA_vs_CREATE.md)
- **Статика:** «дрон на тонике» → harm_rate 0.0, «так себе» — журнал `verdict` (3123)
- **Метрика, превращённая в требование:** voiced 81 % → «singing continuously from first bar to last», хотя у исходника 17 с вступления; «беру число, не проверяю, что оно означает, и превращаю в требование к промпту» — журнал `C005_pridumannoe_trebovanie` (3136)
- **Неназванная подложка → рояль по умолчанию** (батч-2: рояль впереди в 3 из 8) — журнал 3160
- **Неверные инструментальные аттракторы:** `like a plucked double bass` в Suno дал оркестровые струнные; слово `piano` в любом виде на Treblo, включая EXCLUDE, притягивает рояль (батч Naktéa v1.1 с piano-словами в EXCLUDE — все «3»); `baroque` рядом с клавесином — риск (запасной ход «убрать baroque при клавесине») — [suno-promt-largo-chto-srabotalo.md](suno-promt-largo-chto-srabotalo.md); [agents/prompt_writer.md](prompt_writer.md); журнал `DEC_swingle_largo_text_approved_20260922` (3311)
- **Отрицания в прозе Treblo:** «no male voices» дало баритон и мужской хор («Отрицания в Treblo не работают, пол задавать позитивно») — [ANALIZ_Paim_Palman.md](ANALIZ_Paim_Palman.md)
- **Заказ чужой идиомы:** `driving electronic dance production` → tech house («это исполнение заказа, не дрейф») — [agents/prompt_writer.md](prompt_writer.md)
- **Квадратные скобки в лирике Treblo Simple поются** — журнал `POL006_TREBLO_POYOT_TEGI` (3149)
- **Формулировки состава, читаемые как смешанный:** «eight voices, two to a part» → мужской вокал в ведущей линии; «a men's choir chanting» = формула одиночного декламирующего мужчины — журнал 3320, `ERA_v4_paket` (3182)
- **YuE2:** проговор и шёпот вместо пения (Divano v8, DGA, Torrini, JW); металл и песок на «s/si/se/sa» в одних и тех же слогах; мужской «григорианский» хор; народный выкрик; заполненная `V: Ins` растягивает песню на треть; связная проза в стиле роняет мелодию — [yue2-progovor-sistemnyy-minus.md](yue2-progovor-sistemnyy-minus.md); [yue2-vtoraya-liniya-rastyagivaet.md](yue2-vtoraya-liniya-rastyagivaet.md); журнал 3332
- **Тяжёлый тёмный низ** («warm sub-bass, dark pads, dark warm top end») — у скучных вариантов низ 0.33–0.48 — [SRAVNENIE_IDEA_vs_CREATE.md](SRAVNENIE_IDEA_vs_CREATE.md)
- **Suno без Female:** мужской вокал в хоре (Largo, «Na ri nu li va») — журнал 3352, 3353
- **Мужской голос — не абсолютный запрет:** «Этот трек мне зашел хоть здесь и мужской вокал» — журнал 3354

### Inferences
- Противоречие, которое надо держать в голове: «dark warm top end» и медленный строгий пульс **сработали** на Largo (Suno, a cappella), а «dark warm top end / warm sub-bass» **провалились** в «треке под вкус» (скучно). Слова тембра зависят от полюса; универсальны только движение, арка и перекличка.
- Размах громкости не является необходимым условием (In Paradisum: 5.1 дБ). Единственный признак, общий для всех трёх зашедших Treblo «под вкус» и ACE IDEA, — плотность атак в гармонической части ≥ 3.6/с при почти полном отсутствии ударных.
- Клавесин (исключение из POL007 с причиной) не помешал v3 — но неизвестно, прозвучал ли он как клавесин: в разборе названо только «клавесин и струнные всё время в движении → 4.5 атаки/с».

### Gaps
- Порог «атаки/с» измерен на 5–6 треках; контрольной группы нелюбимого нет.
- Не проверено, что именно в In Paradisum даёт 4.5 атаки/с (клавесин, арфа, пиццикато?) — ухом и стемами не разобрано.

---

## 5. Полные дословные тексты лучших промптов

### Takeaway
Ниже — семь наборов текстов дословно, с путями. Важное уточнение: зашедший «Paim Palman'» получен **не** из файла `treblo/PROMPT.txt` пакета v2, а из стиля YuE2 `style_vkus_v2.txt` + партитуры ABC + слов (так записано в журнале и в разборе).

### Cited Findings

**5.1. v3 «Ave Maria — In Paradisum» (Treblo Simple, без референса; зашло 11.11).** Файл [PROMPT.txt](PROMPT.txt), 965 знаков:

> Solemn sacred cinematic choral song, celestial and reverent, E minor in the old aeolian mode, slow and swaying, about 60 BPM, beatless. It begins almost in silence: a low string drone and soft harpsichord ripples, like a breath drawn in a dark cathedral, and takes half a minute to bloom. One warm, clear mezzo-soprano sings Latin like a chant, many syllables on one note, then a gentle step down; each phrase leaps up a fourth and walks back down. Under her, slow chords hold for long bars over the drone. The song breathes in waves, swelling and settling. In every refrain the light changes: the harmony opens to C and D major, her voice rises higher, and a choir of women and children answers her like stained-glass light. Strings and harpsichord keep moving all the way. The bridge falls to a hush, almost still, then the last refrain is the grandest, the climax three quarters in, solemn and epic, before the drone returns, then a clear final chord, clean stop

- Style tags ([TAGS.txt](TAGS.txt)): `sacred vocal, choral, cinematic classical, female vocalist, ethereal, harpsichord, strings, drone, epic`
- Avoid ([AVOID.txt](AVOID.txt)): `male vocalist, gregorian chant, piano, drums, percussion, dance, upbeat, electronic, pop, spoken word, lo-fi, noise`
- Лирика: латынь «Venit Aura» от сочинителя, без квадратных скобок, секции через пустую строку, первая строка-вокализ «O... a... o...» — [LYRICS.txt](LYRICS.txt). В результате слов нет.
- Настройки: Форма Simple; Duration 4:00; без Upload audio; основа — ядро best_of_the_best из `Вкус Laimis по 260 трекам.md` — [NASTROJKI.txt](NASTROJKI.txt)
- Теги и Avoid в первом варианте пакета отсутствовали: «Забыл Avoid/теги в пакете v3 — добавлено по замечанию Laimis» — [SESSION 11.11](SESSION_2026-11-11_07-13-38_baza-260-vkus-eksperimenty_b5b9.md) §4

**5.2. v2 «Paim Palman'» (Treblo без референса; зашло 11.11).** Фактически поданный стиль — [style_vkus_v2.txt](style_vkus_v2.txt), 896 знаков:

> Sacred choral new age, cinematic, airy; D minor, 103 BPM, gently lilting half-time groove. A deep bowed cello opens alone, then harp and kokle arpeggios begin rippling and keep flowing all song long; a warm viola joins in the second verse. One warm, close mezzo-soprano with a pure, smooth tone; every word is sung legato on pitch, no spoken or whispered words, no shouts. A choir of women and children, high and silvery, answers each refrain line; no male voices. A soft frame drum and fingertip taps on wood enter with the first refrain, far behind the voices, like slow gliding flight; no drum kit. The song grows in waves from an intimate opening, thins to a hush in the bridge, then blooms into a majestic polyphonic climax about two thirds in, stays alive to the last refrain, then falls back to her lone voice over harp harmonics. Cathedral reverb, clean mix, clear final chord, clean stop

- Плюс вся партитура ABC: [score_vkus_v2.abc](score_vkus_v2.abc) (заголовок `M:4/4 L:1/32 Q:1/4=103 K:Dm`, две линии `V: Vocal` и `V: Ins`, аккорды в кавычках, метки `% intro / % verse / % chorus / % bridge`, 83 такта) и слова по слогам: [lyrics_vkus_v2.txt](lyrics_vkus_v2.txt) (псевдолатынь, первая строка «In pal ma cor tre mit co lum bae», рефрен «Vo li ta re me a / Te ne ra co lum ba / Re me a te ne ra / Te ma net pal mu la»)
- Что Treblo сделал с ABC: «взял тональность, темп, форму и длину, но мелодию написал свою»; совпадение 4-грамм интервалов 0.10 при случайной базе 0.08; голос закончился на 193.8 с при 193.4 по партитуре — [ANALIZ_Paim_Palman.md](ANALIZ_Paim_Palman.md)
- Слова, которые Treblo реально спел (склеил слоги и добавил «(la, la)»): [LYRICS_fakticheskie_Paim_Palman.txt](LYRICS_fakticheskie_Paim_Palman.txt)
- Отдельно подготовленный, но по записи журнала **не тот**, что дал зашедший трек, пакет Treblo v2 — [treblo/PROMPT.txt](PROMPT.txt), 921 знак:

> Sacred neoclassical new age with a Baltic-Celtic folk glow, cinematic and airy. D minor, 103 BPM in a gently swaying, lilting groove. A deep bowed cello opens alone, humming the refrain; then harp and kokle arpeggios begin rippling and keep flowing all song long. One warm, close mezzo-soprano with a pure, silky tone sings every syllable legato on pitch, like letting a white bird fly from an open palm. With the first refrain a choir of women and children answers her lines, high and silvery, and a soft frame drum with fingertip taps on wood enters far behind the voices, like slow gliding flight; a warm viola joins in the second verse. The bridge thins to a hush, then one bright major chord opens like dawn light, and the song blooms into a majestic polyphonic climax two thirds in, the refrain lifted higher. At the very end the bird returns: her lone voice over harp harmonics, then a clear final chord, clean stop

- его теги: `neoclassical new age, celtic new age, sacred vocal, ethereal, harp, cello, choral, female vocalist, cinematic`; Avoid: `male vocalist, gregorian chant, pop, spoken word, lo-fi, noise, dance` — [TAGS.txt](TAGS.txt), [AVOID.txt](AVOID.txt)

**5.3. v1 «Sacred Echoes of the North» (Treblo без референса; «отличный промпт… очень доволен»).** [PROMPT.txt](PROMPT.txt), 886 знаков:

> Sacred neoclassical new age with a Baltic-Celtic folk glow, cinematic. D minor, 100 BPM in a swaying, lilting long-short groove. A deep bowed cello opens alone, then arpeggiated harp and kokle start rippling under the voice and keep moving throughout, with light pizzicato upright bass, a soft frame drum and fingertip taps on wood. One warm, close mezzo-soprano with a pure, silky, crystal-clear tone sings every syllable legato on pitch, delicate vibrato on long notes. In each refrain her voice blooms into rich stacked harmonies with a choir of women and children, high and silvery, answering her lines. The song grows step by step from an intimate acoustic opening into a majestic, polyphonic climax two thirds in, then falls back to her voice alone over fading harp harmonics. Shimmering pads, cathedral reverb, bright airy top end, clean mix, then a clear final chord, clean stop

- теги: `neoclassical new age, celtic new age, sacred vocal, ethereal, harp, cello, choral, female vocalist, cinematic`; Avoid: `male vocalist, gregorian chant, pop, spoken word, lo-fi, noise, dance`; лирика — выдуманные слоги «Na ri nu li va ma ro la…» без скобок — [TAGS.txt](TAGS.txt), [AVOID.txt](AVOID.txt), [LYRICS.txt](LYRICS.txt)
- Suno по этому треку («Результат мне нравится») — [suno/STYLE.txt](STYLE.txt), 902 знака:

> Female voices only. Sacred neoclassical new age with a Baltic-Celtic folk glow, cinematic, E-flat major, about 108 BPM, swaying and lilting. Arpeggiated harp and kokle ripple under the voice and keep moving throughout; a bowed cello opens and returns between phrases; light pizzicato upright bass, a soft frame drum and fingertip taps on wood, far back. One warm, close mezzo-soprano, pure, silky and crystal-clear, smooth and soft on every s, legato on pitch, delicate vibrato on long notes. In each refrain her voice blooms into rich stacked harmonies with a choir of women and children, high and silvery, answering her lines. Grows wave by wave from an intimate acoustic opening into a majestic polyphonic climax, then falls back to her voice alone over fading harp harmonics. Shimmering pads, cathedral reverb, bright airy top end, light low end, wide dynamics, then a clear final chord, clean stop

**5.4. Largo / Swingle — Suno (зашли оба).** [prompt_d1_ref3.txt](prompt_d1_ref3.txt), 992 знака:

> Wordless a cappella, human voices only, no instruments of any kind, nothing bowed, nothing played. A slow baroque arioso sung as a hushed jazz ballad by a 1960s French vocal group, intimate studio, dark warm top end, restrained sorrow. Very slow and spacious: long unhurried notes, a steady metronomic pulse that never drifts, no rubato, no accelerating. One female soprano carries the whole melody alone on scat syllables ba-da-wa-da, long legato phrases, slow gentle vibrato, small embellishments; no other voice ever takes the lead. Beneath her the group sings short clipped detached dum on the beat, dry and staccato, falling completely silent between those notes: never sustained, never humming, no drone, no pedal tone, no held chord. In the gaps, and never together with them, other voices answer with short staccato tu-tu in close warm harmony, every backing note the same length. Through-composed: each phrase new, nothing looped. Voices from the first second to a quiet final chord.

[prompt_d2_ref4.txt](prompt_d2_ref4.txt), 1000 знаков:

> Wordless a cappella for female voices only, every sound sung, no instruments of any kind, nothing bowed, no strings. A slow baroque arioso sung as a hushed jazz ballad by a 1960s French vocal group, intimate studio, dark warm top end, restrained sorrow. Very slow and spacious: long unhurried notes, a steady metronomic pulse that never drifts, no rubato, no accelerating. One soprano carries the whole melody alone on scat syllables ba-da-wa-da, long legato phrases, slow gentle vibrato, small embellishments; she alone leads from first bar to last. Below her, deep contralto voices sing short clipped detached dum on the beat, dry and staccato, then fall completely silent: never sustained, never humming, no drone, no held chord. In those silences, and never together with the contraltos, mezzo voices answer with short staccato tu-tu in close warm harmony, every backing note the same length. Through-composed: each phrase new, nothing looped. Voices from the first second to a quiet final chord.

- Лирика обоих — слоги ручной расшифровки Laimis с метками секций, 50 строк / 299 слогов: [lyrics_oba.txt](lyrics_oba.txt)
- Готовый, но **не применённый** Exclude (242 знака): `strings, bowed strings, orchestral strings, violin, viola, cello, double bass, orchestra, string section, pizzicato strings, drums, percussion, beatbox, drone, sustained hum, pad, synthesizer, ambient, new age, big band, swing, looped phrase` — [exclude_suno_ref3.txt](exclude_suno_ref3.txt)
- Автоописание Suno по d1: «…one powerful full-voice female soprano lead with octave doubles… clipped male bass notes on the steady beat…» (доверие низкое) — [revers_d1.txt](revers_d1.txt), [CHTO_ETO.md](CHTO_ETO.md)

**5.5. Largo / Swingle — YuE2 pesnya18_solo (лучший дубль YuE2).** Стиль из [18_solo.json](18_solo.json) (`cot: melody`, `cfg_scale: 1.0`, `seed: 1`, `lyrics_final_solo.txt`, `score_final_solo.abc`):

> wordless a cappella, no words at all, scat syllables only; a baroque slow movement sung as a jazz ballad, 1960s French vocal group, intimate studio, dark top end, mournful; ONE soprano sings the whole melody as a solo, clear and unhurried, slow gentle vibrato, small embellishments, like a muted trumpet ballad; behind her the other voices answer in short staccato scat syllables of equal length, male basses on the beat like a pizzicato double bass, women between them, close warm harmony; strictly steady pulse, no rubato

- Партитура: 274 ноты, 84 такта, `M:2/4 L:1/32 Q:1/4=57 K:Db`, ноты из MusicXML (партия трубы, +3), ровная сетка 1.0525 с, фаза −0.33 с подобрана ухом, `V: Ins` пустая, `+12` в запись (YuE2 поёт октавой ниже) — [largo-swingle-luchshiy-recept.md](largo-swingle-luchshiy-recept.md); файлы `score_final_solo.abc`, `lyrics_final_solo.txt`

**5.6. Divano — Treblo и Suno (один и тот же текст; выбран d5 «Aveluma», затем зашли Suno #5 и #18).** [SUNO_STYLE.txt](SUNO_STYLE.txt) = PROMPT-часть [TREBLO_PROMPT.txt](TREBLO_PROMPT.txt), 867 знаков:

> Sacred choral-electronic new age in C minor, about 103 BPM, steady 4/4 with a restrained half-time ceremonial pulse. Low frame drum and soft toms support the voices on beats 1 and 3. A large mixed choir carries invented open-vowel syllables: warm lower male voices answer a clear floating upper female line. Build an original, memorable 3-5 note chant refrain, returning with small variations. Deep rounded bass, warm pads and drones, sustained cello and strings, delicate organ arpeggios. Keep the choir forward and intelligible, percussion soft, harmony spacious and solemn with a gradual luminous lift. Cathedral depth with human vocal detail, warm mids, rounded attacks. Short atmospheric intro, verse, recurring chorus, second verse, chorus, quiet bridge, fuller final chorus, resolved final chord and a short reverb tail. Let the vocal refrain carry the motion.

- Suno Exclude (209 знаков): `four-on-the-floor, eurodance, uplifting trance, club kick, trance lead, belting, diva runs, showy coloratura, solo pop male narrator, sung tags, english rap, harsh digital sheen, trap hi-hats, foreground piano` — [SUNO_EXCLUDE.txt](SUNO_EXCLUDE.txt)
- Лирика — выдуманные слоги «Aveluma serani / Omelia vare…»; для Suno с метками секций — [SUNO_LYRICS.txt](SUNO_LYRICS.txt)
- Версия «под измеренный d5» (16.09; все 4 клипа оставлены, лучшего нет): [SUNO_STYLE_v2.txt](SUNO_STYLE_v2.txt) — начало: «Sacred choral new age electronica with Celtic colour, 122 BPM in steady 4/4, a dark rotating D minor-C loop in D dorian; a large female choir sings invented open-vowel syllables in unison with soft doublings… working range F3 to C5 centred on G4 and A4…»

**5.7. Divano — YuE2 v8 (лучший дубль s8 — оценка 4).** Стиль из [v8_s1.json](v8_s1.json) (`cot: full`, `cfg_scale: 1.0`, сиды 1–8; партитура `score_divano_v8.abc`, слова `lyrics_divano_v8.txt` в `yue2`):

> sacred new age chant with a calm electronic pulse, 1990s European pseudo-Latin choral pop; C minor, 103 BPM, steady 4/4; a dark choir in low alto register sings in close unison, almost straight tone with very little vibrato, solemn and hypnotic; the melody moves by small steps with many repeated notes, like a Gregorian recitation; the same short refrain returns again and again like a mantra; the groove is carried by a deep round synth bass; percussion is very light and far in the background, only a soft distant pulse, no prominent kick drum, no drum fills; sustained string pads and choir in front; natural minor harmony, slow chord circle; wide cathedral reverb, warm dark mix

- Урок Divano по партитуре: ухо сочло SheetSage2-партитуру точнее MuScriptor («на слух кажется score_divano_ss2.abc более точным»); итог — купленные ноты «как есть», ритм от SheetSage2, ноты под слоги не дробить — [divano-uho-vybralo-sheetsage2.md](divano-uho-vybralo-sheetsage2.md)

### Inferences
- Самый «чистый» образец работающего промпта «под вкус» — v1 (5.3) и v3 (5.1): оба написаны уже после урока «медиана — не рецепт», оба в прозе, оба ≤ 966 знаков, оба с тегами `female vocalist` и Avoid `male vocalist, gregorian chant…`.
- v2 показывает, что длинный структурный ввод (ABC) Treblo использует как каркас формы и длины — это единственный известный способ задать сервису точную форму и длительность голоса.

### Gaps
- Исходный «скучный» ACE-caption (до правки) отдельным файлом не найден; в `CAPTION.txt` лежит уже исправленная версия.
- В какое поле Treblo был вставлен ABC (описание или лирика) — не записано.

---

## 6. Жёсткие ограничения, которым обязан удовлетворять любой новый промпт

### Takeaway
Ограничения проверяются кодом `validate_package.py` до отправки (код возврата 1 = не отправлять): длины, 3-граммы, скобки, отрицания, рояль, имена артистов, кириллица, концовка.

### Cited Findings
- **Длины:** Style ≤ 997 (Treblo) / ≤ 1000 (Suno), Exclude ≤ 1000 — «длины считает код» (закон №4); лирика Treblo до 5000 знаков (проверка валидатора «642 / 5000») — [LAWS.md](LAWS.md); [VALIDATION.json v3](VALIDATION.json)
- **Оригинальная лирика:** «3-граммы лирики против `lyrics.csv` = 0, кодом, **до отправки**, с отметкой времени» (закон №2); корпус `lyrics.csv`, md5 06df492c08170f8a61e02de364e3f756, 843 строки, 49172 3-граммы — [LAWS.md](LAWS.md); [VALIDATION.json v3](VALIDATION.json)
- **Имён артистов в Style нет** (закон №10) — [LAWS.md](LAWS.md)
- **Treblo Simple: EXCLUDE/отрицания не использовать** (закон №5; «отрицания — аттракторы»); **Avoid разрешён только в форме Advanced** как поле тегов из справочника `treblo_tags_v3.txt`; форма объявляется полем `form` в пакете — [LAWS.md](LAWS.md); журнал `DEC_treblo_avoid_allowed_in_advanced_20260917` (3292)
- **Квадратные скобки поются в Treblo Simple** (POL006): в лирике без `[]`, секции через пустую строку; в выделенном поле `Custom Lyrics` скобки — штатный формат секций — [SERVICES_TREBLO.md](SERVICES_TREBLO.md) §1–2
- **Рояль** (POL007): слово piano/keys/keyboard/rhodes в Treblo не пишется вообще, даже в EXCLUDE; исключение только флагом `--allow-piano "<причина>"` (так пропущен клавесин v3). **На Suno piano в Exclude разрешён** — журнал `POL007…` (3159), `DEC_piano_words_in_exclude_suno_ok_20260916` (3269)
- **Слово без носителя в измерениях вычёркивается** («bright» без замера яркости по стемам) — [PIPELINE.md](PIPELINE.md) §2
- **ANTI-HUM:** финал `clear final chord, short tail, clean stop`; не писать `long reverb tail` / `sustained drone` — [agents/prompt_writer.md](prompt_writer.md)
- **В лирике только латиница** (в спетый текст однажды просочилась кириллица «vели»); единицы DSP в Style не писать («сервис не парсит») — журнал `ERA_v4_paket` (3182); [VALIDATION.json v3](VALIDATION.json)
- **Мужской голос:** флаг `male_forbidden` в валидаторе; на Suno обязателен `Vocal Gender: Female`; на Treblo — тег `female vocalist` + Avoid `male vocalist`, в прозе пол задаётся позитивно, без слова male — [NASTROJKI.txt Suno v1](NASTROJKI.txt); [ANALIZ_Paim_Palman.md](ANALIZ_Paim_Palman.md)
- **Теги секций в лирике:** Treblo — нет; Suno Cover по референсу — нет (структуру задаёт референс); Suno без референса — да, минимум, по измеренной структуре («при 8 тегах 3–6 швов на дубль, при 2 тегах — ноль у пяти дублей из шести») — [PIPELINE.md](PIPELINE.md) §7.5
- **Процессные правила Laimis:** текст песни показывается ему до генерации; лирика замораживается выбором референса (под референс переписываются только Style и Exclude); лирику пишет субагент-сочинитель (пакет без `lyrics_author` не проходит); Suno-промпт пишется под измеренный референс, а не копируется с Treblo; генерации переименовываются под локальный номер; Voices/personas не использовать; Personalize My Taste Off; дрон не писать одновременно в Style и в метатегах лирики — журнал 3287, 3273, 3275, 3264, `F001_drone_v_dvuh_polyah` (3124); [SERVICES_SUNO.md](SERVICES_SUNO.md)
- **YuE2:** темп и тональность в `style` не работают — задаются `Q:`/`K:` в ABC; партитуру писать на октаву выше желаемого звучания (регистр выбирает пол певца); один блок лирики на одну метку `%` партитуры; `V: Ins` пустая; слог на ноту — [YuE2 промптинг и каверы.md](YuE2%20промптинг%20и%20каверы.md); журнал 3321
- Запрет слов «понравится / зайдёт» на основании чисел (закон №1) — [agents/prompt_writer.md](prompt_writer.md)

### Inferences
- Правила проекта противоречат практике зашедших промптов в трёх местах, и новый промпт должен это учитывать явно: (1) закон №5 запрещает отрицания в Treblo, но стиль «Paim Palman'» содержал «no spoken or whispered words, no shouts», «no male voices», «no drum kit» — трек зашёл, хотя «no male voices» дало баритон; (2) пакеты v1–v3 объявлены `form: simple`, но несут TAGS и AVOID — то есть фактически использовалась расширенная форма с Avoid; (3) оба зашедших Suno-промпта Largo почти целиком состоят из отрицаний («no instruments of any kind, nothing bowed… never sustained, never humming, no drone»), а «steady metronomic pulse… no rubato» — слова без единиц, но выведенные из замера (разброс периода 1.2 %).
- Исключение по 3-граммам существует на практике: «la la a» из вокализа референса принято сознательно. Нулевой порог — правило для нового текста, а не для замороженного.

### Gaps
- Нет записи, что запрет «отрицания = аттрактор» перепроверялся на Treblo v3 после августа, кроме одного случая «no male voices» (n=1; при этом «no drum kit» и «no spoken words» в том же промпте исполнились — ударных и проговора нет).

---

## 7. Как поля анализа до сих пор переводились в слова промпта и где терялась информация?

### Takeaway
Было два режима перевода. Для каверов (сентябрь) — построчный provenance «измерение → фраза» (жанр MAEST → первая фраза, BPM, лад, доли стемов → роли, pyin → регистр, allin1 → форма). Для «трека под вкус» (ноябрь) — статистика острова/ядра → замысел (ZAMYSEL.md) → образная проза. Потери: в промпт не попадают кривая движения в числах, гармонический ритм, плотность атак, размах, баланс низа и многое о голосе; а самые действенные слова (инструменты-носители движения, образы, «choir of women and children») измеренной основы не имеют.

### Cited Findings
- Правило роли: каждая строка промпта помечается `measured` (файл+ключ) / `recipe` / `invented`; «слово без носителя в измерениях… вычёркивается» — [agents/prompt_writer.md](prompt_writer.md)
- Образец перевода (Torrini, 18 строк provenance): MAEST Trip Hop 0.514 + Downtempo 0.445 → «Trip-hop downtempo with a warm summer haze»; beat_this 88.2 → «88 BPM, four-four»; смена лада по сегментам → «Opens bright in A major and settles into A minor from the chorus onward»; harm_rate 2.1 смены/мин → «the harmony turning only twice a minute»; бас 52.5 % энергии → «A deep round bass leads the whole track as its main layer»; голос 10.4 % энергии → «sits low inside the groove as one more layer»; медиана f0 D4, амбитус 7.8–10.2 полутона → «centred on the D above middle C, moving in a narrow span under an octave»; полифония 2.19, кадров с 3+ высотами 0 % → «doubling herself in soft two-part harmony» (слова choir/SATB не взяты); allin1 → «Long instrumental intro before the first voice, two instrumental stretches inside» — [PROVENANCE.json](PROVENANCE.json)
- Перевод «статистика острова → замысел» (v2): остров О4 «Сакральный хор» (20 треков) → K:Dm (самая частая тоника минорных), аккорды i, iv, bVI, bVII, bIII; 103 BPM = медиана острова 103.4 (ощущается вполтемпа); тихий вход −7 дБ, 3 волны, пик на 70 % → форма 83 такта с «волнами» и вершиной D5 на 69–70 %; диапазон 17 полутонов → A3–D5; «глубокая виолончель в начале» и ритм «таам-там» — из вердикта уха по v1 s1 — [ZAMYSEL.md v2](ZAMYSEL.md)
- Перевод «ядро BoB → промпт v3»: тихий вход → «It begins almost in silence»; подъём ~30 с → «takes half a minute to bloom»; дышащая громкость → «breathes in waves, swelling and settling»; поздняя кульминация → «the climax three quarters in»; бесударно → «beatless»; песнопение/латынь → «sings Latin like a chant, many syllables on one note»; медленная гармония с бурдоном → «slow chords hold for long bars over the drone»; светлый припев из своего лада → «the harmony opens to C and D major»; ход «кварта вверх — шагами вниз» → «each phrase leaps up a fourth and walks back down» — [suno_bez_ref/NASTROJKI.txt](NASTROJKI.txt) (перечень ядра); [PROMPT.txt v3](PROMPT.txt)
- **Потеря 1: то, что делает трек любимым, не видно приборам.** «Замеры описывают поверхность звука. Ядро описывало то, ЧТО ДЕЛАЕТ ТРЕК ЛЮБИМЫМ»; по осям брака эталоны и «так себе» не различаются; различают «слоёность и перекличка голосов, логика мелодии, густота оркестровки» — журнал `CORR_vybrosil_validirovannoe_yadro` (3160)
- **Потеря 2: приборы мелодической логики и слоёв провалились** (связь со слухом отрицательная, ρ −0.611); тип и возраст голоса «не умеет определять ни одна из четырёх проверенных систем» — журнал `FIND_pribory_melodii_i_sloev_provalilis` (3164), `DEC_treblo_ischet_idei_suno_daet_golosa` (3174)
- **Потеря 3: ярлыки вместо фактов.** Корзина `bass` htdemucs принята за бас; voiced 81 % — за «поют непрерывно»; ярлык кластера «Сакральное сердце» не соответствовал измерениям трека Don't Go Away; Flamingo выдумывает рояль, барабаны, слова, пол голоса — журнал `C007_bas_iz_yarlyka` (3140), `C005` (3136), `DONTGOAWAY_source_analysis_20260916` (3258); [ANALIZ_Paim_Palman.md](ANALIZ_Paim_Palman.md)
- **Потеря 4: разрыв копится на Treblo.** Дубль Treblo уходит от заказанного темпа и лада (Divano: 103→122 BPM, C minor→D дорийский; Jane Weaver: 130→150, A→E minor; v1: D minor→E♭ major); Suno затем точно копирует референс — журнал 3219, 3229; [PROJECT_CONTEXT.md](PROJECT_CONTEXT.md) (17.09)
- **Потеря 5: мелодия не передаётся словами и не передаётся ABC в Treblo** (совпадение 4-грамм 0.10 при случайных 0.08); у YuE2 без точных нот мелодия сплющивается в одну высоту (Jane Weaver) или вступление неузнаваемо (Torrini) — [ANALIZ_Paim_Palman.md](ANALIZ_Paim_Palman.md); [SESSION 06.11](SESSION_2026-11-06_09-31-14_kaggle-baza-uho-yue2_7d3e.md)
- **Потеря 6: координата вместо события.** «„кульминация на двух третях“ — координата, а не событие»; после правки арка описывается событиями — [SRAVNENIE_IDEA_vs_CREATE.md](SRAVNENIE_IDEA_vs_CREATE.md)
- **Слова без измеренной основы, которые при этом сработали:** «kokle», «Baltic-Celtic folk glow», «like letting a white bird fly from an open palm», «like stained-glass light», «choir of women and children», «fingertip taps on wood» (последнее — из слов Laimis о v1 s1, а не из прибора: Gemini назвал это шейкером, Laimis — щелчками пальцев) — [PROMPT v1](PROMPT.txt); [VERDIKTY.md](VERDIKTY.md)
- **Измеренные после генерации признаки, которые в промпт числом не идут:** атаки/с в гармонической части, размах p90−p10, доля пика, число волн > 3 дБ, низ < 150 Гц, ударная доля, crest, HF 8–11 кГц — инструмент `dvizhenie.py`; в промпте им соответствуют только качественные слова («keep moving», «breathes in waves», «light low end», «wide dynamics») — [ANALIZ_In_Paradisum.md](ANALIZ_In_Paradisum.md)
- Теги сервиса и реверс-промпт в промпт не переносятся: теги Treblo — «один из флажков», «не источник строк промпта»; реверс Suno «врёт» — [agents/prompt_writer.md](prompt_writer.md)

### Inferences
- Таблица потерь «факт анализа → есть ли слово в промпте»:
  - попадают: жанр/идиома, BPM, лад и 2–4 аккорда, тип голоса и регистр, роль баса/ударных, форма секциями, наличие интро, пространство (одним словом);
  - не попадают или попадают без силы: гармонический ритм (кроме Torrini/DGA), плотность атак, кривая громкости в числах, время входа голоса (кроме «half a minute»), доля низа, интервальный профиль мелодии (кроме v3: «кварта вверх — шагами вниз»), мелизматика/слогов на ноту (кроме v3), вибрато (ширина/частота), число и пол голосов в подпевке, панорама/ширина, слова о языке текста и фонетике (кроме борьбы с «s»), CLAP-соседи (никак не переводятся в слова);
  - есть в промпте, но без измерения: конкретные инструменты-носители движения (арфа, кокле, клавесин, виолончель), образы, возрастной состав хора, «cathedral reverb» (реверберация прибором не меряется).
- Самые действенные слова последних «зашло» пришли из двух источников, которые не являются приборным анализом: (а) слова Laimis из вердиктов уха (виолончель, «полёт», постукивание, «храм», переклички); (б) стиль, который модель ACE написала сама (6/8, арпеджио арфы и цимбал, пиццикато, «от интимного к величественной полифонической кульминации»). То есть рабочий словарь промпта собран из уха и из «самоописаний» генераторов, а не из полей анализа базы.
- Обратная петля «промпт → результат → замер исполнения» существует только для трёх треков (таблицы «просили / вышло» в ANALIZ_*.md). Она показывает, какие слова сервис исполняет; это более прямой материал для словаря промпта, чем анализ оригиналов.

### Gaps
- Нет единой таблицы «поле анализа базы → фраза промпта» для 260 треков; перевод каждый раз делался вручную под трек.
- Агентские шаги волн 1–2 (flamingo_voprosy, annotaciya) не сделаны — словесных аннотаций по трекам базы, из которых можно брать язык, нет.
- Не измеряются: реверберация/пространство, тип и возраст голосов, перекличка (прибор «разделимости тембров» забракован), «логика мелодии».
- Пропущенный голос у ~20–27 «безголосых» треков, год и жанры Spotify не использованы, контрольной группы нелюбимого нет — [SESSION 11.11](SESSION_2026-11-11_07-13-38_baza-260-vkus-eksperimenty_b5b9.md) §6

---

## 8. Чему научился агент «Ухо Laimis»: калибровка и рубрика

### Takeaway
«Ухо Laimis» — набор промптов-судей в `uho_laimis`. Единственная рабочая конфигурация — Gemini-слушатель v3, который слушает аудио сам: ρ = 0.81 к подробному разбору Laimis на 8 дублях Divano v8, но щедрее на ~1.4 балла. Текстовый судья по рецензиям Flamingo дал ρ = 0.00, а на «треке под вкус» Gemini дал ρ = −0.57. Агент — подсказка порядка прослушивания, не судья.

### Cited Findings
- «Gemini 3.8 Flash слушает сам (v3): ρ = 0.81, но щедрее на ~1.4 балла. Таймкоды шёпота (3:42 против 3:44 у Laimis) и бита (2:48 против 2:47) совпали; колотушки s7 пропустил»; «Flamingo-рецензии → текстовый судья v2.1: ρ = 0.00. Flamingo не слышит проговор, итало-диско, дешёвый синт» — [SESSION 06.11](SESSION_2026-11-06_09-31-14_kaggle-baza-uho-yue2_7d3e.md) §3
- На дублях «трека под вкус» v1: «Gemini 3.6 Flash против уха: Spearman −0.57, щедрее в среднем на 1.6 балла. Песка не услышал ни в одном дубле»; выдумывает вход барабана и виолончель — [VERDIKTY.md](VERDIKTY.md)
- describemusic.net: полезен как третья голова, но выдумывает (фортепиано, «гобой») и «мужской вокал в хоре не услышал» — [ITOGI_EKSPERIMENTA.md](ITOGI_EKSPERIMENTA.md)
- Эталон калибровки — подробный разбор Laimis Divano v8: s8 4, s2 3.5, s7 3, s5 2.5, s4 2.5, s3 2, s1 2, s6 1.5; быстрый утренний вердикт того же дня был другим (s2, s4) — журнал 3339, 3341; [PROCESS.md](PROCESS.md) §5
- Рубрика плюсов (с трассировкой к источникам): интересный вокал — главный источник «зашло»; переклички солистки с хором, слоёные женские голоса; мелодия прослеживается и узнаётся (тональный центр, мотив, повтор); вокал «словно в большом храме»; мальчишечьи голоса «как у Libera»; эмбиентный звук как в оригинале; оперный голос при связной мелодии; движение лучше статики; тёплый тёмный звук, мало ударных; тихое и дышащее ≠ брак — [PROCESS.md](PROCESS.md) §4
- Рубрика минусов: проговаривание вместо пения (минус, только если его нет в оригинале); шёпот-«заклинания»; колотушки «лошади по мостовой»; дешёвый приглушённый синт 80-х; итало-диско-манера; «попса тынц-тынц»; «клубнячок» (промах по задаче, не брак качества); глюки и металл в голосе; солистка теряется за подпевкой или басами; мужской голос, которого нет в оригинале; пение тегов; шум и потеря мелодии; цифровой песок; рояль впереди при тонкой аранжировке; долгое вступление, статичная вторая половина — [PROCESS.md](PROCESS.md) §4
- Мерка этапов: «YuE2 — близость; Treblo — интересная тема; Suno — как музыка» (выведена из памяти и вердиктов; Laimis её так прямо не формулировал) — [PROCESS.md](PROCESS.md) §4–5
- Метод v3: слушать целиком, сначала хронология с таймкодами, потом суждение; одна оценка на файл, половинки и колебания допустимы; числа приборов на оценку не влияют; слова «хит», «точно понравится» запрещены — [PROMPT_UHO_LAIMIS_v3_slushatel.md](PROMPT_UHO_LAIMIS_v3_slushatel.md)
- Суть вкуса в промпте судьи: «Тёплая меланхоличная невесомость. Голос (или ведущий звук) парит как фактура, а не как исповедь, внутри огромного, но интимного пространства… нежная, но не эйфоричная; мистическая, но не религиозная; тёмная, но как левитация, а не как груз» — [PROMPT_UHO_LAIMIS_v3_slushatel.md](PROMPT_UHO_LAIMIS_v3_slushatel.md) §5.1
- Более поздние уточнения вкуса из вердиктов, которых в рубрике v3 (06.11) ещё нет: песок на «s» — «главный минус после проговора»; ударные «делают попсовее»; мужской «григорианский» хор — «не хочу»; народный выкрик — «не к месту»; плюсы — глубокая виолончель, альт, арфа, «ощущение полёта» — [VERDIKTY.md](VERDIKTY.md)
- Qmax (близость к оригиналу) совпал с ухом на Largo (18 против 20) и не совпал на подробном разборе Divano v8, на Torrini и на Suno Largo (зашедшие хуже по Qmax) — журнал 3332, 3341, 3343, 3338

### Inferences
- ρ = 0.81 получено на одной партии из 8 дублей кавера, причём отрывок этого же разбора вшит в полный промпт как образец; на следующей партии (другая задача, другая версия Gemini) связь отрицательная. Полагаться на агента для отбора «трека под вкус» нельзя; его польза — таймкоды событий (шёпот, вход бита).
- Рубрика «Уха» — готовый словарь запретных и желаемых явлений словами самого Laimis; она ближе к языку промпта, чем любой прибор, и её стоит использовать как список проверок нового промпта (нет ли в нём слов, притягивающих «колотушки», «дешёвый синт», «тынц-тынц»).

### Gaps
- Нет калибровки «Уха» на Treblo/Suno-результатах и на треках без оригинала.
- Версии Gemini в отчётах различаются («3.8 Flash» в сессии 06.11, «3.6 Flash» в вердиктах 07.11) — какая модель давала ρ = 0.81, по одному источнику не перепроверить.

---

## 9. Какие эксперименты были запланированы, но не проведены?

### Takeaway
Проект поставлен на паузу 11.11.2026. Не запущены все пакеты продолжения «Paim Palman'» и инструментальный v3; не сделаны прогон Suno с негативом на платной подписке, Treblo-этап четырёх перепройденных треков и LoRA по острову.

### Cited Findings
- «Laimis останавливает работу над проектом на неопределённое время (11.11.2026)» — [SESSION 11.11](SESSION_2026-11-11_07-13-38_baza-260-vkus-eksperimenty_b5b9.md)
- **Неиспользованные пакеты v2** (референс — «Paim Palman'»): `suno_ref` (Suno Cover: v6 Pro, Max Mode On, Female «обязательно, иначе Suno оставит баритон референса», Weirdness 15, Style Influence 50, Audio Influence 55; есть вариант Б с сохранением баритона), `suno_bez_ref/` (Style Influence 65), `treblo_ref/` (Treblo с референсом, Duration 3:50), `acemusic/` — [SESSION 11.11](SESSION_2026-11-11_07-13-38_baza-260-vkus-eksperimenty_b5b9.md) §2, §6; [suno_ref/NASTROJKI.txt](NASTROJKI.txt)
- **Неиспользованный пакет v3:** `treblo_instr` — инструментальная версия («пятый мир»: знакомая тема в парадном костюме), соло-скрипка, гобой, литавры в финале — [treblo_instr/PROMPT.txt](PROMPT.txt)
- **Вердикт уха по 8 дублям YuE2 v2 не получен** — [SESSION 11.11](SESSION_2026-11-11_07-13-38_baza-260-vkus-eksperimenty_b5b9.md) §6
- **Suno Largo с негативом на платной:** «когда будут деньги я еще с негативным промптом прогоню их и с правильными настройками»; план: v6 Pro, Max Mode On, Female, Weirdness ~15, Style Influence выше середины, Audio Influence 30–40; Exclude готов; идея заказать `octave doubles` сознательно — [suno-promt-largo-chto-srabotalo.md](suno-promt-largo-chto-srabotalo.md)
- **Перегенерировать Suno v1 с галочкой Female** (тот же промпт и референс); пакет Suno без референса v1 лежит в `bez_referensa` — [ITOGI_EKSPERIMENTA.md](ITOGI_EKSPERIMENTA.md)
- **Четыре трека заново через YuE2:** этап YuE2 пройден (вердикты 05.11: Divano s8=4, DGA s6=4, Torrini s2=3, Jane s4=3+); Treblo-пакеты `treblo_yue2/` и референсы готовы, «Treblo запускает Laimis» — вердиктов Treblo/Suno по новому порядку нет; открыты партитуры Torrini (вступление) и Jane (сплющенная мелодия) — [PROJECT_CONTEXT.md](PROJECT_CONTEXT.md); [SESSION 06.11](SESSION_2026-11-06_09-31-14_kaggle-baza-uho-yue2_7d3e.md) §7
- **Оставшиеся пилоты через YuE2:** Enae Volare, Churchyard, So Long Farewell; Nights и Alla Figaro — инструментальные — [SESSION 06.11](SESSION_2026-11-06_09-31-14_kaggle-baza-uho-yue2_7d3e.md) §7
- **LoRA для стадии NAR YuE2 на одном острове вкуса**, A/B на одной партитуре и одном сиде; до старта проверить наличие официального кода обучения — [lora-po-ostrovam-vkusa.md](lora-po-ostrovam-vkusa.md)
- **YuE2, непроверенное:** A/B анти-проговора на одном сиде; `negative_style` против проговора; подбор слогов без «s» в долгих нотах; ограничение `max_tokens` для удержания длины при заполненной `V: Ins` — [yue2-progovor-sistemnyy-minus.md](yue2-progovor-sistemnyy-minus.md); [yue2-vtoraya-liniya-rastyagivaet.md](yue2-vtoraya-liniya-rastyagivaet.md)
- **Era4 (Enae Volare Mezzo):** долг — замер яркости по стемам на оригинале до нового промпта; новая партия не делалась — журнал `era4_ushi` (3198)
- **Следующий шаг при возобновлении:** «Послушать вслепую места 1–10 и 50–60 рейтинга; затем волна 3 полным циклом и новый анализ на цели BoB/ручных плейлистов»; острова вкуса и треки под каждый остров — после полной базы — [SESSION 11.11](SESSION_2026-11-11_07-13-38_baza-260-vkus-eksperimenty_b5b9.md) §7
- Не закрытые вопросы вкуса из TASTE.md: модель Suno для ERA-грува («master v5» против «v6 Pro» против кастомной + Max) — [TASTE.md](TASTE.md) §5

### Inferences
- Самый дешёвый и информативный незапущенный опыт — пакет `suno_ref/` v2 с Female: он проверяет сразу два открытых вопроса (сохранит ли Suno арку Treblo при смене пола голоса; работает ли Audio Influence 55).
- Ни один из запланированных опытов не проверяет главный пробел раздела 7 — какие слова промпта сервис исполняет. Для этого нужен A/B одного промпта с одной изменённой фразой (например, с «keep moving all the way» и без), а таких в плане нет.

### Gaps
- Нет сведений, что Laimis запускал Treblo-пакеты `treblo_yue2/` четырёх пилотов после 06.11 (в журнале вердиктов нет).
- Остановленные очереди базы analiz-029…032 — при перезапуске проверить, что ранги вернулись в очередь (к промптам не относится, но влияет на данные для следующего анализа).
