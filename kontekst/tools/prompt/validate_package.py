#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
validate_package.py — ворота пакета промпта ДО отправки в сервис (закон №2, №4, №5, №10; POL006, POL007).

v2, B-2 15.09.2026: слиты минимальный валидатор Codex (07.09: длина, скобки, 3-граммы, хеш источника) и проверки
сборщиков августа build_era / build_r2_libera / build_batch2_r001 / build_prompt_r001 / build_lyrics_r001
(запреты, отрицания, POL007, единицы DSP, гул в конце, концовка по белому списку, имена, мужской голос по цели).
Правила взяты оттуда дословно; новое — только разделение по сервису и кириллица.

ЗАПУСК
  python tools/prompt/validate_package.py --package <пакет.json> --out <VALIDATION.json>
  python tools/prompt/validate_package.py --dir per_track/<трек> --service treblo --dsp divano_dsp.json --out <VALIDATION.json>
      (--dir читает старый PREPARATION.json Codex: style, lyrics, source)
  python tools/prompt/validate_package.py --selftest
Пакет (JSON): {"service": "treblo"|"suno", "style": "...", "exclude": "..."|null, "lyrics": "...",
               "source": <путь к оригиналу/референсу, необязательно>, "analysis_sha256": <sha256 из анализа, необязательно>,
               "lyrics_author": "lyricist_subagent:<id>" | "frozen_by_reference:<id>" | "historical_manual:<причина>"
                                | "laimis:<id решения DEC_… в журнале>"}
  lyrics_author ОБЯЗАТЕЛЕН, если лирика непустая (16.09.2026): лирику пишет субагент-сочинитель
  (prompts/PROMPT_LIRIK_v4.md, agents/lyricist.md). Пустое поле = отказ — именно молчание означало
  «оркестратор написал сам», и так вышли два однотипных текста кампании.
Флаги-исключения (каждое пишется в VALIDATION.json с причиной; без причины — отказ):
  --allow-piano "<причина>"          POL007: рояль в Style (правило Laimis: только если вокал и мелодия его искупают)
  --allow-cyrillic-lyrics "<причина>" кириллица в лирике (латышский/русский текст задуман)
  --male-forbidden                    цель — детский/женский хор: male/tenor/baritone/bass voice запрещены
  --ending-free "<причина>"           концовка не из белого списка ANTI-HUM
Выход: VALIDATION.json (checked_at UTC — обязан быть РАНЬШЕ отправки), код 0 — все ворота пройдены, 1 — нет, 2 — ошибка входа.
Существующий файл --out не перезаписывается.

