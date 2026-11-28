#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Поставить подлинные высоты партитуры на реальные времена записи.

Вход: партия MusicXML (точные высоты и ритм, но свой темп) и MIDI транскрипции
записи (точные времена, но высоты путают голоса). DTW по высотам даёт монотонное
соответствие, после чего каждая нота партитуры получает время из записи.
Так мелодия остаётся подлинной, а ритм — исполнительским.
"""
import argparse, sys
import numpy as np
import mido

def noty_iz_midi(put):
    m = mido.MidiFile(put); tpb = m.ticks_per_beat; out = []
    for t in m.tracks:
        tempo = 500000; sec = 0.0; zhiv = {}
        for e in t:
            sec += mido.tick2second(e.time, tpb, tempo)
            if e.type == 'set_tempo': tempo = e.tempo
            elif e.type == 'note_on' and e.velocity > 0: zhiv.setdefault(e.note, []).append(sec)
            elif e.type in ('note_off',) or (e.type == 'note_on' and e.velocity == 0):
                if zhiv.get(e.note):
                    t0 = zhiv[e.note].pop(0)
                    if sec > t0: out.append([t0, sec, e.note])
    return sorted(out, key=lambda n: n[0])

def dtw(a, b, shtraf_okt=3.0):
    """Монотонное соответствие последовательностей высот. Возвращает пары (i, j)."""
    na, nb = len(a), len(b)
    C = np.empty((na, nb), dtype=np.float32)
    A = np.asarray(a, dtype=np.float32)[:, None]
    B = np.asarray(b, dtype=np.float32)[None, :]
    d = np.abs(A - B)
    # нота, совпавшая по классу высоты но на октаву ниже — почти совпадение
    C = np.minimum(d, shtraf_okt + np.abs(d - 12)) 
    D = np.full((na + 1, nb + 1), np.inf, dtype=np.float32); D[0, 0] = 0
    for i in range(1, na + 1):
        Dm1 = D[i - 1]; Di = D[i]
        ci = C[i - 1]
        for j in range(1, nb + 1):
            Di[j] = ci[j - 1] + min(Dm1[j - 1], Dm1[j], Di[j - 1])
    put, i, j = [], na, nb
    while i > 0 and j > 0:
        put.append((i - 1, j - 1))
        k = int(np.argmin([D[i - 1, j - 1], D[i - 1, j], D[i, j - 1]]))
        if k == 0: i -= 1; j -= 1
        elif k == 1: i -= 1
        else: j -= 1
    put.reverse()
    return put, float(D[na, nb] / len(put))

def main():
    a = argparse.ArgumentParser()
    a.add_argument('--partitura', required=True, help='MusicXML или .mxl')
    a.add_argument('--partiya', default='P1')
    a.add_argument('--zapis', required=True, help='MIDI транскрипции записи')
    a.add_argument('--sdvig', type=int, default=0, help='полутонов к высотам партитуры')
    a.add_argument('--vyhod', required=True, help='MIDI на выход')
    a.add_argument('--konec', type=float, default=None, help='длина записи, с')
    a.add_argument('--temp-partitury', type=float, default=30.0, help='четверть = N в исходной партитуре')
    a.add_argument('--karta-out', help='сохранить карту «доля партитуры -> секунда записи» (tsv)')
    a.add_argument('--karta-in', help='взять готовую карту (для других партий той же партитуры)')
    g = a.parse_args()
    sys.path.insert(0, 'abc')
    import importlib.util
    sp = importlib.util.spec_from_file_location('mx', 'noty_iz_musicxml.py')
    mx = importlib.util.module_from_spec(sp); sp.loader.exec_module(mx)
    nota = mx.noty_partii(mx.otkryt(g.partitura), g.partiya)
    for x in nota: x[2] += g.sdvig
    zap = noty_iz_midi(g.zapis)
    print('партитура: %d нот (%.1f долей), запись: %d нот (%.1f с)'
          % (len(nota), nota[-1][0] + nota[-1][1], len(zap), zap[-1][1]))
    if g.karta_in:
        kd = np.loadtxt(g.karta_in)
        t = np.interp([x[0] for x in nota], kd[:, 0], kd[:, 1])
        print('карта взята из %s (%d точек)' % (g.karta_in, len(kd)))
    else:
        pary, cena = dtw([x[2] for x in nota], [x[2] for x in zap])
        print('DTW: пар %d, средняя цена %.3f полутона' % (len(pary), cena))
        # время каждой ноты партитуры = медиана времён сопоставленных нот записи
        vrem = [[] for _ in nota]
        for i, j in pary: vrem[i].append(zap[j][0])
        t = np.array([np.median(v) if v else np.nan for v in vrem])
        ok = ~np.isnan(t)
        t = np.interp(np.arange(len(t)), np.flatnonzero(ok), t[ok])
        if g.karta_out:
            d = np.array([[nota[i][0], t[i]] for i in range(len(t))])
            # монотонная по доле карта
            d = d[np.argsort(d[:, 0])]
            np.savetxt(g.karta_out, d, fmt='%.4f', delimiter='\t')
            print('карта: %s (%d точек)' % (g.karta_out, len(d)))
    for i in range(1, len(t)):
        if t[i] <= t[i - 1] + 0.08: t[i] = t[i - 1] + 0.08
    konec = g.konec if g.konec else zap[-1][1]
    tpb = 480; TEMP = 120.0                       # 1 доля = 0.5 с
    mf = mido.MidiFile(ticks_per_beat=tpb); tr = mido.MidiTrack(); mf.tracks.append(tr)
    tr.append(mido.MetaMessage('set_tempo', tempo=int(60e6 / TEMP)))
    dliny_part = nota[-1][0] + nota[-1][1]
    rast = (konec / (dliny_part * 60.0 / g.temp_partitury))
    print('растяжка партитуры в темп записи: %.3f' % rast)
    tek = 0.0
    for i, (t0, dl, v) in enumerate(nota):
        n0 = t[i]
        n1 = t[i + 1] if i + 1 < len(nota) else konec
        # длительность: доля исходной длительности от промежутка до следующей ноты
        dost = max(0.0, n1 - n0)
        # своя длительность ноты в секундах, растянутая в темп записи
        svoya = dl * (60.0 / g.temp_partitury) * rast
        dlina = min(dost, max(0.05, svoya * 1.25))
        tr.append(mido.Message('note_on', note=int(v), velocity=80,
                               time=max(0, int(round((n0 - tek) * 2 * tpb)))))
        tr.append(mido.Message('note_off', note=int(v), velocity=0,
                               time=int(round(dlina * 2 * tpb))))
        tek = n0 + dlina
    mf.save(g.vyhod)
    print('выход: %s (%d нот, %.1f с)' % (g.vyhod, len(nota), tek))

if __name__ == '__main__':
    main()
