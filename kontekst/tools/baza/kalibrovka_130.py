#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Калибровка приборов по найденным нотам — первые 130 позиций SPISOK (08–09.11.2026).

    python3 tools/baza/kalibrovka_130.py      # → baza/KALIBROVKA_130.json
    python3 tools/baza/kalibrovka_130.py --n 260   # → baza/KALIBROVKA_260.json (по ANALIZ_260*.json)

Эталон — кандидат из baza/<трек>/partitura/*.mid (одна дорожка найденного MIDI / MusicXML),
полный файл — *.mid.ref (для тональности и темпа). Свидетели со звука:
  ss2       — SheetSage2 melody_vocal.mid (или melody.mid, как в progon.s_sverka_not);
  mus_vokal — верхний голос MuScriptor по вокальному стему (vokal_large.mid);
  mus_smes  — верхний голос MuScriptor по смеси (smes_large.mid);
  crepe     — crepe/melodiya.mid.
Мера сходства — та же, что в progon.s_sverka_not: difflib по ИНТЕРВАЛАМ (октава и тональность не мешают),
proc = совпало / min(длин); «зачёт» = proc, если длиннейший совпавший кусок ≥ 12 интервалов, иначе ≤ 34.9.
Дополнительно: точность (совпало / длина свидетеля), полнота (совпало / длина эталона), F1.

Порочный круг: эталон, «подтверждённый» свидетелем X, завышает X. Поэтому два счёта:
  naive — эталон = кандидат с лучшим зачётом по всем свидетелям (как в sverka_not);
  LOO   — для свидетеля X эталон выбирается и подтверждается (≥ 50) только ДРУГИМИ свидетелями.
Код конвейера не трогает; в baza/ пишет только KALIBROVKA_130.json.
"""
import collections, difflib, glob, json, math, os, re, statistics as S, sys
import mido

KOREN = 'clap2'
BAZA = os.path.join(KOREN, 'baza')
sys.path.insert(0, os.path.join(KOREN, 'tools', 'baza'))
PC = {'C': 0, 'C#': 1, 'Db': 1, 'D': 2, 'D#': 3, 'Eb': 3, 'E': 4, 'F': 5, 'F#': 6, 'Gb': 6, 'G': 7,
      'G#': 8, 'Ab': 8, 'A': 9, 'A#': 10, 'Bb': 10, 'B': 11, 'Fb': 4, 'E#': 5, 'Cb': 11, 'B#': 0}
SVID = ('ss2', 'mus_vokal', 'mus_smes', 'crepe')
# 10.11.2026: первые N позиций SPISOK (--n 260). По умолчанию 130 — поведение и файлы прежние.
NN = int(sys.argv[sys.argv.index('--n') + 1]) if '--n' in sys.argv else 130
KAL = os.path.join(BAZA, 'KALIBROVKA_%d.json' % NN)
SAJTY = ('lmd', 'storth', 'mk', 'm101', 'midis101', 'bitmidi', 'mididb', 'freemidi')


def j(p):
    try: return json.load(open(p, encoding='utf-8'))
    except Exception: return None

def kv(x):
    x = sorted(v for v in x if isinstance(v, (int, float)))
    if not x: return None
    if len(x) < 4: return {'n': len(x), 'mediana': round(S.median(x), 2), 'vse': [round(v, 1) for v in x]}
    q = S.quantiles(x, n=4)
    return {'n': len(x), 'mediana': round(S.median(x), 2), 'q1': round(q[0], 2), 'q3': round(q[2], 2)}


# ── ноты как в progon.s_sverka_not ──
def noty(p):
    m = mido.MidiFile(p); tempo = 500000; tt = 0.0; on = []
    for msg in mido.merge_tracks(m.tracks):
        tt += mido.tick2second(msg.time, m.ticks_per_beat, tempo)
        if msg.type == 'set_tempo': tempo = msg.tempo
        if msg.type == 'note_on' and msg.velocity > 0 and getattr(msg, 'channel', 0) != 9: on.append((tt, msg.note))
    on.sort(); return on

def verh(on, okno=0.05):
    out = []
    for tt, n in on:
        if out and tt - out[-1][0] < okno:
            if n > out[-1][1]: out[-1] = (out[-1][0], n)
        else: out.append((tt, n))
    return out

def interv(on): return [b[1] - a[1] for a, b in zip(on, on[1:])]

def sravn(a_on, b_on):
    a, b = interv(a_on), interv(b_on)
    if not a or not b: return None
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    bl = [x for x in sm.get_matching_blocks() if x.size]
    M = sum(x.size for x in bl); L = max([x.size for x in bl] or [0])
    proc = 100 * M / max(1, min(len(a), len(b)))
    # сдвиг высоты (свидетель − эталон) по совпавшим кускам, вес = длина куска
    sdv = collections.Counter()
    for x in bl:
        sdv[a_on[x.a][1] - b_on[x.b][1]] += x.size + 1
    prec = M / len(a); rec = M / len(b)
    return {'proc': round(proc, 1), 'kusok': L, 'zachet': proc if L >= 12 else min(proc, 34.9),
            'tochnost': round(100 * prec, 1), 'polnota': round(100 * rec, 1),
            'f1': round(200 * prec * rec / (prec + rec), 1) if prec + rec else 0.0,
            'sdvig_moda': sdv.most_common(1)[0][0] if sdv else None,
            'sdvig_dolya_mody': round(sdv.most_common(1)[0][1] / sum(sdv.values()), 2) if sdv else None,
            'n_svid': len(a), 'n_etalon': len(b)}


# ── тональность и темп полного файла ──
KK_MAJ = [6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88]
KK_MIN = [6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17]

def korr(x, y):
    mx, my = sum(x) / 12, sum(y) / 12
    sx = math.sqrt(sum((a - mx) ** 2 for a in x)); sy = math.sqrt(sum((b - my) ** 2 for b in y))
    return sum((a - mx) * (b - my) for a, b in zip(x, y)) / (sx * sy) if sx and sy else 0

def ton_po_gistogramme(p):
    """Krumhansl–Kessler по гистограмме высот с весом длительности, все не-ударные ноты файла."""
    m = mido.MidiFile(p); tempo = 500000; tt = 0.0; on = {}; h = [0.0] * 12
    for msg in mido.merge_tracks(m.tracks):
        tt += mido.tick2second(msg.time, m.ticks_per_beat, tempo)
        if msg.type == 'set_tempo': tempo = msg.tempo
        ch = getattr(msg, 'channel', None)
        if ch == 9: continue
        if msg.type == 'note_on' and msg.velocity > 0: on[(ch, msg.note)] = tt
        elif msg.type in ('note_off', 'note_on') and (ch, msg.note) in on:
            h[msg.note % 12] += tt - on.pop((ch, msg.note))
    best = None
    for t in range(12):
        for lad, prof in (('major', KK_MAJ), ('minor', KK_MIN)):
            r = korr(h, prof[-t:] + prof[:-t])
            if best is None or r > best[0]: best = (r, t, lad)
    return (best[1], best[2], round(best[0], 3)) if best else (None, None, None)

def meta(p):
    m = mido.MidiFile(p); ks = None; tempi = collections.Counter(); tt = 0
    for msg in mido.merge_tracks(m.tracks):
        tt += msg.time
    # темп, действовавший дольше всего (в тиках)
    cur = 500000; last = 0; t_abs = 0
    for msg in mido.merge_tracks(m.tracks):
        t_abs += msg.time
        if msg.type == 'key_signature' and ks is None: ks = msg.key
        if msg.type == 'set_tempo':
            tempi[cur] += t_abs - last; cur = msg.tempo; last = t_abs
    tempi[cur] += t_abs - last
    tmp = tempi.most_common(1)[0][0]
    return {'key_signature': ks, 'bpm': round(mido.tempo2bpm(tmp), 1), 'dlina_s': round(m.length, 1),
            'raznyh_tempov': len([k for k, v in tempi.items() if v > 0])}

def ks_v_ton(ks):
    if not ks: return None, None
    m = re.match(r'([A-G][#b]?)(m?)$', ks)
    return (PC.get(m.group(1)), 'minor' if m.group(2) else 'major') if m else (None, None)

def kategoriya(a, la, b, lb):
    if a is None or b is None: return 'нет данных'
    if a == b and la == lb: return 'совпало'
    if a == b: return 'параллельные'
    if la != lb and ((la == 'minor' and (a + 3) % 12 == b) or (la == 'major' and (a - 3) % 12 == b)): return 'родственные'
    if (a - b) % 12 in (5, 7): return 'квинта/кварта'
    return 'другое'

def kat_temp(x, ref):
    if not x or not ref: return 'нет данных'
    r = x / ref
    for k, nm in ((1, '×1'), (2, '×2'), (0.5, '×½'), (1.5, '×3/2'), (2 / 3, '×2/3')):
        if abs(r / k - 1) <= 0.05: return nm
    return 'другое'

def ref_dlya(kand, refs):
    """полный файл для кандидата: общий самый длинный префикс имени."""
    st = os.path.basename(kand)[:-4]
    def pref(r):
        rb = os.path.basename(r)[:-8]; n = 0
        while n < min(len(st), len(rb)) and st[n] == rb[n]: n += 1
        return n
    return max(refs, key=pref) if refs else None

def istochnik_tip(kand, papka):
    pr = os.path.basename(kand).split('_')[0]
    if pr == 'lmd': return 'Lakh MIDI'
    if pr in SAJTY: return 'сайты MIDI (секвенции)'
    if pr in ('musescore', 'imslp'): return 'MusicXML (ноты людей)'
    if glob.glob(os.path.join(papka, '*.mxl')): return 'MusicXML (ноты людей)'
    return 'другое'


def main():
    spisok = (j(os.path.join(BAZA, 'SPISOK.json')) or [])[:NN]
    A = {p['_papka']: p for p in json.load(open(os.path.join(BAZA, 'ANALIZ_%d.json' % NN), encoding='utf-8'))['treki']}
    DOP = j(os.path.join(BAZA, 'ANALIZ_%d_dop.json' % NN)) or {}
    # контуры А–Г (п. 8 отчёта): группы ostrova_namyotki по размеру 48/42/22/13 → Г/Б/В/А
    bukva = {48: 'Г', 42: 'Б', 22: 'В', 13: 'А'}
    kontur = {}
    for g in (DOP.get('ostrova_namyotki') or {}).get('gruppy', []):
        for t in g['treki']:
            kontur[t] = bukva.get(g['n'], '?') if NN == 130 else 'Н%d' % (1 + DOP['ostrova_namyotki']['gruppy'].index(g))
    back = {r['trek']: r.get('back_dolya') for r in (DOP.get('gemini') or {}).get('po_trekam', [])}
    # Flamingo: «хор» у обеих моделей
    import analiz_130_dop as AD
    def fl_hor(papka):
        n = 0
        for f in AD.FL_MODELI.values():
            x = j(os.path.join(BAZA, papka, 'flamingo', f))
            if x and AD.est(x.get('trek', ''), AD.VOK['хор']): n += 1
        return n == 2

    treki = []
    for z in spisok:
        papka = z['papka']; d = os.path.join(BAZA, papka); p = A.get(papka)
        kand = sorted(glob.glob(os.path.join(d, 'partitura', '*.mid')))
        if not kand or not p: continue
        sv = {}
        ss = os.path.join(d, 'sheetsage2')
        for f in ('melody_vocal.mid', 'melody.mid'):
            if os.path.exists(os.path.join(ss, f)):
                sv['ss2'] = verh(noty(os.path.join(ss, f))); ss_fajl = f; break
        for k, f in (('mus_vokal', 'muscriptor/vokal_large.mid'), ('mus_smes', 'muscriptor/smes_large.mid'),
                     ('crepe', 'crepe/melodiya.mid')):
            if os.path.exists(os.path.join(d, f)): sv[k] = verh(noty(os.path.join(d, f)))
        sv = {k: v for k, v in sv.items() if len(v) >= 9}
        refs = glob.glob(os.path.join(d, 'partitura', '*.mid.ref'))
        K = {}
        for c in kand:
            e = verh(noty(c))
            if len(e) < 9: continue
            K[c] = {'etalon': e, 'sr': {k: sravn(v, e) for k, v in sv.items()}}
        if not K: continue
        def luchshij(isklyuchit=None):
            best = None
            for c, x in K.items():
                z_ = max([r['zachet'] for k, r in x['sr'].items() if r and k != isklyuchit] or [0])
                if best is None or z_ > best[1]: best = (c, z_)
            return best
        nv = luchshij()
        rec = {'papka': papka, 'trek': p['_nazvanie'], 'golos': p['est_golos'], 'ss2_fajl': ss_fajl if 'ss2' in sv else None,
               'kandidatov': len(K), 'svideteli': sorted(sv), 'naive_etalon': os.path.basename(nv[0]), 'naive_zachet': round(nv[1], 1),
               'naive_podtv': nv[1] >= 50, 'istochnik': istochnik_tip(nv[0], os.path.join(d, 'partitura')),
               'naive': {k: K[nv[0]]['sr'].get(k) for k in sv}, 'loo': {},
               'bpm_beat_this': p.get('fa_bpm_setki'), 'bpm_felt': p.get('fa_bpm_felt'), 'dlitelnost_s': p.get('dlitelnost_s'),
               'kontur': kontur.get(p['_nazvanie']), 'yadro': None,
               'hor': bool((back.get(p['_nazvanie']) or 0) >= 0.2 or fl_hor(papka)),
               'pk_razdelimost': p.get('pk_разделимость'), 'voc_f0_midi': None}
        if p.get('voc_f0_mediana_Gc'):
            rec['voc_f0_midi'] = round(12 * math.log2(p['voc_f0_mediana_Gc'] / 440) + 69, 1)
        for k in sv:
            lo = luchshij(isklyuchit=k)
            rec['loo'][k] = {'etalon': os.path.basename(lo[0]), 'zachet_drugih': round(lo[1], 1),
                             'podtv_drugimi': lo[1] >= 50, 'sr': K[lo[0]]['sr'].get(k)}
        # регистр: медианы
        e = K[nv[0]]['etalon']
        rec['mediana_etalona'] = S.median(n for _, n in e)
        rec['mediany_svid'] = {k: S.median(n for _, n in v) for k, v in sv.items()}
        # повторы одной ноты и плотность: эталон против свидетелей
        def povt(on):
            iv = interv(on); return sum(1 for x in iv if x == 0) / len(iv) if iv else None
        rec['povtory'] = {'etalon': round(povt(e), 3), **{k: round(povt(v), 3) for k, v in sv.items()}}
        rec['not'] = {'etalon': len(e), **{k: len(v) for k, v in sv.items()}}
        # полный файл: тональность и темп
        r_ = ref_dlya(nv[0], refs) or nv[0]
        mt = meta(r_); th = ton_po_gistogramme(r_)
        rec['ref'] = os.path.basename(r_); rec['ref_meta'] = mt
        rec['ref_ton_gist'] = {'tonika': th[0], 'lad': th[1], 'r': th[2]}
        rec['ref_ton_ks'] = dict(zip(('tonika', 'lad'), ks_v_ton(mt['key_signature'])))
        rec['dlina_otn'] = round(mt['dlina_s'] / p['dlitelnost_s'], 2) if p.get('dlitelnost_s') else None
        # транспозиция MIDI относительно записи: мода сдвига (свидетель − эталон) mod 12 по свидетелям с куском ≥ 12
        tr = collections.Counter()
        for k, r in (rec['naive'] or {}).items():
            if r and r['kusok'] >= 12 and r['sdvig_moda'] is not None: tr[r['sdvig_moda'] % 12] += r['kusok']
        rec['transpoziciya_mod12'] = tr.most_common(1)[0][0] if tr else None
        rec['transpoziciya_soglasie'] = round(tr.most_common(1)[0][1] / sum(tr.values()), 2) if tr else None
        # тональность записи по нотам = тональность MIDI + транспозиция
        if th[0] is not None and rec['transpoziciya_mod12'] is not None:
            t0 = (th[0] + rec['transpoziciya_mod12']) % 12
            rec['ton_zapisi_po_notam'] = {'tonika': t0, 'lad': th[1]}
            ss_ = re.match(r'([A-G][#b]?):(\w+)', p.get('ss_tonalnost') or '')
            rec['ton_ss2'] = kategoriya(PC.get(ss_.group(1)) if ss_ else None, ss_.group(2) if ss_ else None, t0, th[1])
            rec['ton_essentia'] = kategoriya(PC.get(p.get('fa_tonika') or ''), p.get('fa_lad'), t0, th[1])
            rec['ton_profili'] = {nm_: kategoriya(PC.get(v[0]), v[1], t0, th[1])
                                  for nm_, v in (p.get('fa_profili_tonalnosti') or {}).items() if isinstance(v, list)}
        # темп SheetSage2 по beat.lab (как в chernovik_abc)
        bl = os.path.join(ss, 'beat.lab')
        if os.path.exists(bl):
            t_ = [float(l.split('\t')[0]) for l in open(bl) if l.strip()]
            dt = sorted(b - a for a, b in zip(t_, t_[1:]))
            if dt: rec['bpm_ss2'] = round(60 / dt[len(dt) // 2], 1)
        for nm_, v in (('beat_this', rec['bpm_beat_this']), ('felt', rec['bpm_felt']), ('ss2', rec.get('bpm_ss2'))):
            rec['temp_' + nm_] = kat_temp(v, mt['bpm'])
        treki.append(rec)
        print('%-45s канд %3d  naive %5.1f  %s' % (p['_nazvanie'][:45], len(K), nv[1], rec['istochnik']), flush=True)

    out = {'n_s_kandidatami': len(treki), 'treki': treki,
           'pravila': 'мера = progon.s_sverka_not (difflib по интервалам); naive и LOO; см. докстроку'}
    json.dump(out, open(KAL, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
    print('треков с кандидатами:', len(treki))




# ───── свод (python3 tools/baza/kalibrovka_130.py --svod — только пересчитать свод по готовому JSON) ─────
def svod():
    put = KAL; D = j(put); T = D['treki']
    for t in T: t['istochnik'] = istochnik_tip(t['naive_etalon'], os.path.join(BAZA, t['papka'], 'partitura'))
    out = {}
    P = [t for t in T if t['naive_podtv']]
    out['n'] = {'s_kandidatami': len(T), 'podtv_naive': len(P),
                'podtv_bez_kazhdogo': {k: sum(1 for t in T if (t['loo'].get(k) or {}).get('podtv_drugimi')) for k in SVID},
                'istochnik_podtv': dict(collections.Counter(t['istochnik'] for t in P)),
                'istochnik_vse': dict(collections.Counter(t['istochnik'] for t in T)),
                'golos_podtv': sum(1 for t in P if t['golos'])}
    # 1. мелодия
    mel = {'naive': {}, 'loo': {}}
    for k in SVID:
        nv = [t['naive'][k] for t in P if (t['naive'] or {}).get(k)]
        lo = [t['loo'][k]['sr'] for t in T if (t['loo'].get(k) or {}).get('podtv_drugimi') and t['loo'][k]['sr']]
        for nm_, xs in (('naive', nv), ('loo', lo)):
            mel[nm_][k] = {m: kv([x[m] for x in xs]) for m in ('proc', 'f1', 'tochnost', 'polnota')}
            mel[nm_][k]['podtv_50_sam'] = sum(1 for x in xs if x['zachet'] >= 50)
    out['melodiya'] = mel
    # кто ближе в одном треке (LOO, F1), среди треков, где ≥2 свидетеля подтверждены другими
    pob = collections.Counter(); pob_proc = collections.Counter(); par = collections.Counter(); nn = 0
    for t in T:
        r = {k: v['sr'] for k, v in t['loo'].items() if v.get('podtv_drugimi') and v.get('sr')}
        if len(r) < 2: continue
        nn += 1; pob[max(r, key=lambda k: r[k]['f1'])] += 1; pob_proc[max(r, key=lambda k: r[k]['proc'])] += 1
        if 'ss2' in r:
            for k in r:
                if k != 'ss2': par['ss2 лучше %s по F1' % k] += r['ss2']['f1'] > r[k]['f1']; par['всего ss2 и %s' % k] += 1
    out['pobeditel_loo'] = {'n': nn, 'po_f1': dict(pob), 'po_proc': dict(pob_proc), 'pary_s_ss2': dict(par)}
    # разрезы (LOO, proc и F1 по свидетелям)
    def razrez(klyuch):
        g = collections.defaultdict(list)
        for t in T: g[klyuch(t)].append(t)
        res = {}
        for gk, ts in sorted(g.items(), key=lambda x: str(x[0])):
            res[str(gk)] = {'n_trekov': len(ts)}
            for k in SVID:
                xs = [t['loo'][k]['sr'] for t in ts if (t['loo'].get(k) or {}).get('podtv_drugimi') and t['loo'][k]['sr']]
                if xs: res[str(gk)][k] = {'n': len(xs), 'proc_med': round(S.median(x['proc'] for x in xs), 1),
                                          'f1_med': round(S.median(x['f1'] for x in xs), 1)}
        return res
    def tempb(t):
        b = t['bpm_beat_this'] or 0
        return '<100' if b < 100 else ('100–125' if b < 125 else '≥125')
    out['razrezy'] = {'golos': razrez(lambda t: 'голос' if t['golos'] else 'инструментал'),
                      'hor': razrez(lambda t: ('хор/многоголосие' if t['hor'] else 'соло') if t['golos'] else 'без голоса'),
                      'temp': razrez(tempb), 'kontur': razrez(lambda t: t['kontur'] or 'вне контуров'),
                      'istochnik': razrez(lambda t: t['istochnik'])}
    # 2. тональность (подтверждённые, транспозиция однозначна ≥ 0.6)
    TK = [t for t in P if t.get('ton_zapisi_po_notam') and (t.get('transpoziciya_soglasie') or 0) >= 0.6]
    ton = {'n': len(TK), 'ss2': dict(collections.Counter(t['ton_ss2'] for t in TK)),
           'essentia': dict(collections.Counter(t['ton_essentia'] for t in TK)),
           'profili': {pr: dict(collections.Counter(t['ton_profili'].get(pr) for t in TK if pr in t['ton_profili']))
                       for pr in sorted({pr for t in TK for pr in t['ton_profili']})},
           'transpoziciya_ne_0': sum(1 for t in TK if t['transpoziciya_mod12']),
           'ss2_oshibki': [{'trek': t['trek'], 'kat': t['ton_ss2']} for t in TK if t['ton_ss2'] != 'совпало'],
           'essentia_oshibki': [{'trek': t['trek'], 'kat': t['ton_essentia']} for t in TK if t['ton_essentia'] != 'совпало']}
    # key_signature MIDI против гистограммы того же файла
    ks = [t for t in T if t['ref_ton_ks'].get('tonika') is not None]
    ton['key_signature_est'] = len(ks)
    ton['key_signature_vs_gist'] = dict(collections.Counter(kategoriya(t['ref_ton_ks']['tonika'], t['ref_ton_ks']['lad'],
                                                                       t['ref_ton_gist']['tonika'], t['ref_ton_gist']['lad']) for t in ks))
    ton['key_signature_C_major'] = sum(1 for t in ks if t['ref_ton_ks']['tonika'] == 0 and t['ref_ton_ks']['lad'] == 'major')
    # когда SheetSage2 и большинство профилей (≥3 из 5) расходятся — кто прав по нотам
    sp = collections.Counter()
    for t in TK:
        maj = sum(1 for x in t['ton_profili'].values() if x == 'совпало') >= 3
        sp['ss2 %s / профили %s' % ('верно' if t['ton_ss2'] == 'совпало' else 'неверно', 'верно' if maj else 'неверно')] += 1
    ton['ss2_vs_bolshinstvo_profilej'] = dict(sp)
    # споры «большинство профилей ≠ SheetSage2» по силе большинства (сколько из 5 профилей согласны)
    A_ = {p['_papka']: p for p in (j(os.path.join(BAZA, 'ANALIZ_%d.json' % NN)) or {}).get('treki', [])}
    sila = collections.Counter()
    for t in TK:
        p = A_.get(t['papka'])
        if not p: continue
        pr = [(PC.get(v[0]), v[1]) for v in (p.get('fa_profili_tonalnosti') or {}).values() if isinstance(v, list)]
        if not pr: continue
        maj, cnt = collections.Counter(pr).most_common(1)[0]
        m_ = re.match(r'([A-G][#b]?):(\w+)', p.get('ss_tonalnost') or '')
        if not m_: continue
        ssk = (PC.get(m_.group(1)), m_.group(2)); tru = (t['ton_zapisi_po_notam']['tonika'], t['ton_zapisi_po_notam']['lad'])
        if maj != ssk: sila['%d из 5: прав %s' % (cnt, 'профили' if maj == tru else ('SheetSage2' if ssk == tru else 'никто'))] += 1
    ton['spory_po_sile_bolshinstva'] = dict(sorted(sila.items()))
    ton['ogovorka'] = ('тональность нот = Krumhansl–Kessler по гистограмме высот полного MIDI + транспозиция по свидетелям; '
                       'метод родственен профилям Essentia — возможен общий уклон в их пользу')
    out['tonalnost'] = ton
    # 3. темп
    Tm = P
    dl_ok = [t for t in Tm if t['dlina_otn'] and 0.85 <= t['dlina_otn'] <= 1.15]
    out['temp'] = {'n': len(Tm), 'dlina_v_15proc': len(dl_ok),
                   'dlina_otn': kv([t['dlina_otn'] for t in Tm]),
                   'dlina_vne': [{'trek': t['trek'], 'otn': t['dlina_otn'], 'istochnik': t['istochnik']} for t in Tm if t not in dl_ok],
                   'vse': {s: dict(collections.Counter(t['temp_' + s] for t in Tm)) for s in ('beat_this', 'felt', 'ss2')},
                   'dlina_ok': {s: dict(collections.Counter(t['temp_' + s] for t in dl_ok)) for s in ('beat_this', 'felt', 'ss2')},
                   'raznyh_tempov_v_midi_bolshe_1': sum(1 for t in Tm if t['ref_meta']['raznyh_tempov'] > 1),
                   'beat_this_vs_ss2_dlina_ok': dict(collections.Counter('beat_this %s / ss2 %s' % (t['temp_beat_this'], t['temp_ss2']) for t in dl_ok))}
    # 4. регистр / октава
    reg = {}
    for k in SVID:
        sd = []
        for t in P:
            r = (t['naive'] or {}).get(k)
            if r and r['kusok'] >= 12 and r['sdvig_moda'] is not None and t['transpoziciya_mod12'] is not None:
                sd.append(int(round((r['sdvig_moda'] - t['transpoziciya_mod12']) / 12)) * 12 if (r['sdvig_moda'] - t['transpoziciya_mod12']) % 12 == 0 else None)
        sd = [x for x in sd if x is not None]
        reg['oktava_' + k + '_minus_noty'] = dict(collections.Counter(sd))
        g_ = [t['mediany_svid'][k] - t['voc_f0_midi'] for t in P if k in t['mediany_svid'] and t['voc_f0_midi']]
        reg['mediana_' + k + '_minus_f0_golosa'] = kv(g_)
    reg['mediana_not_minus_f0_golosa_po_istochniku'] = {s: kv([t['mediana_etalona'] - t['voc_f0_midi'] for t in P if t['voc_f0_midi'] and t['istochnik'] == s])
                                                        for s in {t['istochnik'] for t in P}}
    # правило chernovik_abc: sdvig = 12·round((f0 + 12 − med_ss2)/12); звучит ss2 + sdvig − 12
    ch = []
    for t in P:
        if t['voc_f0_midi'] and 'ss2' in t['mediany_svid']:
            m_ = t['mediany_svid']['ss2']; sdv = 12 * int(round((t['voc_f0_midi'] + 12 - m_) / 12))
            ch.append(sdv)
    reg['chernovik_sdvig'] = dict(collections.Counter(ch))
    out['registr'] = reg
    # 5. повторы и плотность: свидетель против нот (длина MIDI в пределах 15 %)
    rp = {}
    for k in SVID:
        xs = [(t['povtory'][k] - t['povtory']['etalon'], t['not'][k] / t['not']['etalon']) for t in dl_ok if k in t['povtory']]
        rp[k] = {'povtory_minus_noty_pp': kv([100 * a for a, b in xs]), 'not_k_notam': kv([b for a, b in xs])}
    rp['povtory_noty'] = kv([100 * t['povtory']['etalon'] for t in dl_ok])
    out['povtory_plotnost'] = rp
    # 6. порог доверия: распределение naive-зачёта у всех и лучшего «чужого» кандидата
    out['porog'] = {'naive_zachet_vse': kv([t['naive_zachet'] for t in T]),
                    'naive_zachet_35_50': sum(1 for t in T if 35 <= t['naive_zachet'] < 50),
                    'podtv_naive_no_ne_loo_dlya_ss2': [t['trek'] for t in P if not (t['loo'].get('ss2') or {}).get('podtv_drugimi')],
                    'kandidatov_med': kv([t['kandidatov'] for t in T])}
    # 7. нуль-модель и мера без повторов
    def lozhnye(rows):
        res = {}
        for k in SVID:
            x = [r for r in rows if r['svid'] == k]
            if not x: continue
            q = lambda f, pp: sorted(r[f] for r in x)[min(len(x) - 1, int(pp * len(x)))]
            res[k] = {'n_par': len(x), 'zachet_50': sum(1 for r in x if r['zachet'] >= 50),
                      'dolya_zachet_50_proc': round(100 * sum(1 for r in x if r['zachet'] >= 50) / len(x), 1),
                      'kusok_12': sum(1 for r in x if r['kusok'] >= 12), 'kusok_p95': q('kusok', .95), 'kusok_max': max(r['kusok'] for r in x),
                      'f1_med': round(S.median(r['f1'] for r in x), 1), 'f1_p95': q('f1', .95), 'f1_p99': q('f1', .99)}
        return res
    if D.get('nul_model'): out['nul_model'] = lozhnye(D['nul_model'])
    bp = D.get('bez_povtorov')
    if bp:
        out['bez_povtorov'] = {'nul': lozhnye(bp['nul']), 'real': {}}
        for k in SVID:
            y = [r for r in bp['real'] if r['svid'] == k]
            out['bez_povtorov']['real'][k] = {'n': len(y), 'zachet_50': sum(1 for r in y if r['zachet'] >= 50),
                                              'f1': kv([r['f1'] for r in y]), 'proc': kv([r['proc'] for r in y])}
        # подтверждение по мере без повторов: какие треки держатся и кем
        po = collections.defaultdict(list)
        for r in bp['real']:
            if r['zachet'] >= 50: po[r['trek']].append(r['svid'])
        out['bez_povtorov']['podtv_treki'] = {t: sorted(v) for t, v in po.items()}
        out['bez_povtorov']['podtv_n'] = len(po)
        out['bez_povtorov']['poteryany'] = [t['trek'] for t in P if t['trek'] not in po]
        out['bez_povtorov']['podtv_ss2_ili_crepe'] = sorted(t for t, v in po.items() if set(v) & {'ss2', 'crepe'})
        # строгий LOO: эталон подтверждён мерой без повторов кем-то КРОМЕ X; оценка X той же мерой
        st = {}
        for k in SVID:
            y = [r for r in bp['real'] if r['svid'] == k and set(po.get(r['trek'], [])) - {k}]
            st[k] = {'n': len(y), 'proc': kv([r['proc'] for r in y]), 'f1': kv([r['f1'] for r in y]),
                     'sam_podtverzhdaet': sum(1 for r in y if r['zachet'] >= 50)}
        out['bez_povtorov']['strogij_loo'] = st
        pob = collections.Counter(); nn = 0
        by = collections.defaultdict(dict)
        for r in bp['real']: by[r['trek']][r['svid']] = r
        for tr, rr in by.items():
            ok = {k: r for k, r in rr.items() if set(po.get(tr, [])) - {k}}
            if len(ok) >= 2: nn += 1; pob[max(ok, key=lambda k: ok[k]['f1'])] += 1
        out['bez_povtorov']['pobeditel_f1'] = {'n': nn, **dict(pob)}
        # порог длины совпавшего куска при мере со схлопом: случайные куски, ложные зачёты, потеря настоящих
        out['bez_povtorov']['porog_kuska'] = {str(t_): {
            'sluchajnyh_kuskov': sum(1 for r in bp['nul'] if r['kusok'] >= t_),
            'lozhnyh_zachetov': sum(1 for r in bp['nul'] if r['zachet'] >= 50 and r['kusok'] >= t_),
            'nastoyashchih_podtv': sum(1 for tr, v in po.items() if any(r['kusok'] >= t_ for r in bp['real'] if r['trek'] == tr and r['zachet'] >= 50)),
            'iz': len(po), 'nul_par': len(bp['nul'])} for t_ in (12, 14, 16, 20)}
        # разрезы на строгом LOO
        TT = {t['trek']: t for t in T}
        def rz(kl):
            g = collections.defaultdict(lambda: collections.defaultdict(list))
            for r in bp['real']:
                if set(po.get(r['trek'], [])) - {r['svid']}: g[kl(TT[r['trek']])][r['svid']].append(r['f1'])
            return {str(a): {k: {'n': len(v), 'f1_med': round(S.median(v), 1)} for k, v in b.items()} for a, b in g.items()}
        out['bez_povtorov']['razrezy_strogo'] = {
            'golos': rz(lambda t: 'голос' if t['golos'] else 'инструментал'),
            'hor': rz(lambda t: ('хор/многоголосие' if t['hor'] else 'соло') if t['golos'] else 'без голоса'),
            'temp': rz(lambda t: '<100' if (t['bpm_beat_this'] or 0) < 100 else ('100–125' if (t['bpm_beat_this'] or 0) < 125 else '≥125')),
            'kontur': rz(lambda t: t['kontur'] or 'вне контуров'), 'istochnik': rz(lambda t: t['istochnik'])}
    # ключевые выводы по половинам SPISOK (10.11.2026): первые 130 и новые — проверка правил вне выборки, где их вывели
    sp = [z['papka'] for z in (j(os.path.join(BAZA, 'SPISOK.json')) or [])]
    def kljuch(Ts):
        names = {t['trek'] for t in Ts}; r = {'n_s_kandidatami': len(Ts)}
        if bp:
            po = collections.defaultdict(list)
            for x in bp['real']:
                if x['trek'] in names and x['zachet'] >= 50: po[x['trek']].append(x['svid'])
            r['podtv_bez_povtorov'] = len(po)
            for k in SVID:
                y = [x['f1'] for x in bp['real'] if x['trek'] in names and x['svid'] == k and set(po.get(x['trek'], [])) - {k}]
                r['f1_strogij_loo_' + k] = kv(y)
            pob = collections.Counter(); by = collections.defaultdict(dict)
            for x in bp['real']:
                if x['trek'] in names: by[x['trek']][x['svid']] = x
            for tr, rr in by.items():
                ok = {k: v for k, v in rr.items() if set(po.get(tr, [])) - {k}}
                if len(ok) >= 2: pob[max(ok, key=lambda k: ok[k]['f1'])] += 1
            r['pobeditel_f1'] = dict(pob)
        Pp = [t for t in Ts if t['naive_podtv']]
        TKs = [t for t in Pp if t.get('ton_zapisi_po_notam') and (t.get('transpoziciya_soglasie') or 0) >= 0.6]
        r['ton_n'] = len(TKs)
        r['ton_ss2_verno'] = sum(1 for t in TKs if t['ton_ss2'] == 'совпало')
        r['ton_essentia_verno'] = sum(1 for t in TKs if t['ton_essentia'] == 'совпало')
        r['ton_bolshinstvo_profilej_verno'] = sum(1 for t in TKs if sum(1 for x in t['ton_profili'].values() if x == 'совпало') >= 3)
        sp_ = collections.Counter()
        for t in TKs:
            maj = sum(1 for x in t['ton_profili'].values() if x == 'совпало') >= 3
            ss = t['ton_ss2'] == 'совпало'
            if maj != ss: sp_['прав ' + ('профили' if maj else 'SheetSage2')] += 1
        r['spory_ss2_vs_profili'] = dict(sp_)
        okt = collections.Counter()
        for t in Pp:
            x = (t['naive'] or {}).get('ss2')
            if x and x['kusok'] >= 12 and x['sdvig_moda'] is not None and t['transpoziciya_mod12'] is not None and (x['sdvig_moda'] - t['transpoziciya_mod12']) % 12 == 0:
                okt[x['sdvig_moda'] - t['transpoziciya_mod12']] += 1
        r['oktava_ss2_minus_noty'] = dict(okt)
        r['ss2_minus_f0'] = kv([t['mediany_svid']['ss2'] - t['voc_f0_midi'] for t in Pp if 'ss2' in t['mediany_svid'] and t['voc_f0_midi']])
        dl = [t for t in Pp if t['dlina_otn'] and 0.85 <= t['dlina_otn'] <= 1.15 and 'ss2' in t['povtory']]
        r['ss2_povtory_minus_noty_pp'] = kv([100 * (t['povtory']['ss2'] - t['povtory']['etalon']) for t in dl])
        r['ss2_not_k_notam'] = kv([t['not']['ss2'] / t['not']['etalon'] for t in dl])
        return r
    out['kljuchevye'] = {'vse': kljuch(T), 'perv_130': kljuch([t for t in T if t['papka'] in sp[:130]]),
                         'novye': kljuch([t for t in T if t['papka'] in sp[130:NN]])}
    D['svod'] = out
    json.dump(D, open(put, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
    print(json.dumps(out, ensure_ascii=False, indent=1)[:200])


# ───── нуль-модель: эталон трека против свидетелей ЧУЖИХ треков (что даёт мера случайно) ─────
def svideteli(papka):
    d = os.path.join(BAZA, papka); sv = {}
    for f in ('melody_vocal.mid', 'melody.mid'):
        if os.path.exists(os.path.join(d, 'sheetsage2', f)): sv['ss2'] = verh(noty(os.path.join(d, 'sheetsage2', f))); break
    for k, f in (('mus_vokal', 'muscriptor/vokal_large.mid'), ('mus_smes', 'muscriptor/smes_large.mid'), ('crepe', 'crepe/melodiya.mid')):
        if os.path.exists(os.path.join(d, f)): sv[k] = verh(noty(os.path.join(d, f)))
    return {k: v for k, v in sv.items() if len(v) >= 9}

def nul():
    import random
    put = KAL; D = j(put); T = D['treki']
    random.seed(3); rows = []
    papki = [t['papka'] for t in T]
    kesh = {}
    for t in T:
        e = verh(noty(os.path.join(BAZA, t['papka'], 'partitura', t['naive_etalon'])))
        for drug in random.sample([x for x in papki if x != t['papka']], 5):
            if drug not in kesh: kesh[drug] = svideteli(drug)
            for k, v in kesh[drug].items():
                r = sravn(v, e)
                if r: rows.append({'svid': k, 'n_etalon': r['n_etalon'], 'proc': r['proc'], 'zachet': r['zachet'],
                                   'kusok': r['kusok'], 'f1': r['f1'], 'polnota': r['polnota']})
        print(t['trek'][:40], flush=True)
    D['nul_model'] = rows
    json.dump(D, open(put, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)


# ───── проверка правки меры: те же сравнения, но повторы одной ноты схлопнуты (контур без повторов) ─────
def szhat(on):
    out = []
    for t, n in on:
        if out and out[-1][1] == n: continue
        out.append((t, n))
    return out

def bez_povtorov():
    import random
    put = KAL; D = j(put); T = D['treki']
    kesh = {}
    def sv(p):
        if p not in kesh: kesh[p] = svideteli(p)
        return kesh[p]
    real, nulr = [], []
    random.seed(3); papki = [t['papka'] for t in T]   # тот же посев, что в nul()
    for t in T:
        es = szhat(verh(noty(os.path.join(BAZA, t['papka'], 'partitura', t['naive_etalon']))))
        for k, v in sv(t['papka']).items():
            r = sravn(szhat(v), es)
            if r: real.append({'trek': t['trek'], 'svid': k, **{x: r[x] for x in ('proc', 'zachet', 'kusok', 'f1', 'n_etalon')}})
        for drug in random.sample([x for x in papki if x != t['papka']], 5):
            for k, v in sv(drug).items():
                r = sravn(szhat(v), es)
                if r: nulr.append({'svid': k, **{x: r[x] for x in ('proc', 'zachet', 'kusok', 'f1', 'n_etalon')}})
        print('бп', t['trek'][:40], flush=True)
    D['bez_povtorov'] = {'real': real, 'nul': nulr}
    json.dump(D, open(put, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)


if __name__ == '__main__':
    if not any(a in sys.argv for a in ('--svod', '--nul', '--bez-povtorov')): main()
    if '--nul' in sys.argv: nul()
    if '--bez-povtorov' in sys.argv: bez_povtorov()
    svod()
