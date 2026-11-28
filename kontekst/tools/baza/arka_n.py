#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Арка громкости и движение фактуры по первым N трекам SPISOK (10.11.2026).

    python3 tools/baza/arka_n.py --n 260      # → baza/ANALIZ_260_arka.json

Из исходного файла (put_wsl из SPISOK, ffmpeg → 8 кГц моно) — громкость по времени:
  RMS по 0.5 с → дБ → сглаживание 3 с; тишина (ниже −50 дБ от пика) не считается.
  dinamika_dB    — p95 − p5 сглаженной громкости (размах внутри трека);
  profil_10      — 10 равных частей трека: медиана громкости части минус громчайшая часть (дБ, ≤ 0);
  tihij_start_dB — первая десятая минус громчайшая (насколько начало тише пика);
  rost_dB        — громчайшая часть минус первая (рост от начала к пику, = −tihij_start_dB);
  pik_dolya      — где громчайшая часть (0 — начало, 1 — конец);
  kontrast_dB    — размах между частями (max − min из 10).
Из full_analysis.json (уже посчитано прибором): атаки в минуту стемов other и drums (движение фактуры
и ударных), dynamic_complexity Essentia, разделы allin1 (длина вступления, число и разнообразие разделов).
Чего здесь нет: движения фактуры ПО ВРЕМЕНИ (стемы удалены после прогона) — только среднее по треку.
Пишет только baza/ANALIZ_<N>_arka.json. Закон №1: описание, не предсказание.
"""
import json, os, subprocess, sys
import numpy as np

BAZA = 'baza'
NN = int(sys.argv[sys.argv.index('--n') + 1]) if '--n' in sys.argv else 260
SR = 8000


def j(p):
    try: return json.load(open(p, encoding='utf-8'))
    except Exception: return None

def gromkost(put):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', put, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                       capture_output=True)
    x = np.frombuffer(r.stdout, dtype=np.float32)
    if len(x) < SR * 20: return None
    h = SR // 2; n = len(x) // h
    rms = np.sqrt(np.mean(x[:n * h].reshape(n, h) ** 2, axis=1) + 1e-12)
    db = 20 * np.log10(rms); db -= db.max()
    sm = np.convolve(db, np.ones(6) / 6, mode='same')        # 3 с
    zvuk = sm > -50
    if zvuk.sum() < 20: return None
    i0, i1 = np.where(zvuk)[0][[0, -1]]
    s = sm[i0:i1 + 1]
    chasti = np.array_split(s, 10)
    pr = np.array([float(np.median(c)) for c in chasti]); pr -= pr.max()
    return {'dinamika_dB': round(float(np.percentile(s[s > -50], 95) - np.percentile(s[s > -50], 5)), 2),
            'profil_10': [round(float(v), 2) for v in pr],
            'tihij_start_dB': round(float(pr[0]), 2), 'rost_dB': round(float(-pr[0]), 2),
            'pik_dolya': round((int(np.argmax(pr)) + 0.5) / 10, 2),
            'kontrast_dB': round(float(pr.max() - pr.min()), 2),
            'dlina_zvuka_s': round(len(s) / 2, 1)}

def iz_full(d):
    fa = (j(os.path.join(d, 'full_analysis.json')) or {}).get('trek.wav') or {}
    st = fa.get('стемы') or {}
    out = {'ataki_other_v_min': (st.get('4stem_other') or {}).get('атак_в_мин'),
           'ataki_drums_v_min': (st.get('4stem_drums') or {}).get('атак_в_мин'),
           'ataki_bass_v_min': (st.get('4stem_bass') or {}).get('атак_в_мин'),
           'dynamic_complexity_dB': ((fa.get('тональность_5_профилей') or {}).get('dsp_essentia') or {}).get('dynamic_complexity_dB')}
    seg = (fa.get('структура_allin1') or {}).get('segments') or []
    seg = [x for x in seg if x.get('label') not in ('start', 'end')]
    if seg:
        out['intro_allin1_s'] = round(seg[0]['end'] - seg[0]['start'], 1) if seg[0]['label'] == 'intro' else 0.0
        out['segmentov_allin1'] = len(seg)
        out['razdelov_raznyh_allin1'] = len({x['label'] for x in seg})
    return out


def main():
    sp = (j(os.path.join(BAZA, 'SPISOK.json')) or [])[:NN]
    out = {}
    for i, z in enumerate(sp):
        d = os.path.join(BAZA, z['papka'])
        r = iz_full(d)
        put = z.get('put_wsl')
        if put and os.path.exists(put):
            g = gromkost(put)
            if g: r.update(g)
        out[z['papka']] = r
        if i % 20 == 0: print(i, z['papka'], flush=True)
    json.dump({'n': len(out), 'metod': __doc__.strip(), 'treki': out},
              open(os.path.join(BAZA, 'ANALIZ_%d_arka.json' % NN), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('готово', len(out))


if __name__ == '__main__':
    main()