ЧТО ЭТО НЕ ДОКАЗЫВАЕТ: 0 совпадений 3-грамм — только отсутствие совпадений с локальным корпусом (630 текстов),
не всеобщую оригинальность; прохождение ворот не говорит ничего о том, «зайдёт» ли трек (закон №1).
"""
import argparse
import csv
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

VERSION = "validate_package v2 (B-2 15.09.2026)"
KOREN = Path(__file__).resolve().parents[2]
КОРПУС = KOREN / "db" / "lyrics.csv"
КОРПУС_MD5 = "06df492c08170f8a61e02de364e3f756"
ЖУРНАЛ = KOREN / "db" / "favorites_master.jsonl"
# acemusic (26.11.2026): MCP ace-music — style ≤1000, поля exclude нет; запреты по навыку сервиса пишутся в style как «no …»
ЛИМИТ = {"treblo": {"style": 997}, "suno": {"style": 1000, "exclude": 1000}, "acemusic": {"style": 1000}}
ЛИМИТ_ЛИРИКИ = 5000

# --- правила (дословно из build_* августа) -----------------------------------------------------------
ОТРИЦАНИЯ = [r"\bno\b", r"\bnot\b", r"\bnever\b", r"\bwithout\b", r"\bavoid\b", r"\bexcept\b", r"\bless\b"]
РОЯЛЬ = [r"\bpianos?\b", r"\bkeyboards?\b", r"\brhodes\b", r"\bcelesta\b", r"\bkeys\b", r"\bharpsichord\b"]
МУЖСКОЙ = [r"\bmale\b", r"\btenor\b", r"\bbaritone\b", r"\bbass voice\b"]
ЕДИНИЦЫ_DSP = [r"\bd[bB]\b", r"\bk?[hH]z\b", r"\bhertz\b", r"\bdecibels?\b", r"\bRMS\b", r"\bcrest\b", r"\bcents\b",
               r"\bmilliseconds\b", r"\bLUFS\b"]
ГУЛ = ["long reverb tail", "sustained drone", "receding into reverb", "ambient flow", "fade out"]
КОНЦОВКИ = ("cathedral reverb with a clean defined ending, clear final chord, short tail, clean stop",
            "clear final chord, short tail, clean stop",
            "then a clear final chord, clean stop")
ИМЕНА_ФИКС = ["libera", "prizeman", "enya", "era", "preisner", "shapplin", "callas", "delibes", "rutter", "savae",
              "swingle", "agnew", "all angels", "bjork", "björk", "kate bush", "morcheeba", "goldfrapp", "johnston",
              "vanessa-mae", "mauriat", "james last", "enigma", "gregorian"]
# слова, которые встречаются как имена в библиотеке, но являются обычной лексикой промпта
НЕ_ИМЕНА = {"air", "aria", "bliss", "aurora", "dido", "austra", "ambient", "choir", "chorus", "sacred", "angel",
            "angels", "heaven", "night", "moon", "sun", "light", "dark", "love", "dream", "dreams", "soul", "spirit",
            "echo", "echoes", "voices", "strings", "orchestra", "ensemble", "trio", "quartet", "the", "and"}


def слова(s):
    """Токенайзер 3-грамм: любые буквы Юникода (Codex) — строже, чем [a-zа-яāčē…] у build_* (ловит и é/ü/ñ)."""
    return re.findall(r"[^\W\d_]+", s.casefold())


def триграммы(s):
    w = слова(s)
    return set(zip(w, w[1:], w[2:]))


def без_тегов(s):
    """Для 3-грамм берётся только спетый текст: содержимое [тегов] SUNO не поётся (build_lyrics_r001)."""
    return re.sub(r"\[[^\]]*\]", " ", s)


def имена_библиотеки(корпус=None):
    """Имена исполнителей из library_track журнала: позиция до ' - ', встречается у ≥2 треков (build_prompt_r001).
    Однословное имя, которое встречается как слово в текстах ≥2 песен корпуса (heart, trust, lips…), отбрасывается;
    остальные однословные дают только ПРЕДУПРЕЖДЕНИЕ (прецедент 15.09: «pale» в пакете batch2 — обычное слово,
    а словаря нет). Отказ — фиксированный список ИМЕНА_ФИКС и многословные имена библиотеки."""
    from collections import Counter
    счёт = Counter()
    if not ЖУРНАЛ.exists():
        return set()
    for line in open(ЖУРНАЛ, encoding="utf-8"):
        if '"library_track"' not in line:
            continue
        r = json.loads(line)
        b = os.path.basename(str(r.get("path", "")).replace("\\", "/")).lower()
        b = re.sub(r"^\s*\d{1,3}\s*[._\-)]*\s*", "", os.path.splitext(b)[0])
        части = re.split(r"\s[-–—]\s|_-_", b, maxsplit=1)
        if len(части) < 2:
            continue
        for имя in re.split(r",|&|\bfeat\.?\b|\bft\.?\b", части[0].replace("_", " ")):
            имя = re.sub(r"\s+", " ", имя).strip()
            if len(имя) >= 3:
                счёт[имя] += 1
    обычные = корпус["word_texts"] if корпус else {}
    return {и for и, c in счёт.items()
            if c >= 2 and и not in НЕ_ИМЕНА and not (" " not in и and обычные.get(и, 0) >= 2)}
    # однословные имена, прошедшие фильтр, в проверке — только ПРЕДУПРЕЖДЕНИЕ (см. проверить())


def найти(шаблоны, текст):
    return sorted({m.group(0) for p in шаблоны for m in re.finditer(p, текст, flags=re.IGNORECASE)})


def проверить(пакет, флаги, имена, корпус):
    """Возвращает список проверок [{check, ok, detail}] и сводку. Никаких выходов на диск."""
    service = пакет.get("service")
    style = пакет.get("style") or ""
    exclude = пакет.get("exclude") or ""
    lyrics = пакет.get("lyrics") or ""
    ch = []

    def c(имя, ok, detail=""):
        ch.append({"check": имя, "ok": bool(ok), "detail": detail})

    if service not in ЛИМИТ:
        c("service", False, "service обязан быть treblo, suno или acemusic, получено %r" % service)
        return ch, {}
    c("service", True, service)
    lim = ЛИМИТ[service]
    c("длина style", len(style) <= lim["style"], "%d / %d" % (len(style), lim["style"]))
    c("style не пуст", bool(style.strip()), "")
    if service == "treblo":
        # Закон №5 СУЖЕН 17.09.2026 решением Laimis (DEC_treblo_avoid_allowed_in_advanced_20260917):
        # «на Treblo EXCLUDE не использовать ТОЛЬКО в режиме формы Simple, в Advanced — можно».
        # Почему сужение законно: запрет выведен из партии Naktéa, где отрицания шли ТЕКСТОМ в общем
        # поле промпта и работали как аттракторы (словарное отравление — все дубли «3»). В форме
        # Advanced (модель v3, появилась к 17.09.2026) есть ОТДЕЛЬНОЕ структурное поле «Avoid», куда
        # кладутся теги из справочника docs/treblo_tags_v3.txt, а не свободный текст. Другой механизм —
        # прежний запрет на него не переносится. В Simple запрет остаётся в полной силе.
        форма = str(пакет.get("form") or пакет.get("форма") or "simple").strip().lower()
        c("форма Treblo объявлена", форма in ("simple", "advanced"),
          "form=%r (ожидается simple или advanced)" % форма)
        if форма == "advanced":
            c("закон №5: Avoid разрешён в форме Advanced", True,
              "form=advanced, avoid %d знаков — структурное поле тегов, не текст промпта" % len(exclude))
        else:
            c("закон №5: EXCLUDE на Treblo не используется (форма Simple)", not exclude.strip(),
              "exclude %d знаков; в Simple отрицания работают как аттракторы. "
              "Нужен Avoid — объяви form=advanced" % len(exclude))
        скобки = [s for s in "[]{}<>" if s in lyrics]
        c("POL006: в лирике Treblo нет скобок", not скобки, "символы %s" % скобки if скобки else "")
    elif service == "acemusic":
        c("acemusic: поля exclude нет — запреты в style", not exclude.strip(), "exclude %d знаков" % len(exclude))
    else:
        c("длина exclude", len(exclude) <= lim["exclude"], "%d / %d" % (len(exclude), lim["exclude"]))
    c("длина лирики", len(lyrics) <= ЛИМИТ_ЛИРИКИ, "%d / %d" % (len(lyrics), ЛИМИТ_ЛИРИКИ))

    отр = найти(ОТРИЦАНИЯ, style)
    if service == "treblo":
        c("отрицания в style (Treblo: аттрактор)", not отр, "найдено %s" % отр if отр else "")
    elif service == "acemusic":
        c("отрицания в style (acemusic: навык сервиса велит «no …» в style)", True, "найдено %s" % отр if отр else "")
    else:
        c("отрицания в style (SUNO: нежеланное — в Exclude)", not отр, "найдено %s" % отр if отр else "")
    рояль = найти(РОЯЛЬ, style)
    if рояль and флаги.get("allow_piano"):
        c("POL007: рояль в style", True, "найдено %s; РАЗРЕШЕНО: %s" % (рояль, флаги["allow_piano"]))
    else:
        c("POL007: рояль в style", not рояль, "найдено %s — нужен --allow-piano с причиной" % рояль if рояль else "")
    if флаги.get("male_forbidden"):
        м = найти(МУЖСКОЙ, style)
        c("мужской голос в style (цель: без мужского)", not м, "найдено %s" % м if м else "")
    ед = найти(ЕДИНИЦЫ_DSP, style)
    c("единицы DSP в style (сервис не парсит)", not ед, "найдено %s" % ед if ед else "")
    гул = [g for g in ГУЛ if g in style.lower()]
    c("формулировки гула в конце", not гул, "найдено %s" % гул if гул else "")
    конец = style.strip().rstrip(".").strip()
    ок_конец = any(конец.endswith(f) for f in КОНЦОВКИ)
    if not ок_конец and флаги.get("ending_free"):
        c("концовка из белого списка ANTI-HUM", True, "не из списка; РАЗРЕШЕНО: %s" % флаги["ending_free"])
    else:
        c("концовка из белого списка ANTI-HUM", ок_конец, "" if ок_конец else "конец style: …%r" % конец[-70:])
    кир_s = re.findall(r"[А-Яа-яЁё]+", style)
    c("кириллица в style", not кир_s, "найдено %s" % кир_s[:5] if кир_s else "")
    кир_l = re.findall(r"[А-Яа-яЁё]+", lyrics)
    if кир_l and флаги.get("allow_cyrillic_lyrics"):
        c("кириллица в лирике", True, "РАЗРЕШЕНО: %s" % флаги["allow_cyrillic_lyrics"])
    else:
        c("кириллица в лирике", not кир_l, "найдено %s — нужен --allow-cyrillic-lyrics" % кир_l[:5] if кир_l else "")
    текст = " ".join([style, exclude, без_тегов(lyrics)]).lower()
    есть = lambda и: re.search(r"(?<![\w])%s(?![\w])" % re.escape(и), текст)
    твёрдые = sorted({и for и in set(ИМЕНА_ФИКС) | {x for x in имена if " " in x} if есть(и)})
    c("закон №10: имён артистов нет (style, exclude, лирика)", not твёрдые, "найдено %s" % твёрдые if твёрдые else "")
    мягкие = sorted({и for и in имена if " " not in и and и not in ИМЕНА_ФИКС and есть(и)})
    if мягкие:
        # однословное имя из библиотеки может быть обычным словом (pale, heart, unit) — словаря нет, решает человек
        ch.append({"check": "ПРЕДУПРЕЖДЕНИЕ: однословные имена библиотеки (могут быть обычными словами)", "ok": True,
                   "warning": True, "detail": "найдено %s — проверить глазами" % мягкие})

    # --- авторство лирики (решение Laimis 16.09.2026: не забывать субагента-сочинителя) ---
    # Ворота кодом, а не памятью. Лирику пишет субагент по prompts/PROMPT_LIRIK_v4.md (agents/lyricist.md).
    # Пакет обязан объявить, откуда взят текст; молчание = отказ, потому что молчание и означало
    # «оркестратор написал сам» — так были сделаны два трека кампании, и оба вышли однотипными.
    автор = (пакет.get("lyrics_author") or "").strip()
    if lyrics.strip():
        вид = автор.split(":", 1)[0] if автор else ""
        if вид == "lyricist_subagent" and len(автор.split(":", 1)) == 2 and автор.split(":", 1)[1].strip():
            c("авторство лирики объявлено", True, автор)
        elif вид == "frozen_by_reference" and len(автор.split(":", 1)) == 2 and автор.split(":", 1)[1].strip():
            c("авторство лирики объявлено", True, "%s — лирика заморожена выбором референса, не переписывается" % автор)
        elif вид == "laimis" and len(автор.split(":", 1)) == 2 and автор.split(":", 1)[1].strip().startswith("DEC_"):
            # 22.11.2026: слова дал сам Laimis — только со ссылкой на его решение в журнале
            c("авторство лирики объявлено", True, "%s — слова Laimis по его решению" % автор)
        elif вид == "historical_manual" and len(автор.split(":", 1)) == 2 and автор.split(":", 1)[1].strip():
            ch.append({"check": "ПРЕДУПРЕЖДЕНИЕ: лирика написана вручную до введения роли сочинителя",
                       "ok": True, "warning": True, "detail": автор})
        else:
            c("авторство лирики объявлено", False,
              "поле lyrics_author пусто или неверно (%r). Нужно одно из: "
              "'lyricist_subagent:<id задачи или записи журнала>' — обычный путь (agents/lyricist.md); "
              "'frozen_by_reference:<id reference_selection>' — текст унаследован от выбранного референса; "
              "'historical_manual:<причина>' — только для текстов, написанных до введения роли" % автор)
    свои = триграммы(без_тегов(lyrics))
    совп = sorted(" ".join(t) for t in свои & корпус["trigrams"])
    if совп and флаги.get("slova_laimis"):
        # 22.11.2026: слова дал сам Laimis — отступление от закона №2 только по его записанному решению (id в журнале);
        # совпадения не скрываются, а считаются и пишутся в отчёт
        c("закон №2: 3-граммы лирики против корпуса = 0", True,
          "совпадений %d: %s; РАЗРЕШЕНО решением Laimis %s" % (len(совп), совп[:10], флаги["slova_laimis"]))
    else:
        c("закон №2: 3-граммы лирики против корпуса = 0", not совп, "совпадений %d: %s" % (len(совп), совп[:10]) if совп else "своих 3-грамм %d" % len(свои))
    return ch, {"style_chars": len(style), "exclude_chars": len(exclude), "lyrics_chars": len(lyrics),
                "own_trigrams": len(свои), "trigram_matches": совп}


def загрузить_корпус():
    md5 = hashlib.md5(КОРПУС.read_bytes()).hexdigest()
    if md5 != КОРПУС_MD5:
        raise RuntimeError("корпус %s изменился: md5 %s, ожидался %s — проверка невалидна" % (КОРПУС, md5, КОРПУС_MD5))
    csv.field_size_limit(10 ** 9)
    tri, rows, texts = set(), 0, 0
    from collections import Counter
    word_texts = Counter()
    with КОРПУС.open(encoding="utf-8-sig", newline="") as f:
        r = csv.DictReader(f)
        if "plain_lyrics" not in (r.fieldnames or []):
            raise RuntimeError("в корпусе нет колонки plain_lyrics")
        for row in r:
            rows += 1
            t = (row.get("plain_lyrics") or "").strip()
            if t:
                texts += 1
                tri |= триграммы(t)
                word_texts.update(set(слова(t)))
    return {"trigrams": tri, "rows": rows, "texts": texts, "md5": md5, "word_texts": word_texts}


def самотест():
    корпус = загрузить_корпус()
    имена = имена_библиотеки(корпус)
    чистый_treblo = {"service": "treblo", "lyrics": "Aveluma serani\nOmelia vare",
                     "lyrics_author": "lyricist_subagent:SELFTEST_task_id",
                     "style": "Sacred choral new age, mixed choir on open vowels, warm pads, clear final chord, short tail, clean stop."}
    чистый_suno = dict(чистый_treblo, service="suno", exclude="rap, rock")
    ветки = []

    def ждём(имя, пакет, фрагмент, флаги=None, должно_пройти=False):
        ch, _ = проверить(пакет, флаги or {}, имена, корпус)
        упали = [x for x in ch if not x["ok"]]
        if должно_пройти:
            ok = not упали
        else:
            ok = any(фрагмент.lower() in x["check"].lower() for x in упали)
        ветки.append({"ветка": имя, "сработала": ok, "упали": [x["check"] for x in упали]})

    ждём("чистый Treblo проходит", чистый_treblo, "", должно_пройти=True)
    # ворота авторства лирики (16.09.2026): молчание про автора = отказ
    ждём("лирика без объявленного автора — отказ",
         {k: v for k, v in чистый_treblo.items() if k != "lyrics_author"}, "авторство лирики")
    ждём("автор с неизвестным видом — отказ",
         dict(чистый_treblo, lyrics_author="я сам"), "авторство лирики")
    ждём("слова Laimis по решению проходят",
         dict(чистый_treblo, lyrics_author="laimis:DEC_test"), "", должно_пройти=True)
    ждём("слова Laimis без решения — отказ", dict(чистый_treblo, lyrics_author="laimis:просто так"), "авторство лирики")
    ждём("frozen_by_reference проходит",
         dict(чистый_treblo, lyrics_author="frozen_by_reference:REF_ID"), "", должно_пройти=True)
    ждём("чистый SUNO проходит", чистый_suno, "", должно_пройти=True)
    ждём("длина Treblo 998", dict(чистый_treblo, style="a" * 956 + ", clear final chord, short tail, clean stop."), "длина style")
    чистый_ace = dict(чистый_treblo, service="acemusic", style="No drums, " + чистый_treblo["style"])
    чистый_ace.pop("form", None)
    ждём("acemusic: «no …» в style проходит", чистый_ace, "", должно_пройти=True)
    ждём("acemusic: exclude — отказ", dict(чистый_ace, exclude="rap"), "поля exclude нет")
    ждём("длина SUNO exclude 1001", dict(чистый_suno, exclude="x" * 1001), "длина exclude")
    ждём("EXCLUDE на Treblo в форме Simple", dict(чистый_treblo, exclude="piano"), "закон №5")
    ждём("Avoid на Treblo в форме Advanced проходит",
         dict(чистый_treblo, exclude="piano, male vocalist, rock", form="advanced"), "", должно_пройти=True)
    ждём("форма Treblo названа мусором", dict(чистый_treblo, form="ЧТОТОНЕТО"), "форма Treblo объявлена")
    ждём("скобки в лирике Treblo", dict(чистый_treblo, lyrics="[Verse]\nAveluma"), "POL006")
    ждём("отрицание", dict(чистый_treblo, style="No drums, " + чистый_treblo["style"]), "отрицания")
    ждём("рояль", dict(чистый_treblo, style="Solo piano intro, " + чистый_treblo["style"]), "POL007")
    ждём("рояль разрешён с причиной", dict(чистый_treblo, style="Piano tucked low, " + чистый_treblo["style"]), "",
         флаги={"allow_piano": "тест"}, должно_пройти=True)
    ждём("мужской голос по цели", dict(чистый_treblo, style="Male tenor lead, " + чистый_treblo["style"]), "мужской",
         флаги={"male_forbidden": True})
    ждём("единица DSP", dict(чистый_treblo, style="Crest of 14 dB, " + чистый_treblo["style"]), "DSP")
    ждём("гул в конце", dict(чистый_treblo, style="Long reverb tail, " + чистый_treblo["style"]), "гула")
    ждём("чужая концовка", dict(чистый_treblo, style="Sacred choral new age and a long ambient outro."), "концовка")
    ждём("кириллица в style", dict(чистый_treblo, style="Хор, " + чистый_treblo["style"]), "кириллица в style")
    ждём("кириллица в лирике", dict(чистый_treblo, lyrics="Свет над водой"), "кириллица в лирике")
    ждём("имя артиста (фикс.)", dict(чистый_treblo, style="In the style of Libera, " + чистый_treblo["style"]), "имён артистов")
    lib = sorted(и for и in имена if " " in и)[:1]
    if lib:
        ждём("имя артиста (библиотека: %s)" % lib[0], dict(чистый_treblo, lyrics="Aveluma %s serani" % lib[0]), "имён артистов")
    ждём("однословное имя библиотеки — не отказ, а предупреждение", dict(чистый_treblo, style="Pale warm heart of the choir, " + чистый_treblo["style"]), "",
         должно_пройти=True)
    ждём("3-граммы корпуса", dict(чистый_treblo, lyrics="Let me sail, let me sail, let the Orinoco flow"), "3-граммы")
    ждём("3-граммы корпуса со словами Laimis по решению — проходит",
         dict(чистый_treblo, lyrics="Let me sail, let me sail, let the Orinoco flow"), "",
         флаги={"slova_laimis": "DEC_test"}, должно_пройти=True)
    ждём("теги SUNO не участвуют в 3-граммах", dict(чистый_suno, lyrics="[Verse | let me sail let me sail]\nAveluma serani"), "", должно_пройти=True)
    ждём("чужой service", dict(чистый_treblo, service="udio"), "service")
    плохо = [v for v in ветки if not v["сработала"]]
    for v in ветки:
        print("  %-44s %s" % (v["ветка"], "СРАБОТАЛА" if v["сработала"] else "МОЛЧИТ — ПЛОХО %s" % v["упали"]))
    print("самотест: %d из %d веток; корпус %d текстов, 3-грамм %d, md5 %s; имён библиотеки %d"
          % (len(ветки) - len(плохо), len(ветки), корпус["texts"], len(корпус["trigrams"]), корпус["md5"], len(имена)))
    return 0 if not плохо else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--package")
    ap.add_argument("--dir")
    ap.add_argument("--service", choices=["treblo", "suno"])
    ap.add_argument("--dsp", help="(с --dir) файл анализа с sha256 источника, например divano_dsp.json")
    ap.add_argument("--out")
    ap.add_argument("--allow-piano")
    ap.add_argument("--allow-cyrillic-lyrics")
    ap.add_argument("--male-forbidden", action="store_true")
    ap.add_argument("--ending-free")
    ap.add_argument("--slova-laimis", help="id решения в журнале: слова дал Laimis, 3-граммы считаются, но не валят (закон №2 — по его слову)")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return самотест()
    if not a.out or not (a.package or a.dir):
        ap.error("нужны --out и --package (или --dir)")
    out = Path(a.out)
    if out.exists():
        print("ОТКАЗ: %s уже существует — результаты проверок не перезаписываются" % out)
        return 2
    if a.package:
        пакет = json.loads(Path(a.package).read_text(encoding="utf-8"))
        вход = str(Path(a.package).resolve())
    else:
        prep = json.loads((Path(a.dir) / "PREPARATION.json").read_text(encoding="utf-8"))
        пакет = {"service": a.service, "style": prep.get("style"), "exclude": None, "lyrics": prep.get("lyrics"),
                 "source": prep.get("source")}
        if a.dsp:
            пакет["analysis_sha256"] = json.loads((Path(a.dir) / a.dsp).read_text(encoding="utf-8")).get("sha256")
        вход = str((Path(a.dir) / "PREPARATION.json").resolve())
    if a.service and not пакет.get("service"):
        пакет["service"] = a.service
    флаги = {"allow_piano": a.allow_piano, "allow_cyrillic_lyrics": a.allow_cyrillic_lyrics,
             "male_forbidden": a.male_forbidden, "ending_free": a.ending_free, "slova_laimis": a.slova_laimis}
    корпус = загрузить_корпус()
    ch, сводка = проверить(пакет, флаги, имена_библиотеки(корпус), корпус)
    источник = None
    if пакет.get("source"):
        p = Path(пакет["source"])
        if not p.exists() and os.name != "nt" and re.match(r"^[A-Za-z]:\\", str(пакет["source"])):
            p = Path("<путь>" + пакет["source"][0].lower() + "/" + пакет["source"][3:].replace("\\", "/"))
        if p.exists():
            sha = hashlib.sha256(p.read_bytes()).hexdigest()
            источник = {"path": пакет["source"], "sha256": sha}
            if пакет.get("analysis_sha256"):
                ch.append({"check": "sha256 источника = анализу", "ok": sha == пакет["analysis_sha256"],
                           "detail": "%s vs %s" % (sha[:12], пакет["analysis_sha256"][:12])})
        else:
            ch.append({"check": "источник существует", "ok": False, "detail": пакет["source"]})
    passed = all(x["ok"] for x in ch)
    результат = {
        "validator": VERSION,
        "checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "input": вход,
        "service": пакет.get("service"),
        **сводка,
        "corpus": {"file": "db/lyrics.csv", "md5": корпус["md5"], "rows": корпус["rows"], "texts": корпус["texts"],
                   "trigrams": len(корпус["trigrams"])},
        "flags": {k: v for k, v in флаги.items() if v},
        "source": источник,
        "checks": ch,
        "passed": passed,
        "warnings": [x["detail"] for x in ch if x.get("warning")],
        "limitations": ["0 совпадений 3-грамм — только против локального корпуса (630 текстов), не всеобщая оригинальность",
                        "прохождение ворот ничего не говорит о том, зайдёт ли трек (закон №1)",
                        "имена артистов — фиксированный список + имена библиотеки (≥2 трека); имя вне библиотеки не ловится"],
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(результат, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for x in ch:
        print("  %s %-52s %s" % ("ВНИМ" if x.get("warning") else ("OK  " if x["ok"] else "НЕТ "), x["check"], x["detail"]))
    print("итог: %s → %s" % ("ПРОЙДЕНО" if passed else "НЕ ПРОЙДЕНО", out))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
