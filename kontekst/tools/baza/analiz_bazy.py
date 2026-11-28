#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Анализ собранной базы: что отличает любимое, мелодический словарь, гармония, форма, голос,
острова вкуса, надёжность приборов. Читает baza/*/SVODKA.json + лёгкий слой библиотеки (журнал).

    python3 tools/baza/analiz_bazy.py --out ANALIZ.json

Закон №1: всё это описывает то, что УЖЕ нравится. Слова «понравится» по этим числам — запрещены.
"""
import argparse, collections, glob, json, math, os, re, statistics as S

KOREN = 'clap2'
BAZA = os.path.join(KOREN, 'baza')
PC = {'C': 0, 'C#': 1, 'Db': 1, 'D': 2, 'D#': 3, 'Eb': 3, 'E': 4, 'F': 5, 'F#': 6, 'Gb': 6, 'G': 7,
      'G#': 8, 'Ab': 8, 'A': 9, 'A#': 10, 'Bb': 10, 'B': 11,
      # энгармонизмы, которые SheetSage2 пишет в тональностях с многими знаками (06.11.2026: 'Fb')
      'Fb': 4, 'E#': 5, 'Cb': 11, 'B#': 0}
STUPEN = ['I', 'bII', 'II', 'bIII', 'III', 'IV', '#IV', 'V', 'bVI', 'VI', 'bVII', 'VII']


def j(p):
    try: return json.load(open(p, encoding='utf-8'))
    except Exception: return None

def med(x):
    x = [v for v in x if isinstance(v, (int, float))]
    return round(S.median(x), 3) if x else None


# ───── 1. лёгкий слой по всей библиотеке: любимое против остального ─────
def lyogkij_sloj():
    lib = {}
    for l in open(os.path.join(KOREN, 'db', 'favorites_master.jsonl'), encoding='utf-8'):
        d = json.loads(l)
        if d.get('type') == 'library_track' and not str(d.get('dup_status', '')).startswith('ДУБЛЬ'):
            lib[d['rank']] = d
    q = json.load(open(os.path.join(KOREN, 'db', 'queue', 'ochered_B.json'), encoding='utf-8'))
    ball = {x['rank']: x for x in q if x.get('rank') in lib}
    def cliff(a, b):
        """Дельта Клиффа: доля пар, где любимое больше, минус где меньше. |d|>0.33 — заметно, >0.47 — сильно."""
        if not a or not b: return None
        a, b = sorted(a), sorted(b); gt = lt = 0
        import bisect
        for x in a:
            lt += bisect.bisect_left(b, x); gt += len(b) - bisect.bisect_right(b, x)
        return round((lt - gt) / (len(a) * len(b)), 3)
    polya = [('ess', k) for k in ('valence', 'arousal', 'danceability', 'instrumentalness', 'gender', 'acousticness',
                                  'mood_happy', 'mood_sad', 'mood_relaxed', 'mood_aggressive', 'mood_party',
                                  'mood_electronic', 'approachability', 'engagement', 'bpm_cnn')] + \
            [('lib', k) for k in ('Duration_s', 'Tempo', 'Loudness', 'Dynamics_dB', 'Centroid', 'Flatness',
                                  'Pulse', 'OnsetRate', 'Energy')]
    gruppy = {'любимое (в плейлистах)': [r for r in lib if r in ball],
              'остальное': [r for r in lib if r not in ball],
              'best_of_the_best': [r for r in lib if r in ball and 'best_of_the_best' in (ball[r].get('позиции') or {})]}
    tab = []
    for src, k in polya:
        val = {g: [lib[r].get(src, {}).get(k) for r in rs] for g, rs in gruppy.items()}
        val = {g: [v for v in vs if isinstance(v, (int, float))] for g, vs in val.items()}
        tab.append({'priznak': '%s.%s' % (src, k),
                    'mediana': {g: med(v) for g, v in val.items()},
                    'cliff_lyubimoe_vs_ostalnoe': cliff(val['любимое (в плейлистах)'], val['остальное']),
                    'cliff_bob_vs_ostalnoe': cliff(val['best_of_the_best'], val['остальное'])})
    tab.sort(key=lambda r: -abs(r['cliff_lyubimoe_vs_ostalnoe'] or 0))
    lad = {g: collections.Counter(lib[r].get('mode') for r in rs) for g, rs in gruppy.items()}
    klaster = {g: collections.Counter(lib[r].get('cluster_label') for r in rs).most_common(8) for g, rs in gruppy.items()}
    return {'razmery': {g: len(v) for g, v in gruppy.items()}, 'priznaki': tab,
            'lad': {g: dict(v) for g, v in lad.items()}, 'klastery': klaster}


# ───── 2. глубокий слой: пройденные треки ─────
def akkord_v_stupen(a, ton):
    m = re.match(r'([A-G][#b]?)(.*)', a)
    if not m or ton is None: return a
    st = STUPEN[(PC[m.group(1)] - ton) % 12]
    kach = m.group(2)
    if kach.startswith(':min') or kach.startswith('m') and not kach.startswith('maj'): st = st.lower()
    if '7' in kach: st += '7'
    return st

def tonika(s):
    m = re.match(r'([A-G][#b]?)', s or '')
    return PC.get(m.group(1)) if m else None

def flamingo_zayavki(d):
    """Что модели Flamingo заявили про темп и тональность — для сверки с приборами."""
    out = {}
    for f in glob.glob(os.path.join(d, 'flamingo', 'standart_*flamingo*.json')):
        m = 'next' if 'next' in f else 'music'
        t = str((j(f) or {}).get('trek', ''))
        bpm = re.findall(r'(\d{2,3}(?:\.\d)?)\s*(?:BPM|bpm)', t)
        key = re.findall(r'\b([A-G][♯#♭b]?)\s*(major|minor)', t)
        out[m] = {'bpm': float(bpm[0]) if bpm else None,
                  'tonalnost': ('%s %s' % key[0]).replace('♯', '#').replace('♭', 'b') if key else None}
    return out

def glubokij_sloj():
    spisok = {z['papka']: z for z in j(os.path.join(BAZA, 'SPISOK.json')) or []}
    treki = []
    for f in sorted(glob.glob(os.path.join(BAZA, '*', 'SVODKA.json'))):
        sv = j(f); d = os.path.dirname(f); p = (sv or {}).get('priznaki') or {}
        if not p.get('fa_bpm_setki') and not p.get('mel_not'): continue
        z = spisok.get(os.path.basename(d), {})
        p['_nazvanie'] = z.get('nazvanie'); p['_papka'] = os.path.basename(d)
        p['_pleylistov'] = z.get('pleylistov'); p['_ball'] = z.get('ball_pleylistov'); p['_pozicii'] = z.get('pozicii')
        p['_flamingo'] = flamingo_zayavki(d)
        ss = j(os.path.join(d, 'sheetsage2', 'SVODKA.json'))
        # последовательность аккордов ступенями — для словаря гармонии
        cl = os.path.join(d, 'sheetsage2', 'chord.lab')
        ton = tonika(p.get('ss_tonalnost')) if p.get('ss_tonalnost') else PC.get(p.get('fa_tonika') or '')
        if os.path.exists(cl):
            ak = [l.split('\t')[2].strip() for l in open(cl).read().split('\n') if l.count('\t') >= 2]
            ak = [a for a in ak if a and a != 'N']
            ak = [a for i, a in enumerate(ak) if i == 0 or a != ak[i - 1]]
            p['_stupeni'] = [akkord_v_stupen(a, ton) for a in ak]
        treki.append(p)
    return treki

def slovar(treki):
    """Мелодические ходы и гармонические обороты, общие для нескольких треков."""
    hody = collections.defaultdict(set); oboroty = collections.defaultdict(set)
    for p in treki:
        for h in p.get('mel_chastye_hody_4') or []: hody[tuple(h)].add(p['_nazvanie'])
        st = p.get('_stupeni') or []
        for i in range(len(st) - 3): oboroty[tuple(st[i:i + 4])].add(p['_nazvanie'])
    obshchie_hody = sorted(((k, sorted(v)) for k, v in hody.items() if len(v) >= 2), key=lambda x: -len(x[1]))
    obshchie_ob = sorted(((k, sorted(v)) for k, v in oboroty.items() if len(v) >= 2), key=lambda x: -len(x[1]))
    gist = collections.Counter()
    for p in treki:
        for k, v in (p.get('mel_gist_intervalov') or {}).items(): gist[int(k)] += v
    tot = sum(gist.values()) or 1
    return {'hody_4_obshchie': [{'intervaly': list(k), 'treki': v} for k, v in obshchie_hody[:15]],
            'oboroty_4_obshchie': [{'stupeni': list(k), 'treki': v} for k, v in obshchie_ob[:15]],
            'intervaly_vsego_proc': {k: round(100 * v / tot, 1) for k, v in sorted(gist.items())}}

def nadezhnost(treki):
    """Где приборы спорят: тональность (Essentia, 5 профилей, SheetSage2, Flamingo), темп (beat_this,
    felt, Flamingo), мелодия (свидетели)."""
    rows = []
    for p in treki:
        prof = p.get('fa_profili_tonalnosti') or {}
        golosa = collections.Counter('%s %s' % tuple(v) for v in prof.values() if isinstance(v, (list, tuple)))
        fl = p.get('_flamingo') or {}
        rows.append({'trek': p['_nazvanie'],
                     'essentia': '%s %s' % (p.get('fa_tonika'), p.get('fa_lad')),
                     'profili_5': dict(golosa), 'sheetsage2': p.get('ss_tonalnost'),
                     'flamingo_music': (fl.get('music') or {}).get('tonalnost'),
                     'flamingo_next': (fl.get('next') or {}).get('tonalnost'),
                     'bpm_beat_this': p.get('fa_bpm_setki'), 'bpm_felt': p.get('fa_bpm_felt'),
                     'bpm_flamingo_music': (fl.get('music') or {}).get('bpm'),
                     'bpm_flamingo_next': (fl.get('next') or {}).get('bpm'),
                     'melodiya_doverie': p.get('doverie_melodii'),
                     'soglasie_svidetelej_proc': p.get('soglasie_svidetelej_max_proc')})
    return rows

def main():
    a = argparse.ArgumentParser(); a.add_argument('--out', default=os.path.join(BAZA, 'ANALIZ.json'))
    g = a.parse_args()
    treki = glubokij_sloj()
    rez = {'lyogkij_sloj_vsya_biblioteka': lyogkij_sloj(), 'treki': treki,
           'slovar': slovar(treki), 'nadezhnost_priborov': nadezhnost(treki),
           'ZAKON_1': 'описание того, что уже нравится; не предсказание'}
    json.dump(rez, open(g.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
    print('треков с глубоким разбором:', len(treki), '→', g.out)

if __name__ == '__main__':
    main()
