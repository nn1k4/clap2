# -*- coding: utf-8 -*-
"""
Music Flamingo (NVIDIA, 8B) через публичный Gradio API демо-Space.

ТОКЕН: читается из .hf_token (B-2 15.09.2026; раньше — контейнерная копия .hf_token).
ЗАПУСК (WSL python3, нужен gradio_client): python3 flamingo.py <задание.json: {имя: путь_к_аудио}> --out <flamingo.json>
Значение НИКОГДА не печатается и не логируется — только длина при проверке.
Без токена квота ZeroGPU кончается после трёх треков.

ЛИЦЕНЗИЯ модели: NVIDIA Noncommercial. Используем как исследовательский инструмент.

ЧТО ПРОВЕРЕНО НА ЭТОЙ МОДЕЛИ (замер 2026-08-12, три трека):
  длительность — БОЛЬШЕ НЕ «точна всегда»: 16.09.2026 на записи SUNO 01_Silver_Numbers_1.wav
                 (193.57 с) модель заявила 206.37 с — ошибка +12.8 с (+6.6 %). Сверять с файлом.
  темп         — ошиблась на двух из трёх (136 против 118, 85 против 120)
  рояль        — не назвала там, где его нет; совпало с моим прибором и с ухом Laimis
  ГОЛОС        — на хоре мальчиков сказала «female soprano»; НЕ ВЕРИТЬ
  структура    — на одном треке расписала разделы до 8:30 при длительности 160 с;
                 ПРОВЕРЯТЬ арифметикой, функция проверить_структуру ниже
"""
import json, os, re, subprocess, sys, time
from gradio_client import Client, handle_file
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hf_tokeny   # несколько ключей HF с ротацией по исчерпанной квоте

# B-2 15.09.2026: входы — аргументами, выход — --out; контейнерные пути user-data, work убраны.
ТОКЕН_ФАЙЛ = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "env", ".hf_token")
# 13.11.2026 (ремонт конвейера, сбой №6): прежний бриф сам называл «layers», «reverb», «children, women or
# men», «straight tone or vibrato» — и эти слова возвращались эхом (reverb у 236 из 260, «слои» у 234).
# Новый бриф не подсказывает ответов и разрешает сказать «этого нет / не уверен».
ПРОМПТ = ("Describe this track as a production brief for recreating it. Cover: genre and "
          "subgenre; tempo in BPM; key; every instrument you actually hear, in order of "
          "prominence; whether there are any voices at all, and if so, who sings and how; "
          "how the music changes from the beginning to the end; and the sound of the recording "
          "space. Name only what you can hear. If something is absent or you are unsure, say so.")
ПРОМПТ_ДО_131126 = ("Describe this track as a production brief for recreating it. Cover: genre and "
          "subgenre; tempo in BPM; key and any modal shifts; the full instrumentation listed "
          "in order of prominence; the vocal forces — how many layers, whether the singers are "
          "children, women or men, solo or choir, straight tone or vibrato, and how the voices "
          "interact with each other; the structure section by section; and the reverb and "
          "production character. Be specific and concrete.")

def токен():
    """Первый ключ по порядку ротации (см. hf_tokeny.py). Оставлено для старых вызовов."""
    к = hf_tokeny.ключи()
    return к[0][1] if к else None


def квота_исчерпана(текст):
    """Сервис ответил, что суточная квота ZeroGPU израсходована (замер 16.09.2026:
    «You have exceeded your free ZeroGPU quota (90s requested vs. 0s left). Try again in 0:00:00»)."""
    т = текст.lower()
    return "quota" in т and (re.search(r"vs\.?\s*0s?\s*left", т) is not None
                             or re.search(r"try again in 0:00:00", т) is not None)

def фактическая_длительность(путь):
    """Длительность файла по ffprobe — единственный источник истины для сверки.
    Возвращает секунды или None, если ffprobe недоступен/не смог."""
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                            "-of", "default=nw=1:nk=1", путь], capture_output=True, text=True, timeout=60)
        return float(r.stdout.strip()) if r.returncode == 0 and r.stdout.strip() else None
    except Exception:
        return None


