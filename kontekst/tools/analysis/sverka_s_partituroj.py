#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""СВЕРКА СПЕТОГО С ПАРТИТУРОЙ: какие ноты строки Vocal дубль спел, в каком темпе и с какого места ушёл.

26.11.2026, Pie Jesu. До сих пор дубли мерились только по средней высоте голоса — это не говорит, поёт ли модель
партитуру. Здесь кривая высоты голоса (SwiftF0, manera_golosa.py --krivaya) выравнивается с нотами партитуры
(DTW по высоте, с допуском на октаву) и считается:
  * доля нот, спетых в пределах полутона (и отдельно — на октаву ниже/выше);
  * где в дубле кончилась партитура (дальше модель поёт своё) и во сколько раз медленнее/быстрее темп;
  * части партитуры, где совпадение плохое.
YuE2 и ACE поют на октаву ниже записанного: --sdvig -12.

    python3 sverka_s_partituroj.py score.abc krivaya.npz --sdvig -12 [--out otchet.json]
"""
import argparse, json, re
import numpy as np

SHAG = 0.1                                               # секунд на точку


def noty_iz_abc(abc, sdvig):
    """[(начало_с, конец_с, midi, часть)] строки Vocal; темп Q:, размеры inline [M:] и отдельной строкой M:."""
    q = re.search(r'^Q:1/4=(\d+)', abc, re.M); bpm = float(q.group(1))
    l32 = 60.0 / bpm / 8
    kl = re.search(r'^K:(\S+)', abc, re.M).group(1)
    flats = {'C': '', 'F': 'B', 'Bb': 'BE', 'Eb': 'BEA', 'Ab': 'BEAD', 'G': '', 'D': '', 'A': ''}.get(kl, '')
    sharps = {'G': 'F', 'D': 'FC', 'A': 'FCG'}.get(kl, '')
    base = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
    out = []; t = 0.0; vok = False; chast = None; tie = False
    for l in abc.split('\n'):
        if l.startswith('% '): chast = l[2:].strip(); continue
        if l.startswith('V: Vocal') and 'clef' not in l: vok = True; continue
        if l.startswith('V:'): vok = False; continue
        if re.match(r'^[A-Za-z]:', l) or not vok: continue
        l = re.sub(r'"[^"]*"', '', re.sub(r'\[M:[^\]]*\]', '', l))
        for m in re.finditer(r'([\^_=]*)([A-Ga-gz])([,\']*)(\d+)(-?)', l):
            zn, b, okt, d, tt = m.groups(); d = int(d) * l32
            if b == 'z': t += d; tie = False; continue
            B = b.upper()
            alt = {'^': 1, '_': -1, '=': 0}[zn] if zn else (-1 if B in flats else (1 if B in sharps else 0))
            o = (5 if b.islower() else 4) + okt.count("'") - okt.count(',')
            h = 12 * (o + 1) + base[B] + alt + sdvig
            if tie and out: out[-1][1] = t + d
            else: out.append([t, t + d, h, chast])
            t += d; tie = tt == '-'
    return out, t


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('abc'); ap.add_argument('krivaya'); ap.add_argument('--sdvig', type=int, default=-12)
    ap.add_argument('--out')
    a = ap.parse_args()
    noty, dl = noty_iz_abc(open(a.abc, encoding='utf-8').read(), a.sdvig)
    k = np.load(a.krivaya); t, hz = k['t'], k['hz']
    # кривая дубля → по 0.1 с: медиана MIDI среди звучащих кадров, иначе NaN
    T = np.arange(0, t[-1], SHAG); dub = np.full(len(T), np.nan)
    midi = np.where(hz > 0, 69 + 12 * np.log2(np.maximum(hz, 1e-6) / 440.0), np.nan)
    idx = np.searchsorted(t, T)
    for i in range(len(T) - 1):
        s = midi[idx[i]:idx[i + 1]]; s = s[~np.isnan(s)]
        if len(s) >= 2: dub[i] = np.median(s)
    # партитура → по 0.1 с: высота ноты или NaN (пауза)
    P = np.full(int(dl / SHAG) + 1, np.nan)
    for n0, n1, h, _ in noty: P[int(n0 / SHAG):max(int(n0 / SHAG) + 1, int(n1 / SHAG))] = h
    pi = np.where(~np.isnan(P))[0]; di = np.where(~np.isnan(dub))[0]
    x = P[pi]; y = dub[di]
    # DTW по звучащим точкам; стоимость — расстояние высоты с учётом октавы (октава дешевле, но не бесплатна)
    def c(u, v):
        r = abs(u - v); return min(r, abs(r - 12) + 1.5, abs(r - 24) + 3)
    n, mlen = len(x), len(y)
    D = np.full((n + 1, mlen + 1), np.inf); D[0, :] = 0                     # начало в дубле — где угодно
    for i in range(1, n + 1):
        xi = x[i - 1]
        r = np.abs(y - xi); cost = np.minimum(np.minimum(r, np.abs(r - 12) + 1.5), np.abs(r - 24) + 3)
        prev = D[i - 1]
        for j in range(1, mlen + 1):
            D[i, j] = cost[j - 1] + min(prev[j - 1], prev[j], D[i, j - 1])
    j_end = int(np.argmin(D[n, 1:])) + 1
    # обратный проход
    i, j = n, j_end; put = []
    while i > 0 and j > 0:
        put.append((i - 1, j - 1))
        m = min(D[i - 1, j - 1], D[i - 1, j], D[i, j - 1])
        if m == D[i - 1, j - 1]: i, j = i - 1, j - 1
        elif m == D[i - 1, j]: i -= 1
        else: j -= 1
    put.reverse()
    # по нотам: медиана спетого на точках ноты
    sopost = {}
    for pi_, dj in put: sopost.setdefault(pi_, []).append(y[dj])
    tochka_noty = {}
    for k_, (n0, n1, h, ch) in enumerate(noty):
        for p in range(int(n0 / SHAG), max(int(n0 / SHAG) + 1, int(n1 / SHAG))): tochka_noty[p] = k_
    po_note = {}
    for ii, p in enumerate(pi):
        if ii in sopost and p in tochka_noty: po_note.setdefault(tochka_noty[p], []).extend(sopost[ii])
    tochno = okt = mimo = 0; po_chastyam = {}
    for k_, vals in po_note.items():
        h = noty[k_][2]; v = float(np.median(vals)); r = v - h
        if abs(r) <= 1: tochno += 1; res = 'точно'
        elif min(abs(r - 12), abs(r + 12)) <= 1: okt += 1; res = 'октава'
        else: mimo += 1; res = 'мимо'
        ch = noty[k_][3]; po_chastyam.setdefault(ch, []).append(res == 'точно')
    vsego = len(noty)
    t_dub_nach = float(T[di[put[0][1]]]); t_dub_kon = float(T[di[put[-1][1]]])
    t_par_nach = noty[0][0]
    otch = {'not_v_partiture': vsego, 'speto_tochno': tochno, 'na_oktavu': okt, 'mimo': mimo,
            'dolya_tochno': round(tochno / vsego, 3),
            'partitura_s': round(dl, 1), 'dubl_s': round(float(t[-1]), 1),
            'partitura_v_duble_s': [round(t_dub_nach, 1), round(t_dub_kon, 1)],
            'temp_dublya_k_partiture': round((t_dub_kon - t_dub_nach) / max(1e-6, noty[-1][1] - t_par_nach), 2),
            'posle_partitury_s': round(float(t[-1]) - t_dub_kon, 1),
            'tochno_po_chastyam': [(ch, round(sum(v) / len(v), 2)) for ch, v in po_chastyam.items()]}
    print(json.dumps(otch, ensure_ascii=False))
    if a.out: json.dump(otch, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
