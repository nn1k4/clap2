# -*- coding: utf-8 -*-
"""Сбор новых признаков по 260 папкам baza/ -> features_new.csv (+ teksty.json)."""
import csv, json, os, re, sys, collections
import numpy as np
import pretty_midi

B = 'baza'
N = 'Вкус Laimis по 260 трекам/'
OUT = 'vkus'

rank = list(csv.DictReader(open(N + 'ranking_260.csv', encoding='utf-8-sig')))
mel = {r['papka']: r for r in csv.DictReader(open(N + 'features_melodiya.csv', encoding='utf-8-sig'))}
PC = {'C': 0, 'C#': 1, 'Db': 1, 'D': 2, 'D#': 3, 'Eb': 3, 'E': 4, 'F': 5, 'F#': 6, 'Gb': 6, 'G': 7, 'G#': 8, 'Ab': 8,
      'A': 9, 'A#': 10, 'Bb': 10, 'B': 11}


def notes_of(path, skyline=False):
    try:
        pm = pretty_midi.PrettyMIDI(path)
    except Exception:
        return []
    ns = [(n.start, n.end, n.pitch) for i in pm.instruments if not i.is_drum for n in i.notes]
    ns.sort()
    if not ns:
        return []
    # монофонизация: при одновременном начале (<50 мс) берём верхнюю
    out = []
    for s, e, p in ns:
        if out and s - out[-1][0] < 0.05:
            if p > out[-1][2]:
                out[-1] = (out[-1][0], e, p)
            continue
        if out and out[-1][1] > s:
            out[-1] = (out[-1][0], s, out[-1][2])
        out.append((s, e, p))
    return [(s, e, p) for s, e, p in out if e - s > 0.03]


def contour(ps):
    """тип контура фразы по высотам нот"""
    n = len(ps)
    if n < 3:
        return 'korotkaya'
    lo, hi = min(ps), max(ps)
    if hi - lo <= 2:
        return 'ploskaya'
    ipk = int(np.argmax(ps)) / (n - 1)
    ilo = int(np.argmin(ps)) / (n - 1)
    a, z = ps[0], ps[-1]
    if 0.2 <= ipk <= 0.8 and hi - a >= 2 and hi - z >= 2:
        return 'arka'
    if 0.2 <= ilo <= 0.8 and a - lo >= 2 and z - lo >= 2:
        return 'chasha'
    if a - z >= 2:
        return 'spusk'
    if z - a >= 2:
        return 'podem'
    return 'volna'