def проверить_структуру(текст, путь=None):
    """Две разные проверки, обе обязательные:

    1) ВНУТРЕННЯЯ — тайминги разделов длиннее заявленной длительности.
       Так поймана выдумка на «Libera style»: разбор до 8:30 при длительности 160 с.
    2) ВНЕШНЯЯ — заявленная длительность против ФАКТИЧЕСКОЙ (ffprobe).
       Добавлена 17.09.2026: `nvidia/audio-flamingo-next` заявил «duration of the piece
       is 81.25 seconds» при реальных 228.53 с (ошибка −64 %), а старая проверка вернула
       «таймингов нет» и пропустила это — она сверяла заявленное только само с собой.
       Ровно закон №13: сверка по тому же полю, по которому шло сопоставление,
       не проверяет ничего. Второй источник обязателен."""
    дл = re.findall(r"duration of the piece is ([\d.]+)", текст)
    факт = фактическая_длительность(путь) if путь else None
    итог = {"длительность_заявлена": None, "длительность_факт_с": round(факт, 2) if факт else None}
    if not дл:
        итог["вердикт"] = "длительность не заявлена"
        return итог
    L = float(дл[0]); итог["длительность_заявлена"] = L
    if факт:
        ошибка = (L - факт) / факт * 100.0
        итог["ошибка_длительности_проц"] = round(ошибка, 1)
        итог["длительность_вердикт"] = ("ДЛИТЕЛЬНОСТЬ ВЫДУМАНА" if abs(ошибка) > 10.0
                                        else "длительность правдоподобна")
    метки = [int(a) * 60 + int(b) for a, b in re.findall(r"(\d+):(\d\d)", текст)]
    if not метки:
        итог["вердикт"] = "таймингов нет"
        return итог
    м = max(метки); итог["самая_поздняя_метка"] = м
    итог["вердикт"] = "ТАЙМИНГИ ВЫДУМАНЫ" if м > L * 1.15 else "тайминги правдоподобны"
    return итог

def описать_ключом(клиент, путь, промпт=ПРОМПТ, попыток=2):
    """Одна попытка одним ключом. Возвращает (ответ, причина):
    причина — None при успехе, 'квота' при исчерпанной суточной квоте, иначе текст ошибки."""
    for i in range(попыток):
        try:
            return клиент.predict(audio_path=handle_file(путь), youtube_url="",
                                  prompt_text=промпт, api_name="/infer"), None
        except Exception as e:
            с = str(e)
            if квота_исчерпана(с):
                # Замер 16.09.2026: при исчерпанной СУТОЧНОЙ квоте HF отдаёт
                # «(90s requested vs. 0s left). Try again in 0:00:00» — время в сообщении пустое,
                # и прежний код ждал по 5 с трижды, после чего тихо возвращал None («описаний: 0»)
                # НЕ НАЗЫВАЯ причину. Теперь это явный сигнал переключить ключ.
                return None, "квота"
            if "quota" in с.lower():
                m = re.search(r"Try again in (\d+):(\d+):(\d+)", с)
                пауза = (int(m.group(1)) * 3600 + int(m.group(2)) * 60 + int(m.group(3))) if m else 120
                if пауза <= 0 or пауза > 900:      # ждать больше 15 минут смысла нет — берём другой ключ
                    return None, "квота"
                print("   очередь GPU, жду %d с" % (пауза + 5), flush=True)
                time.sleep(пауза + 5)
                continue
            return None, с[:200]
    return None, "исчерпаны попытки"


SPACE_ПО_УМОЛЧАНИЮ = "nvidia/music-flamingo"
# 17.09.2026 (просьба Laimis, трек №5): у NVIDIA есть вторая, более новая модель —
# Space «nvidia/audio-flamingo-next». Сигнатура Gradio API у неё ТА ЖЕ (/infer:
# audio_path, youtube_url, prompt_text → model_response; проверено view_api 17.09),
# поэтому она подключается параметром --space, а не копией скрипта: один код — одни
# числа (Л9), и два описания одного файла сравнимы между собой. Какая из двух моделей
# полезнее — показывает сверка с приборами, а не вера в «более новая».


def описать(путь, промпт=ПРОМПТ, space=SPACE_ПО_УМОЛЧАНИЮ):
    """Перебор ключей HF по ротации (hf_tokeny): первый рабочий пишет ответ,
    исчерпавшийся помечается в env/hf_quota_state.json и уступает следующему."""
    к = hf_tokeny.ключи()
    if not к:
        print("   КЛЮЧЕЙ HF НЕТ — положить ключ в env/.hf_token (см. hf_tokeny.py)", flush=True)
        return None
    for метка, значение in к:
        print("   ключ %s (длина %d)" % (метка, len(значение)), flush=True)   # значение не печатаем (закон №11)
        try:
            клиент = Client(space, token=значение)
        except Exception as e:
            print("   ключ %s: клиент не создан — %s" % (метка, str(e)[:120]), flush=True)
            continue
        ответ, причина = описать_ключом(клиент, путь, промпт)
        if ответ is not None:
            hf_tokeny.отметить_успех(метка)
            return ответ
        if причина == "квота":
            hf_tokeny.отметить_исчерпан(метка)
            print("   ключ %s: суточная квота ZeroGPU исчерпана → пробую следующий" % метка, flush=True)
            continue
        print("   ключ %s: ОШИБКА %s" % (метка, причина), flush=True)
        return None
    print("   ВСЕ КЛЮЧИ ИСЧЕРПАНЫ (%d шт.) — ждать восстановления квоты или добавить ещё аккаунт: "
          "env/.hf_token%d" % (len(к), len(к) + 1), flush=True)
    return None


