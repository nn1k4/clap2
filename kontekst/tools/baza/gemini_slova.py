#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Что поёт ведущий голос — слова или слоги, по фразам с временем. Gemini, два прохода.

Обобщение tools/analysis/rasshifrovat_skat.py (тот — только для скэта) на любой вокальный трек
массового прохода. Нужен для заготовки YuE2: сколько фраз, где они начинаются, сколько слогов
в каждой, на каком языке поют, сколько фраз уникальны (повторяемость — на Largo главный признак).

Слова оригинала хранятся только для анализа; в генерацию идёт СВОЙ текст (закон №2).
Ловушки из памяти rasshifrovka-skata-gemini: не подсказывать ноты и число слогов; BACK не брать.

Коды выхода: 0 — готово, 3 — квота/лимит (драйвер отложит и вернётся), 2 — иная ошибка.
Ключ читается из файла и не печатается.
"""
import argparse, base64, json, os, subprocess, sys, time, urllib.request, urllib.error

PROMPT = """Это музыкальная запись. Запиши, что поёт ВЕДУЩИЙ голос, по музыкальным фразам.
Если поются настоящие слова — запиши слова на языке оригинала, как слышишь.
Если поются слоги без смысла (скэт, вокализ) — запиши слоги фонетически латиницей через дефис.
Не домысливай и не подставляй известный текст песни: только то, что реально слышно. Что не разобрать — (?).
Первые две строки ответа:
ТИП: слова | слоги | смешано | вокала нет
ЯЗЫК: <язык или «нет»>
Дальше — по строке на фразу, формат:
[мм:сс] LEAD: текст фразы
Если есть отчётливый второй голос или хор, отвечающий ведущему, — строкой [мм:сс] BACK: ...
Без пояснений."""

STATE = 'gemini_quota_state.json'

def sprosit(model, kluch, zvuk, temp, timeout=300):
    body = {"contents": [{"parts": [{"text": PROMPT},
             {"inline_data": {"mime_type": "audio/mpeg",
                              "data": base64.b64encode(open(zvuk, 'rb').read()).decode()}}]}],
            "generationConfig": {"temperature": temp}}
    req = urllib.request.Request(
        "https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent" % model,
        json.dumps(body).encode(), {"Content-Type": "application/json", "x-goog-api-key": kluch})
    d = json.load(urllib.request.urlopen(req, timeout=timeout))
    kand = d.get('candidates') or []
    if not kand: return '', d
    return ''.join(p.get('text', '') for p in kand[0].get('content', {}).get('parts', [])), d

def otmetit(kod):
    s = {}
    try: s = json.load(open(STATE))
    except Exception: pass
    s['poslednee'] = {'kod': kod, 'kogda': time.strftime('%Y-%m-%dT%H:%M:%S'), 'unix': int(time.time())}
    json.dump(s, open(STATE, 'w'), ensure_ascii=False, indent=1)

def main():
    a = argparse.ArgumentParser()
    a.add_argument('zvuk'); a.add_argument('--vyhod', required=True)
    # ротация (06.11.2026): ключи по порядку; все модели ключа дали 429/402/403 — следующий ключ.
    # Квота считается на проект Google, поэтому ключи одного проекта ничего не добавляют.
    a.add_argument('--kluch', default='GeminiApiKey.txt,GeminiApiKey3.txt,GeminiApiKey2.txt',
                   help='файлы ключей через запятую — порядок ротации')
    a.add_argument('--model', default='gemini-3.8-flash,gemini-3.7-flash,gemini-3.6-flash,gemini-3.5-flash,gemini-2.5-flash',
                   help='через запятую: основная и запасные. Запасная берётся только при 5xx '
                        '(перегрузка, 04.11.2026: 3.8-flash отвечала 503 подряд). Какая модель ответила — '
                        'пишется в MODEL.json, чтобы треки базы оставались сравнимы.')
    a.add_argument('--temp', default='0,0.5')
    g = a.parse_args()
    os.makedirs(g.vyhod, exist_ok=True)
    klyuchi = [open(f).read().strip() for f in g.kluch.split(',') if f.strip() and os.path.exists(f.strip())]
    full = os.path.join(g.vyhod, '_full_%d.mp3' % os.getpid())   # свой файл у каждого процесса
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', g.zvuk, '-vn', '-ac', '2', '-ar', '44100',
                        '-b:a', '192k', full], capture_output=True, text=True)
    if r.returncode: print('ffmpeg:', r.stderr[-300:]); return 2
    modeli = [x.strip() for x in g.model.split(',') if x.strip()]
    otvetili = {}; kody = []
    try:
        for t in g.temp.split(','):
            imya = os.path.join(g.vyhod, 'out_t%s.txt' % t)
            if os.path.exists(imya) and os.path.getsize(imya) > 20:
                print('уже есть:', imya); continue
            gotovo = False
            for nk, kluch in enumerate(klyuchi):
                kody_klyucha = []
                for model in modeli:
                    for popytka in range(1, 3):
                        try:
                            txt, d = sprosit(model, kluch, full, float(t))
                            if not txt.strip(): raise RuntimeError('пустой ответ: ' + json.dumps(d)[:200])
                            open(imya, 'w', encoding='utf-8').write(txt)
                            print('%s ключ %d t=%s: %d знаков -> %s' % (model, nk + 1, t, len(txt), imya)); otmetit(200)
                            otvetili['t' + t] = model; gotovo = True
                            break
                        except urllib.error.HTTPError as e:
                            print('  ключ %d %s попытка %d: HTTP %s' % (nk + 1, model, popytka, e.code))
                            # 429 — лимит этой модели на этом ключе: к следующей модели
                            if e.code == 429: kody.append(429); kody_klyucha.append(429); break
                            # 402/403 — у ключа нет денег/доступа: весь ключ пропустить
                            if e.code in (402, 403): kody_klyucha.append(e.code); break
                            # 404 — модель снята Google (06.11.2026: gemini-2.5-flash): к следующей модели
                            if e.code == 404: break
                            if e.code < 500: return 2
                            kody.append(e.code); time.sleep(20 * popytka)
                        except Exception as e:
                            print('  ключ %d %s попытка %d: %s' % (nk + 1, model, popytka, str(e)[:150]))
                            time.sleep(20 * popytka)
                    if gotovo or (kody_klyucha and kody_klyucha[-1] in (402, 403)): break
                if gotovo: break
            if not gotovo:
                otmetit(429 if kody and all(k == 429 for k in kody) else 503); return 3   # все модели — отложить
    finally:
        if otvetili:
            mp = os.path.join(g.vyhod, 'MODEL.json')
            prezh = {}
            try: prezh = json.load(open(mp))
            except Exception: pass
            prezh.update(otvetili); json.dump(prezh, open(mp, 'w'), ensure_ascii=False, indent=1)
        try: os.remove(full)
        except OSError: pass
    return 0

if __name__ == '__main__':
    sys.exit(main())
