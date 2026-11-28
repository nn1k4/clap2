#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Компактная выгрузка (≤ 30 МБ в zip) из полной baza_260.sqlite.

Состав папки kompakt/:
  kartochki_260_kompakt.jsonl — карточка на трек: метаданные и теги исходного файла, ВСЕ скалярные признаки всех приборов
      (как в priznaki), кривые (длинные числовые ряды) прорежены до ≤ 1 значения на 2 с, ноты только вокальной мелодии
      (SheetSage2 melody_vocal, MuScriptor vokal_large, найденная партитура), слова, ABC, описание по частям, тексты
      Gemini/Flamingo, полные тексты промптов трека, замечания Laimis, записи журнала по треку;
  zhurnal_obshchij.jsonl — записи журнала, не привязанные к трекам; dublikaty.json; pokrytie.tsv;
  kontekst/… — все документы контекста (отчёты, заметки, TASTE, код приборов, промпты и партитуры островов, память);
  prompty_bez_treka.jsonl — материалы запусков, не привязанные к одному треку (эксперименты, пилоты).
Запуск: python3 sobrat_kompakt.py <baza_260.sqlite> <папка_выгрузки>
"""
import json, math, os, re, sqlite3, sys, zipfile, collections
import numpy as np

DB, OUT = sys.argv[1], sys.argv[2]
K = os.path.join(OUT, 'kompakt')
os.makedirs(os.path.join(K, 'kontekst'), exist_ok=True)
con = sqlite3.connect(DB)
jd = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))
CUT = 30000          # предел длины одного текста промпта/материала в компактной версии
SKIP_CURVE = re.compile(r'^(sheetsage2/(events|playback|tokens|result)|yue2/|pilot/razdel|_tmp/|\.shagi/|partitura/)')


def thin(vals, n):
    a = np.array([np.nan if v is None else v for v in vals], dtype=float)
    if len(a) <= n:
        return [None if not np.isfinite(x) else round(float(x), 3) for x in a]
    edges = np.linspace(0, len(a), n + 1).astype(int)
    out = []
    for s, e in zip(edges[:-1], edges[1:]):
        seg = a[s:max(e, s + 1)]
        seg = seg[np.isfinite(seg)]
        out.append(round(float(seg.mean()), 3) if seg.size else None)
    return out


def curves_from(o, prefix, out, n):
    if isinstance(o, dict):
        for k, v in o.items():
            curves_from(v, (prefix + '.' if prefix else '') + str(k), out, n)
    elif isinstance(o, list):
        if len(o) > 40 and all((isinstance(x, (int, float)) and not isinstance(x, bool)) or x is None for x in o[:500]):
            out[prefix] = {'dlina_iskhodnaya': len(o), 'znacheniya': thin(o, n)}
        elif len(o) > 40 and all(isinstance(x, dict) for x in o[:50]):
            # список окон-словарей → столбцы
            keys = [k for k, v in o[0].items() if isinstance(v, (int, float)) and not isinstance(v, bool)]
            for k in keys[:30]:
                col = [x.get(k) if isinstance(x.get(k), (int, float)) else None for x in o]
                out[prefix + '[*].' + k] = {'dlina_iskhodnaya': len(o), 'znacheniya': thin(col, n)}
        elif len(o) <= 40:
            for i, v in enumerate(o):
                if isinstance(v, (dict, list)):
                    curves_from(v, '%s[%d]' % (prefix, i), out, n)


mel_src = {}
for tid, v in con.execute("SELECT track_id, val_text FROM priznaki WHERE kluch='mel_istochnik' AND instrument LIKE 'otchet:%features_melodiya%'"):
    mel_src[tid] = v
cards = open(os.path.join(K, 'kartochki_260_kompakt.jsonl'), 'w', encoding='utf-8')
full_cards = {json.loads(l)['id']: json.loads(l) for l in open(os.path.join(OUT, 'kartochki_260.jsonl'), encoding='utf-8')}
for tid, dlit in con.execute('SELECT id, dlit_s FROM treki').fetchall():
    c = full_cards[tid]
    n = max(10, int(math.ceil((dlit or 240) / 2)))
    # все скалярные признаки (без пропуска)
    grp = collections.OrderedDict()
    for inst, fajl, k, vn, vt in con.execute('SELECT instrument, fajl, kluch, val_num, val_text FROM priznaki WHERE track_id=? ORDER BY rowid', (tid,)):
        g = grp.setdefault(inst, collections.OrderedDict())
        key = (fajl + ':' if fajl and '/' in fajl and not inst.startswith(('otchet', 'db/', 'zhurnal')) else '') + k
        v = vn if vn is not None else vt
        if isinstance(v, str) and len(v) > 800:
            v = v[:800] + '…'
        g[key] = v
    c['priznaki_po_priboram'] = grp
    # кривые
    krivye = {}
    for imya, tip, content in con.execute("SELECT imya, tip, content FROM fajly WHERE track_id=? AND tip IN ('json','npz')", (tid,)):
        if SKIP_CURVE.match(imya) or not content:
            continue
        try:
            o = json.loads(content)
        except Exception:
            continue
        out = {}
        if tip == 'npz':
            for name, ent in (o.get('massivy') or {}).items():
                z = ent.get('znacheniya')
                if isinstance(z, list) and z and not isinstance(z[0], list) and len(z) > 40:
                    out[name] = {'forma_iskhodnaya': ent.get('forma'), 'znacheniya': thin(z, n)}
                elif isinstance(z, list) and z and isinstance(z[0], list):
                    out[name] = {'forma_iskhodnaya': ent.get('forma'), 'zamechanie': 'двумерный массив — в компактной версии только сводка (mediana/min/max в признаках)'}
        else:
            curves_from(o, '', out, n)
        if out:
            krivye[imya] = out
    c['krivye_1_na_2s'] = krivye
    # ноты вокальной мелодии
    want = ['sheetsage2/melody_vocal.mid', 'muscriptor/vokal_large.mid']
    if mel_src.get(tid) and mel_src[tid].startswith('partitura/'):
        want.append(mel_src[tid])
    want += [r[0] for r in con.execute("SELECT DISTINCT fajl FROM noty WHERE track_id=? AND instrument='partitura' AND (fajl LIKE '%musescore%' OR fajl LIKE '%.mxl')", (tid,))]
    noty = {}
    for f in dict.fromkeys(want):
        rows = con.execute('SELECT part, onset_s, dur_s, pitch FROM noty WHERE track_id=? AND fajl=? AND is_drum=0 ORDER BY part, onset_s', (tid, f)).fetchall()
        if not rows:
            continue
        parts = collections.OrderedDict()
        for p, o_, d, pt in rows[:6000]:
            parts.setdefault(p, []).append('%.2f:%.2f:%d' % (o_, d, pt))
        noty[f] = {'format': 'начало_с:длительность_с:высота_MIDI', 'not': len(rows),
                   'partii': {str(p): ' '.join(v) for p, v in parts.items()}}
    c['noty_vokalnoj_melodii'] = noty
    # полные тексты промптов трека
    c['prompty_i_materialy'] = [{'papka': a, 'fajl': b, 'servis': s, 'vid': v,
                                 'text': (t or '')[:CUT] + ('…[сокращено]' if t and len(t) > CUT else '')}
                                for a, b, s, v, t in con.execute('SELECT papka_zapuska, fajl, servis, vid, content FROM prompty WHERE track_id=?', (tid,))
                                if not b.lower().endswith(('.log', '.html', '.js'))]
    c['zamechaniya_laimis'] = [{'istochnik': a, 'data': b, 'vid': v, 'text': t} for a, b, v, t in con.execute(
        'SELECT istochnik, data, vid, text FROM zamechaniya_laimis WHERE track_id=?', (tid,))]
    c['zhurnal'] = [json.loads(j) for (j,) in con.execute(
        'SELECT z.json FROM zhurnal z JOIN zhurnal_treki zt ON zt.zhurnal_id=z.id WHERE zt.track_id=?', (tid,))]
    c['slova'] = [{'istochnik': a, 'fajl': b, 'text': t} for a, b, t in con.execute('SELECT istochnik, fajl, text FROM slova WHERE track_id=?', (tid,))]
    c.pop('fajly_v_baze', None)
    c['fajly_v_polnoj_baze'] = [r[0] for r in con.execute('SELECT imya FROM fajly WHERE track_id=?', (tid,))]
    cards.write(jd(c) + '\n')
cards.close()

with open(os.path.join(K, 'zhurnal_obshchij.jsonl'), 'w', encoding='utf-8') as f:
    for (j,) in con.execute('SELECT json FROM zhurnal WHERE id NOT IN (SELECT zhurnal_id FROM zhurnal_treki)'):
        f.write(j + '\n')
with open(os.path.join(K, 'prompty_bez_treka.jsonl'), 'w', encoding='utf-8') as f:
    for a, b, s, v, t in con.execute('SELECT papka_zapuska, fajl, servis, vid, content FROM prompty WHERE track_id IS NULL'):
        if b.lower().endswith(('.log', '.html', '.js')):
            continue
        f.write(jd({'papka': a, 'fajl': b, 'servis': s, 'vid': v, 'text': (t or '')[:CUT]}) + '\n')
cols = [d[1] for d in con.execute('PRAGMA table_info(dublikaty)')]
json.dump([dict(zip(cols, r)) for r in con.execute('SELECT * FROM dublikaty')], open(os.path.join(K, 'dublikaty.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
seen = set()
for razdel, fajl, content in con.execute('SELECT razdel, fajl, content FROM kontekst'):
    rel = re.sub(r'[<>:"|?*]', '_', fajl).lstrip('/')
    if rel in seen:
        continue
    seen.add(rel)
    p = os.path.join(K, 'kontekst', rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        f.write(content or '')
print('готово')