def mel_feats(ns, dlit, tonic=None, pre=''):
    f = {}
    if len(ns) < 20:
        return f
    s = np.array([x[0] for x in ns]); e = np.array([x[1] for x in ns]); p = np.array([x[2] for x in ns], float)
    d = e - s
    iv = np.diff(p)
    a = np.abs(iv)
    f['n'] = len(ns)
    f['p_unison'] = np.mean(a == 0)
    f['p_shag'] = np.mean((a >= 1) & (a <= 2))
    f['p_terc'] = np.mean((a >= 3) & (a <= 4))
    f['p_skach5'] = np.mean(a >= 5)
    f['p_skach7'] = np.mean(a >= 7)
    f['iv_abs_sr'] = a.mean()
    mv = iv[iv != 0]
    if len(mv) > 5:
        f['p_vverh'] = np.mean(mv > 0)
        up = mv[mv > 0]; dn = -mv[mv < 0]
        if len(up) and len(dn):
            f['asim_vverh_krupnee'] = up.mean() - dn.mean()  # >0: вверх скачком, вниз шагом
        # заполнение скачка: после скачка вверх >=4 следующий ход вниз шагом
        idx = [i for i in range(len(iv) - 1) if iv[i] >= 4]
        if len(idx) >= 4:
            f['skachok_vverh_potom_shag_vniz'] = np.mean([(-2 <= iv[i + 1] <= -1) for i in idx])
        idx = [i for i in range(len(iv) - 1) if iv[i] <= -4]
        if len(idx) >= 4:
            f['skachok_vniz_potom_shag_vverh'] = np.mean([(1 <= iv[i + 1] <= 2) for i in idx])
    lo, hi = np.percentile(p, 5), np.percentile(p, 95)
    f['diap_5_95'] = hi - lo
    f['mediana_midi'] = np.median(p)
    f['tessitura_poz'] = (np.average(p, weights=d) - lo) / (hi - lo) if hi > lo else np.nan
    # длительности
    f['dlit_noty_med'] = np.median(d)
    f['dolya_vr_dolgih_1s'] = d[d >= 1.0].sum() / d.sum()
    f['dolya_vr_dolgih_2s'] = d[d >= 2.0].sum() / d.sum()
    f['dolya_not_dolgih_1s'] = np.mean(d >= 1.0)
    f['samaya_dolgaya_s'] = d.max()
    f['dlit_cv'] = d.std() / d.mean()
    f['not_v_s_zvuch'] = len(ns) / d.sum()
    # опорный тон
    pcs = (p % 12).astype(int)
    w = np.bincount(pcs, weights=d, minlength=12)
    f['dolya_vr_glavnoj_noty'] = w.max() / w.sum()
    cnt = collections.Counter(p.tolist())
    wp = collections.Counter()
    for pp, dd in zip(p, d): wp[pp] += dd
    f['dolya_vr_glavnoj_vysoty'] = max(wp.values()) / d.sum()
    if tonic is not None:
        deg = (pcs - tonic) % 12
        wd = np.bincount(deg, weights=d, minlength=12) / d.sum()
        f['st_1'] = wd[0]; f['st_5'] = wd[7]; f['st_3'] = wd[3] + wd[4]; f['st_2'] = wd[2]; f['st_4'] = wd[5]
        f['st_7'] = wd[10] + wd[11]; f['st_6'] = wd[8] + wd[9]
        f['opora_stupen'] = int(np.argmax(wd))
        f['final_stupen'] = int(deg[-1])
    # фразы: пауза > 0.6 с
    gaps = s[1:] - e[:-1]
    cut = np.where(gaps > 0.6)[0]
    bounds = np.concatenate([[0], cut + 1, [len(ns)]])
    phr = [(bounds[i], bounds[i + 1]) for i in range(len(bounds) - 1)]
    span = e[-1] - s[0]
    f['vhod_s'] = s[0]
    f['vhod_dolya'] = s[0] / dlit if dlit else np.nan
    f['konec_melodii_dolya'] = e[-1] / dlit if dlit else np.nan
    f['pauz_dolya'] = 1 - d.sum() / span if span > 0 else np.nan
    f['zvuchit_melodiya_dolya'] = d.sum() / dlit if dlit else np.nan
    pl = [e[b - 1] - s[a_] for a_, b in phr]
    pn = [b - a_ for a_, b in phr]
    f['fraz'] = len(phr)
    f['fraza_s_med'] = np.median(pl)
    f['fraza_s_p90'] = np.percentile(pl, 90)
    f['fraza_not_med'] = np.median(pn)
    g = gaps[cut]
    if len(g):
        f['pauza_s_med'] = np.median(g)
        f['pauz_dlinnyh_4s'] = int(np.sum(g > 4))
        f['pauza_max_s'] = g.max()
        f['pauza_max_poz'] = (s[cut[np.argmax(g)] + 1]) / dlit if dlit else np.nan
        f['otn_pauza_k_fraze'] = np.median(g) / np.median(pl) if np.median(pl) > 0 else np.nan
    cc = collections.Counter()
    pk = []; endlow = []; lastlong = []; rng = []
    for a_, b in phr:
        ps = p[a_:b]
        if b - a_ >= 3:
            cc[contour(ps)] += 1
            pk.append(np.argmax(ps) / (b - a_ - 1))
            endlow.append(ps[-1] < ps[0])
            lastlong.append(d[b - 1] >= d[a_:b].max() - 1e-9)
            rng.append(ps.max() - ps.min())
    tot = sum(cc.values())
    if tot >= 5:
        for k in ['arka', 'spusk', 'podem', 'ploskaya', 'chasha', 'volna']:
            f['kontur_' + k] = cc[k] / tot
        f['fraza_pik_poz'] = np.mean(pk)
        f['fraza_konec_nizhe'] = np.mean(endlow)
        f['fraza_poslednyaya_dolgaya'] = np.mean(lastlong)
        f['fraza_diap_med'] = np.median(rng)
    # вершина песни
    k = 8
    if len(p) > 3 * k:
        sm = np.array([np.median(p[i:i + k]) for i in range(len(p) - k)])
        f['pik_registra_poz'] = s[int(np.argmax(sm)) + k // 2] / dlit if dlit else np.nan
        top = p >= np.percentile(p, 90)
        f['verhnie_noty_centr_poz'] = np.average(s[top], weights=d[top]) / dlit if dlit else np.nan
        f['samaya_vys_nota_poz'] = s[int(np.argmax(p))] / dlit if dlit else np.nan
        t3 = s[0] + span / 3; t23 = s[0] + 2 * span / 3
        if (s < t3).sum() > 5 and (s > t23).sum() > 5:
            f['registr_konec_minus_nachalo'] = np.median(p[s > t23]) - np.median(p[s < t3])
            f['plotn_not_konec_k_nachalu'] = (s > t23).sum() / max(1, (s < t3).sum())
    # повторность мотивов (интервальные 4-граммы, транспозиционно-инвариантно)
    ng = [tuple(iv[i:i + 4]) for i in range(len(iv) - 3)]
    c4 = collections.Counter(ng)
    if ng:
        f['motiv4_povtor3'] = sum(v for v in c4.values() if v >= 3) / len(ng)
        f['motiv4_top_pokrytie'] = c4.most_common(1)[0][1] / len(ng)
        f['motiv4_unik'] = len(c4) / len(ng)
    return {pre + k: (round(float(v), 4) if isinstance(v, (float, np.floating)) else v) for k, v in f.items()}


def win_entry(db, thr=12):
    """первое окно, где стем в пределах thr дБ от своего p90"""
    a = np.array(db, float)
    ref = np.percentile(a, 90)
    on = a >= ref - thr
    return on


def dviz_feats(dv, stem_share):
    f = {}
    sm = dv['smes']
    L = np.array(sm['gromkost_db_okna'], float)
    n = len(L)
    if n < 6:
        return f
    t = np.arange(n) / (n - 1)
    body = L[:-1] if L[-1] < np.median(L) - 6 else L  # хвост-затухание
    nb = len(body)
    tb = np.arange(nb) / max(1, nb - 1)
    f['okon'] = n
    a_ = body[:max(1, nb // 3)].mean(); b_ = body[nb // 3:2 * nb // 3].mean(); c_ = body[2 * nb // 3:].mean()
    r = np.percentile(body, 90) - np.percentile(body, 10)
    f['razmah_tela_db'] = r
    f['tret1_db'] = a_ - b_; f['tret3_db'] = c_ - b_; f['tret3_minus_tret1'] = c_ - a_
    f['korr_gromk_vremya'] = np.corrcoef(tb, body)[0, 1] if nb > 3 else np.nan
    if r < 3:
        typ = 'rovnaya'
    elif c_ - a_ >= 3 and c_ >= b_ - 1:
        typ = 'narastanie'
    elif b_ - a_ >= 2 and b_ - c_ >= 2:
        typ = 'arka'
    elif a_ - c_ >= 3:
        typ = 'spad'
    elif c_ - a_ >= 1.5:
        typ = 'myagkij_rost'
    else:
        typ = 'volny'
    f['tip_arki'] = typ
    # концовка
    med = np.median(L)
    tail = L[-2:].mean() - med
    f['hvost_db'] = tail
    f['konec_tip'] = 'zatuhanie' if (L[-1] < med - 6 and L[-2] < med - 1.5) else ('obryv_tihij' if L[-1] < med - 6 else 'polnyj_do_konca')
    # тихая кода: последние 15 % тела против пика
    k = max(1, int(round(nb * 0.15)))
    f['koda_minus_pik_db'] = body[-k:].mean() - body.max()
    # провалы внутри (брейкдауны): окно на >=5 дБ ниже медианы соседей (2 слева, 2 справа), не в первых/последних 15 %
    pr = 0; prpos = []
    for i in range(2, n - 2):
        if 0.15 < t[i] < 0.9:
            nb_ = np.median([L[i - 2], L[i - 1], L[i + 1], L[i + 2]])
            if L[i] < nb_ - 5:
                pr += 1; prpos.append(t[i])
    f['provalov_5db'] = pr
    f['proval_poz'] = prpos[0] if prpos else np.nan
    # скачок вверх между соседними окнами (самый большой внутри)
    dL = np.diff(L)
    f['max_skachok_vverh_db'] = dL[1:-1].max() if n > 4 else np.nan
    f['max_skachok_vverh_poz'] = t[int(np.argmax(dL[1:-1])) + 2] if n > 4 else np.nan
    # яркость
    C = np.array(sm['centroid_okna_gc'], float)
    Cb = C[:nb]
    f['korr_yark_vremya'] = np.corrcoef(tb, Cb)[0, 1]
    f['korr_yark_gromk'] = np.corrcoef(body, Cb)[0, 1]
    f['yark_konec_k_nachalu'] = Cb[2 * nb // 3:].mean() / Cb[:max(1, nb // 3)].mean()
    A = np.array(sm['ataki_garmonich_okna'], float)[:nb]
    f['korr_ataki_vremya'] = np.corrcoef(tb, A)[0, 1] if A.std() > 0 else 0
    f['ataki_konec_k_nachalu'] = A[2 * nb // 3:].mean() / max(0.1, A[:max(1, nb // 3)].mean())
    f['ataki_garm_cv'] = A.std() / max(0.1, A.mean())
    # слои по стемам
    st = dv.get('stemy', {})
    act = {}
    for k_ in ['vocals', 'drums', 'bass', 'other']:
        if k_ in st and stem_share.get(k_, 0) >= 3.0:  # стем значим (>=3 % энергии)
            act[k_] = win_entry(st[k_]['gromkost_db_okna'])[:n]
    for k_, on in act.items():
        idx = np.where(on)[0]
        f['vhod_' + k_ + '_s'] = float(idx[0] * dv['okno_s']) if len(idx) else np.nan
        f['aktiven_' + k_ + '_dolya'] = on[:nb].mean()
    if act:
        lay = np.sum([on.astype(int) for on in act.values()], axis=0)[:nb]
        f['sloev_max'] = int(lay.max())
        f['sloev_start'] = int(lay[0])
        f['sloev_sr'] = lay.mean()
        full = np.where(lay == lay.max())[0]
        f['do_vseh_sloev_dolya'] = full[0] / max(1, nb - 1)
        f['smen_chisla_sloev'] = int(np.sum(np.diff(lay) != 0))
        f['sloev_konec'] = int(lay[-1])
        # порядок входа
        order = sorted([(f['vhod_' + k_ + '_s'], k_) for k_ in act if not np.isnan(f['vhod_' + k_ + '_s'])])
        f['pervyj_sloj'] = '+'.join(k_ for v, k_ in order if v == order[0][0]) if order else ''
    if 'vocals' in st and stem_share.get('vocals', 0) >= 3.0:
        V = np.array(st['vocals']['gromkost_db_okna'], float)[:nb]
        f['vokal_pik_poz'] = int(np.argmax(V)) / max(1, nb - 1)
        f['vokal_tret3_minus_tret1'] = V[2 * nb // 3:].mean() - V[:max(1, nb // 3)].mean()
        VA = np.array(st['vocals']['ataki_okna'], float)[:nb]
        f['vokal_ataki_v_s'] = st['vocals']['ataki_v_s']
    if 'drums' in st:
        D = np.array(st['drums']['gromkost_db_okna'], float)[:nb]
        f['drums_minus_smes_db'] = np.median(D) - np.median(body)
        f['drums_razmah_db'] = np.percentile(D, 90) - np.percentile(D, 10)
        f['drums_ataki_v_s'] = st['drums']['ataki_v_s']
    if 'other' in st:
        f['other_ataki_v_s'] = st['other']['ataki_v_s']
    if 'bass' in st:
        f['bass_ataki_v_s'] = st['bass']['ataki_v_s']
    return {k: (round(float(v), 4) if isinstance(v, (float, np.floating)) else v) for k, v in f.items()}


def puls_feats(txt):
    f = {}
    m = re.search(r'период ([\d.]+) с = ([\d.]+) в минуту \(сила автокорреляции ([\d.]+)\)', txt)
    if m:
        f['puls_period_s'] = float(m.group(1)); f['puls_v_min'] = float(m.group(2)); f['puls_sila'] = float(m.group(3))
    m = re.search(r'разброс периода ([\d.]+)%', txt)
    if m: f['puls_razbros_proc'] = float(m.group(1))
    m = re.search(r'контраст нижней полосы ([\d.]+)', txt)
    if m: f['puls_kontrast_niza'] = float(m.group(1))
    prof = {}
    for nm, key in [('низ', 'niz'), ('середина', 'ser'), ('верх', 'verh')]:
        m = re.search(nm + r' \([^)]*\)\s+((?:[\d.]+%\s*)+)', txt)
        if m:
            v = np.array([float(x) for x in re.findall(r'([\d.]+)%', m.group(1))])
            prof[key] = v
            f['puls_kontrast_' + key] = round(float(v.max() / v.min()), 3) if v.min() > 0 else np.nan
    if prof:
        f['puls_nesyot'] = max(prof, key=lambda k: prof[k].max() / max(1e-6, prof[k].min()))
    for a_, b_, key in [('низ', 'середина', 'niz_ser'), ('низ', 'верх', 'niz_verh'), ('середина', 'верх', 'ser_verh')]:
        m = re.search(a_ + r' \([^)]*\)\s+и ' + b_ + r' \([^)]*\)\s+([+-][\d.]+)', txt)
        if m: f['puls_korr_' + key] = float(m.group(1))
    m = re.search(r'ВЫВОД: ([^\n]+)', txt)
    if m: f['puls_vyvod'] = m.group(1)[:60]
    return f


def gem_feats(txt, dlit):
    f = {}
    m = re.search(r'ТИП: (.+)', txt); f['gem_tip'] = m.group(1).strip() if m else ''
    lines = re.findall(r'\[(\d+):(\d+)\] ([A-Z]+): (.*)', txt)
    if not lines:
        return f
    ts = np.array([int(a) * 60 + int(b) for a, b, _, _ in lines], float)
    roles = [r for _, _, r, _ in lines]
    f['gem_strok'] = len(lines)
    f['gem_vhod_s'] = ts[0]; f['gem_vhod_dolya'] = ts[0] / dlit
    f['gem_poslednyaya_dolya'] = ts[-1] / dlit
    f['gem_back_dolya'] = np.mean([r == 'BACK' for r in roles])
    sw = sum(1 for i in range(1, len(roles)) if roles[i] != roles[i - 1])
    f['gem_smen_lead_back_v_min'] = sw / (dlit / 60)
    g = np.diff(ts)
    if len(g) > 3:
        f['gem_shag_strok_med_s'] = np.median(g)
        f['gem_pauza_max_s'] = g.max()
        f['gem_pauza_max_poz'] = ts[int(np.argmax(g))] / dlit
        f['gem_pauz_15s'] = int(np.sum(g >= 15))
    wl = [len(x.split()) for *_, x in lines]
    f['gem_slov_v_stroke_med'] = np.median(wl)
    f['gem_slov'] = int(sum(wl))
    # плотность строк по третям
    t3 = dlit / 3
    c1 = np.sum(ts < t3); c3 = np.sum(ts >= 2 * t3)
    f['gem_stroki_tret3_k_tret1'] = c3 / max(1, c1)
    return {k: (round(float(v), 4) if isinstance(v, (float, np.floating)) else v) for k, v in f.items()}


rows = []; teksty = {}
for i, r in enumerate(rank):
    pk = r['papka']; P = B + pk + '/'
    f = {'papka': pk, 'mesto': int(r['mesto']) if r['mesto'].isdigit() else '', 'artist': r['artist'], 'trek': r['trek'],
         'bob': int(r['best_of_the_best']), 'doverie_lyubvi': r['doverie_lyubvi'], 'lyubov_ruchnaya': r['lyubov_ruchnaya'],
         'pozicii': r['pozicii'], 'ostrov': r['ostrov']}
    f['gruppa'] = 'dubl' if 'та же' in r['doverie_lyubvi'] else ('BoB' if f['bob'] else ('ruchn' if 'ручные' in r['doverie_lyubvi'] else 'tolko3359'))
    sv = json.load(open(P + 'SVODKA.json')); pz = sv.get('priznaki', {})
    dlit = sv['istochnik']['dlitelnost_s']
    f['dlit_s'] = dlit
    for k in ['fa_bpm_setki', 'fa_bpm_felt', 'fa_dolej_v_takte', 'fa_tonika', 'fa_lad', 'fa_lad_uverennost', 'fa_stroj_Gc',
              'voc_vibrato_Gc', 'voc_vibrato_glubina', 'voc_vibrato_dolya_not', 'voc_polifoniya', 'voc_registr',
              'voc_f0_mediana_Gc', 'voc_ambitus', 'fa_dzhitter_proc', 'fa_metr_neodnorodnost', 'fa_golos_dolya']:
        f[k] = pz.get(k)
    mr = mel.get(pk, {})
    f['mel_doverie'] = mr.get('doverie', ''); f['mel_istochnik'] = mr.get('mel_istochnik', ''); f['key'] = mr.get('key', '')
    f['mode'] = mr.get('mode', ''); f['lad_podtip'] = mr.get('lad_podtip', '')
    tonic = PC.get(f['key'].split(' ')[0]) if f['key'] else None
    sw_ = json.load(open(P + 'sverka_not.json'))
    f['sverka_doverie'] = (sw_.get('doverie') or '').split(':')[0]
    pr_ = sw_.get('pary', {}).get('sheetsage2 <путь> muscriptor_vokal_verh', {})
    f['sverka_ss_mus_proc'] = pr_.get('proc')
    # мелодия: sheetsage2 (время записи)
    ssv = notes_of(P + 'sheetsage2/melody_vocal.mid')
    src = 'vocal'
    if len(ssv) < 20:
        ssv = notes_of(P + 'sheetsage2/melody.mid'); src = 'melody'
    f['ss_src'] = src
    f.update(mel_feats(ssv, dlit, tonic, 'ss_'))
    cr = notes_of(P + 'crepe/melodiya.mid') if os.path.exists(P + 'crepe/melodiya.mid') else []
    f.update(mel_feats(cr, dlit, tonic, 'cr_'))
    mu = notes_of(P + 'muscriptor/vokal_large.mid') if os.path.exists(P + 'muscriptor/vokal_large.mid') else []
    f.update(mel_feats(mu, dlit, tonic, 'mu_'))
    if f['mel_istochnik'].startswith('partitura'):
        prn = notes_of(P + f['mel_istochnik'])
        f.update({k: v for k, v in mel_feats(prn, 0, tonic, 'pr_').items()})
    # движение
    st = json.load(open(P + 'stemy.json'))
    s4 = {k.replace('.wav', ''): v['dolya_energii_proc'] for k, v in st.get('htdemucs_4', {}).items()}
    s6 = st.get('htdemucs_6s', {})
    for k, v in s6.items():
        f['st6_' + k.replace('.wav', '') + '_en'] = v['dolya_energii_proc']
        f['st6_' + k.replace('.wav', '') + '_zv'] = v['zvuchit_proc_porog0.1']
    f['uvr_vokal_proc'] = st.get('_golos', {}).get('dolya_vokala_uvr_proc')
    f['est_golos'] = int(bool(st.get('_golos', {}).get('est_golos')))
    f.update(dviz_feats(json.load(open(P + 'dvizhenie.json')), s4))
    f.update(puls_feats(open(P + 'puls_i_roli.txt', encoding='utf-8').read()))
    pe = json.load(open(P + 'pereklichka.json'))
    pe = pe[0] if isinstance(pe, list) else pe
    for k, k2 in [('разделимость', 'pk_razdelimost'), ('переключений_в_мин', 'pk_perekl_min'), ('длина_хода_с', 'pk_hod_s'),
                  ('P_смены', 'pk_P_smeny'), ('вокала_%', 'pk_vokala_proc')]:
        f[k2] = pe.get(k)
    ml = json.load(open(P + 'melodicheskaya_logika.json')); ml = ml[0] if isinstance(ml, list) else ml
    for k, k2 in [('тема_3_15с', 'lg_tema'), ('раздел_15_45с', 'lg_razdel'), ('повтор_буквальный', 'lg_povtor_bukv'),
                  ('повтор_формы', 'lg_povtor_formy'), ('разных_центров', 'lg_centrov'), ('смен_центра', 'lg_smen_centra')]:
        f[k2] = ml.get(k)
    op = json.load(open(P + 'opisanie.json')); op = list(op.values())[0]
    for nm, pv in op.get('mtg_jamendo_instrument', []): f['ins_' + nm] = pv
    for nm, pv in op.get('mtg_jamendo_moodtheme', []): f['mood_' + nm] = pv
    g = op.get('genre_discogs400', [])
    f['zhanr1'] = g[0][0] if g else ''
    f['zhanry'] = '|'.join(x[0] for x in g[:4])
    # форма SheetSage2
    try:
        sl = [l.split('\t') for l in open(P + 'sheetsage2/structure.lab').read().strip().split('\n') if l.strip()]
        f['ss_forma'] = '-'.join(x[2][:2] for x in sl)
        f['ss_razdelov'] = len(sl)
        f['ss_intro_s'] = float(sl[0][1]) - float(sl[0][0]) if sl[0][2] == 'intro' else 0.0
        ch = [x for x in sl if x[2] == 'chorus']
        f['ss_pervyj_pripev_dolya'] = float(ch[0][0]) / dlit if ch else np.nan
        f['ss_pripev_dolya_vremeni'] = sum(float(x[1]) - float(x[0]) for x in ch) / dlit
        f['ss_est_bridge'] = int(any(x[2] == 'bridge' for x in sl))
        f['ss_est_outro'] = int(sl[-1][2] == 'outro')
        f['ss_inst_dolya'] = sum(float(x[1]) - float(x[0]) for x in sl if x[2] in ('inst', 'solo', 'instrumental', 'interlude')) / dlit
    except Exception as ex:
        pass
    # тексты
    tx = {}
    if os.path.exists(P + 'gemini/out_t0.txt'):
        g0 = open(P + 'gemini/out_t0.txt', encoding='utf-8').read()
        f.update(gem_feats(g0, dlit)); tx['gemini'] = g0
    for nm, fn in [('mf', 'standart_music_flamingo.json'), ('afn', 'standart_audio_flamingo_next.json')]:
        try:
            d_ = json.load(open(P + 'flamingo/' + fn)); tx[nm] = d_.get('trek') or ' '.join(str(v) for v in d_.values())
        except Exception:
            tx[nm] = ''
    teksty[pk] = tx
    rows.append(f)
    if i % 40 == 0: print(i, pk, file=sys.stderr)

keys = []
for r in rows:
    for k in r:
        if k not in keys: keys.append(k)
with open(OUT + 'features_new.csv', 'w', encoding='utf-8-sig', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=keys); w.writeheader(); w.writerows(rows)
json.dump(teksty, open(OUT + 'teksty.json', 'w', encoding='utf-8'), ensure_ascii=False)
print(len(rows), len(keys))
