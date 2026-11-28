# Остров «Nocturnal Dream-Pop / Ethereal Trip-Hop» — промпты Treblo, Suno, ACE, Gemini (27.11.2026)

Пресет №3 ветви вкуса из `docs/TASTE.md` §6 (Julee Cruise, Emilíana Torrini, Hooverphonic), с одной правкой по отзыву внешнего агента.
Не запускались.

## Основа
- Рецепт Torrini (`per_track/2026-09-17_emiliana_torrini_unemployed_in_summertime/prompt/`, зашло 9 дублей из 12): голос — слой внутри грува,
  ведущий круглый бас, щётки далеко позади, долгое вступление без голоса, чистый финал.
- Замеры 32 треков острова в 260 (Torrini, Hooverphonic, Jane Weaver, Morcheeba, Goldfrapp, Massive Attack с женским голосом, Aurora,
  iamamiwhoami, Keren Ann, Julia Holter, Lisa Hannigan, Ane Brun) против остальных:
  низ 32 % против 25 % (**бас громче** — обратное ядру); скольжений голоса 15 в минуту против 8 и вибрато 14 % нот против 6 %
  (**голос скользит** — правило ядра «чистые ноты» здесь НЕ действует); фразы 3.6 с против 2.9 с; сетка ~100 BPM, ощущается ~48;
  минор 17 / мажор 15; начало тише середины на 2.1 дБ против 1.3; размах 7.0 против 6.0 дБ.
- Под Cruise / Hooverphonic: вибрафон, гитара с тремоло в большом эхе, струнные, отвечающие голосу.

## Правки по агенту
Принято: бас «prominent but soft-edged, flowing melodically»; голос «close, intimate, softly breathy and expressive, sings every word on pitch»
(против шёпота; в Exclude Suno добавлен whisper); крючок в финальном припеве поднимается выше всего (против сонной однообразности);
темп — A/B 90 против 100 в Suno (в Treblo цифр нет). Имя острова уточнено: Nocturnal Dream-Pop / Ethereal Trip-Hop.

## Файлы
| сервис | файлы | длина | проверка |
|---|---|---|---|
| Treblo (Advanced) | `treblo_style.txt`, `treblo_tags.txt`, `treblo_avoid.txt`, `treblo_lyrics.txt` (без скобок) | 977/997 | `VALIDATION_treblo.json` — пройдено |
| Suno, версия 90 | `suno_style_90.txt`, `suno_exclude.txt`, `lyrics.txt` | 982/1000 | `VALIDATION_suno_90.json` — пройдено |
| Suno, версия 100 | `suno_style_100.txt` (отличается только темпом) | 983/1000 | `VALIDATION_suno_100.json` — пройдено |
| ACE (acemusic.ai, v1) | `ace_style.txt`, `ace_lyrics.txt` (метки частей с указаниями) | 485/512 | `VALIDATION_ace.json` — пройдено |
| Gemini (Lyria) | `gemini_prompt.txt` (96 bpm) | — | длина и слова — кодом |

Слова — `lyrics.txt`, «Low Tide in the Hallway», английский, субагент-сочинитель; строка «I wade to where you used to be» заменена им на
«I wade out to your empty chair» после совпадения 3-граммы «used to be» с `db/lyrics.csv`; теперь совпадений 0.

## Настройки
- Suno: Vocal Gender **Female**, v6 Pro, Max Mode On, Personalize Off, Weirdness ~15; версии 90 и 100 — одинаковые настройки, по нескольку дублей.
- ACE: acemusic-v1, `duration_sec` ~240; 4 кредита за запуск (2 версии).
- Gemini: полные 3 минуты — на платном тарифе.

## Что мерить на дублях (без уха, по правилу 26.11)
Бас против голоса (не стал ли бас громче голоса); нет ли шёпота; где пик громкости; поднимается ли крючок в финальном припеве; 90 против 100.
