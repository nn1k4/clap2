#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MuScriptor через бесплатное демо Kyutai (https://muscriptor.kyutai.org/) вместо локального CPU.

    python3 tools/baza/muscriptor_web.py ВХОД.(wav|mp3|flac) ВЫХОД.mid [--instr voice ...] [--zhdat-s 3600]

Протокол (разобран по JS сайта 04.11.2026): POST /transcribe, multipart: file (+ instruments, по одному полю
на инструмент — подсказка модели). Ответ — поток SSE «data: {json}»: start/end (ноты), progress,
transcription_complete {data: base64 MIDI, beat_grid}. 503 — сервер занят: ждать 5 с и повторить (как сайт).
Коды выхода: 0 — готово; 3 — сервер не принял за --zhdat-s (отложить, как квоту); 1 — ошибка.
Вежливость: один запрос за раз, свой X-Client-Id на процесс. Аудио сервер не хранит (FAQ сайта).
"""
import argparse, base64, json, os, sys, time, uuid
import requests

URL = 'https://muscriptor.kyutai.org'

def transkribirovat(vhod, vyhod, instr=(), zhdat_s=3600, log=print):
    cid = 'clap2-' + uuid.uuid4().hex[:12]
    t0 = time.time(); popytka = 0
    while True:
        popytka += 1
        with open(vhod, 'rb') as f:
            data = [('instruments', i) for i in instr]
            try:
                r = requests.post(URL + '/transcribe', files={'file': (os.path.basename(vhod), f)}, data=data,
                                  headers={'X-Client-Id': cid}, stream=True, timeout=(60, 900))
            except requests.RequestException as e:
                log('сеть: %s' % e); r = None
            if r is not None and r.status_code == 200:
                break
            if r is not None and r.status_code not in (503, 502, 504, 429):
                try: det = r.json().get('detail')
                except Exception: det = r.text[:300]
                raise RuntimeError('сервер %s: %s' % (r.status_code, det))
        if time.time() - t0 > zhdat_s:
            return None
        if popytka % 12 == 1: log('сервер занят (%s), жду…' % (r.status_code if r is not None else 'сеть'))
        time.sleep(5 if r is not None and r.status_code == 503 else 30)
    log('принят через %.0f с' % (time.time() - t0)); t1 = time.time()
    not_ = 0; posl = 0; buf = ''
    for kusok in r.iter_content(chunk_size=None, decode_unicode=True):
        buf += kusok
        while '\n\n' in buf:
            blok, buf = buf.split('\n\n', 1)
            for s in blok.split('\n'):
                if not s.startswith('data: '): continue
                e = json.loads(s[6:])
                tip = e.get('type')
                if tip == 'start': not_ += 1
                elif tip == 'progress' and time.time() - posl > 60:
                    posl = time.time(); log('  %s/%s' % (e.get('completed'), e.get('total')))
                elif tip == 'transcription_complete':
                    open(vyhod, 'wb').write(base64.b64decode(e['data']))
                    meta = {'istochnik': URL, 'not': not_, 'beat_grid': e.get('beat_grid'),
                            'instruments_podskazka': list(instr), 'sek_ozhidanie': round(t1 - t0, 1),
                            'sek_transkripciya': round(time.time() - t1, 1)}
                    json.dump(meta, open(vyhod + '.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
                    return meta
                elif tip in ('error',):
                    raise RuntimeError('сервер: %s' % e)
    raise RuntimeError('поток кончился без transcription_complete (нот %d)' % not_)

if __name__ == '__main__':
    a = argparse.ArgumentParser()
    a.add_argument('vhod'); a.add_argument('vyhod')
    a.add_argument('--instr', nargs='*', default=[]); a.add_argument('--zhdat-s', type=float, default=3600)
    g = a.parse_args()
    try:
        m = transkribirovat(g.vhod, g.vyhod, g.instr, g.zhdat_s)
    except Exception as e:
        print('ОШИБКА:', e); sys.exit(1)
    if m is None: print('сервер не принял — отложить'); sys.exit(3)
    print('готово:', json.dumps(m, ensure_ascii=False))