ОБЕ_МОДЕЛИ = ["nvidia/music-flamingo", "nvidia/audio-flamingo-next"]
# `--space обе` — исполнение решения Laimis 17.09.2026
# (DEC_flamingo_two_models_always_compare_20260917): трек проверяется обеими моделями всегда,
# и описания обязаны быть сравнимы. Поэтому один код и ОДИН промпт (Л9): разный промпт
# в двух прогонах — это уже не сравнение моделей, а сравнение вопросов.


def прогон(задание, вых, space):
    """Один Space по всему заданию. Возвращает {имя: {текст, проверка}}; файл дописывается по ходу."""
    print("модель (Space):", space, flush=True)
    out = json.load(open(вых, encoding="utf-8")) if os.path.exists(вых) else {}
    проверки = {}
    for имя, п in задание.items():
        if имя in out:
            проверки[имя] = проверить_структуру(out[имя], п)
            continue
        if not os.path.exists(п):
            print("нет файла:", п, flush=True); continue
        print(">>>", имя, flush=True); t0 = time.time()
        # Промпт передаётся ЯВНО и читается в момент вызова. Раньше здесь стояло описать(п, space=space),
        # и функция брала свой аргумент по умолчанию — текст ПРОМПТА, запомненный при определении функции.
        # --vopros переприсваивал глобальный ПРОМПТ уже после этого, и С 01.11.2026 КАЖДЫЙ «свой вопрос»
        # уходил стандартным брифом. Найдено 04.11.2026: ответы на вопросы совпали со стандартными слово в слово.
        r = описать(п, промпт=ПРОМПТ, space=space)
        if r is None: continue
        out[имя] = r
        пр = проверить_структуру(r, п); проверки[имя] = пр
        print("   %.0f с, %d знаков | %s | %s" % (time.time() - t0, len(r), пр["вердикт"],
                                                  пр.get("длительность_вердикт", "длительность не заявлена")), flush=True)
        json.dump(out, open(вых, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return out, проверки


if __name__ == "__main__":
    if len(sys.argv) < 4 or sys.argv[2] != "--out":
        sys.exit("запуск: flamingo.py <задание.json> --out <flamingo.json> [--space <owner/space>|обе]\n"
                 "  задание — {имя: путь к аудио}\n"
                 "  --space  — какая модель: nvidia/music-flamingo (по умолчанию) | nvidia/audio-flamingo-next\n"
                 "             | обе — прогнать ОБЕ одним промптом (правило конвейера с 17.09.2026).\n"
                 "             При «обе» имя файла --out получает суффикс модели, плюс пишется <out>_SVERKA.json")
    space = SPACE_ПО_УМОЛЧАНИЮ
    if "--space" in sys.argv:
        space = sys.argv[sys.argv.index("--space") + 1]
    # --vopros "<текст>": свой вопрос вместо ПРОМПТА по умолчанию (добавлено 01.11.2026).
    # Зачем: ПРОМПТ — общий производственный бриф; когда приборы уже всё измерили, нужны
    # ТОЧЕЧНЫЕ вопросы про то, чего приборы не берут (кто поёт низ, свинг, дыхание, зал).
    # Обе модели получают ОДИН И ТОТ ЖЕ текст (Л9), иначе сравнение нечестно.
    if "--vopros" in sys.argv:
        ПРОМПТ = sys.argv[sys.argv.index("--vopros") + 1]
    print("ключи HF:")
    for s in hf_tokeny.сводка():
        print("  ", s)
    задание = json.load(open(sys.argv[1], encoding="utf-8"))
    вых = sys.argv[3]

    if space in ("обе", "both"):
        корень, расш = os.path.splitext(вых)
        сводка = {"правило": "DEC_flamingo_two_models_always_compare_20260917 — обе модели, один промпт (Л9)",
                  "промпт": ПРОМПТ, "модели": {}}
        for m in ОБЕ_МОДЕЛИ:
            ф = "%s_%s%s" % (корень, m.split("/")[-1].replace("-", "_"), расш)
            o, пр = прогон(задание, ф, m)
            сводка["модели"][m] = {"файл": ф, "описаний": len(o),
                                   "проверка_длительности": пр}
        сводка["НАПОМИНАНИЕ"] = ("сверка двух описаний между собой и С ПРИБОРАМИ обязательна "
                                 "(SRAVNENIE_MODELEY.md). Согласие двух моделей между собой вторым "
                                 "источником НЕ является — закон №7: 17.09.2026 обе одинаково назвали "
                                 "бас «поддерживающим», когда он нёс 50–52 % энергии трека")
        json.dump(сводка, open(корень + "_SVERKA" + расш, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("сводка:", корень + "_SVERKA" + расш)
        sys.exit(0)

    out, _ = прогон(задание, вых, space)
    print("готово, описаний:", len(out))
