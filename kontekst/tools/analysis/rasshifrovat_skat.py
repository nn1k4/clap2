#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Расшифровать скэт-слоги ведущего голоса через Gemini API.

Способ Laimis (01.11.2026, Largo BWV 1056): звук целиком, без разделения на дорожки и без
замедления, двумя моделями при temperature 0, затем ручное сведение. Flash даёт слоги,
Pro — более дробное деление на фразы.

Три ловушки, проверенные дорого:
 1. НЕ подсказывать рисунок нот или число слогов — модель выдаст подгонку, а не слух.
 2. Строки BACK не использовать: сопровождение модели не расшифровывают.
 3. Не сверять слоги с числом нот в такте: границы тактов модель определяет неточно.

Ключ читается из файла и никогда не печатается.
"""
import argparse, base64, json, os, sys, time, urllib.request, urllib.error

PROMPT = """Это запись вокального ансамбля, поющего без слов: только слоги (скэт). Настоящих слов здесь нет. Запиши фонетически, латиницей, именно те слоги, что реально слышны, со всеми согласными и гласными, не придумывай осмысленных слов и не подгоняй под привычные шаблоны. Ведущий голос (мелодия) и аккомпанирующие голоса (бас, средние голоса) запиши отдельно.
Формат — только строки вида:
[мм:сс] LEAD: слоги через дефис
[мм:сс] BACK: слоги через дефис
Новая строка на каждую музыкальную фразу. Что не разобрать — (?), пропущенное не домысливай. Без пояснений."""

def podgotovit(ishodnik, vyhod):
    """ffmpeg: снять обложку, привести к 44.1 кГц стерео 192k."""
    import subprocess
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', ishodnik, '-vn',
                        '-ac', '2', '-ar', '44100', '-b:a', '192k', vyhod],
                       capture_output=True, text=True)
    if r.returncode: sys.exit('ffmpeg: ' + r.stderr[-400:])
    return vyhod

def sprosit(model, kluch, zvuk, temp=0.0, timeout=280):
    body = {"contents": [{"parts": [
                {"text": PROMPT},
                {"inline_data": {"mime_type": "audio/mpeg",
                                 "data": base64.b64encode(open(zvuk, 'rb').read()).decode()}}]}],
            "generationConfig": {"temperature": temp}}
    req = urllib.request.Request(
        "https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent" % model,
        json.dumps(body).encode(),
        {"Content-Type": "application/json", "x-goog-api-key": kluch})
    d = json.load(urllib.request.urlopen(req, timeout=timeout))
    kand = d.get('candidates') or []
    if not kand: return '', d.get('usageMetadata', {}).get('totalTokenCount', 0)
    text = ''.join(p.get('text', '') for p in kand[0].get('content', {}).get('parts', []))
    return text, d.get('usageMetadata', {}).get('totalTokenCount', 0)

def tolko_lead(text):
    out = []
    for l in text.splitlines():
        l = l.strip()
        if 'LEAD' not in l.upper(): continue
        if ']' in l: vremya = l.split(']')[0].strip('[ ')
        else: vremya = ''
        slogi = l.split(':', 2)[-1].strip() if l.upper().count('LEAD') else ''
        if 'LEAD' in l.upper():
            slogi = l.upper().split('LEAD')[1].lstrip(': ').strip()
            slogi = l[l.upper().index('LEAD') + 4:].lstrip(': ').strip()
        if slogi: out.append('%s|%s' % (vremya.replace(' ', ''), slogi))
    return out

def main():
    a = argparse.ArgumentParser()
    a.add_argument('zvuk', help='исходный аудиофайл')
    a.add_argument('--kluch', default='GeminiApiKey.txt')
    a.add_argument('--modeli', default='gemini-3.8-flash',
                   help='через запятую; на бесплатном ключе работает только flash')
    a.add_argument('--temp', default='0', help='через запятую, напр. 0,0.5 — два прохода')
    a.add_argument('--vyhod', required=True, help='каталог для выдач')
    a.add_argument('--popytok', type=int, default=3)
    g = a.parse_args()
    os.makedirs(g.vyhod, exist_ok=True)
    kluch = open(g.kluch).read().strip()
    full = podgotovit(g.zvuk, os.path.join(g.vyhod, 'full.mp3'))
    print('звук подготовлен: %s (%.1f МБ)' % (full, os.path.getsize(full) / 1e6))
    for model in g.modeli.split(','):
        for t in g.temp.split(','):
            imya = os.path.join(g.vyhod, 'out_%s_t%s.txt' % (model.replace('.', '').replace('-', ''), t))
            for popytka in range(1, g.popytok + 1):
                try:
                    txt, tok = sprosit(model.strip(), kluch, full, float(t))
                    if not txt.strip(): raise RuntimeError('пустой ответ')
                    open(imya, 'w', encoding='utf-8').write(txt)
                    lead = tolko_lead(txt)
                    open(imya.replace('.txt', '_lead.txt'), 'w', encoding='utf-8').write('\n'.join(lead) + '\n')
                    print('%s t=%s: %d символов, %s токенов, строк LEAD %d -> %s'
                          % (model, t, len(txt), tok, len(lead), imya))
                    break
                except Exception as e:
                    kod = getattr(e, 'code', '')
                    print('  попытка %d: %s %s' % (popytka, kod, str(e)[:120]))
                    if popytka < g.popytok: time.sleep(20 * popytka)

if __name__ == '__main__':
    main()
