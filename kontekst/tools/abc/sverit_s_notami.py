#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Полная сверка партитуры (MIDI мелодии из ABC) с нотами-эталоном: нота в ноту.

    python3 sverit_s_notami.py ПАРТИТУРА.mid ЭТАЛОН.mid [--temp-p 103] [--temp-e 106] [--metr-p 4] [--metr-e 2]

Выравнивание по последовательности высот (difflib, высоты приведены к общей октаве по медиане разницы).
Для каждой пары: совпала ли высота точно, длительность (в долях своего темпа) равна / вдвое / иначе.
Непарные ноты — с тактом в обоих файлах. Ноты — свидетель, не эталон (память noty-priblizitelnye-doverie-meryat)."""
import argparse, difflib, collections, mido, numpy as np
NM = ['C','C#','D','Eb','E','F','F#','G','Ab','A','Bb','B']
def nm(h): return NM[h % 12] + str(h // 12 - 1)
def noty(p):
    m = mido.MidiFile(p); sec = 0; on = {}; out = []; tempo = 500000
    for e in mido.merge_tracks(m.tracks):
        sec += mido.tick2second(e.time, m.ticks_per_beat, tempo)
        if e.type == 'set_tempo': tempo = e.tempo
        if e.type == 'note_on' and e.velocity > 0: on[e.note] = sec
        elif e.type in ('note_off', 'note_on') and e.note in on: out.append((on.pop(e.note), sec, e.note))
    return sorted(out)
a = argparse.ArgumentParser(); a.add_argument('p'); a.add_argument('e')
a.add_argument('--temp-p', type=float, default=103); a.add_argument('--temp-e', type=float, default=106)
a.add_argument('--metr-p', type=int, default=4); a.add_argument('--metr-e', type=int, default=2)
g = a.parse_args()
P = noty(g.p); E = noty(g.e); bp = 60 / g.temp_p; be = 60 / g.temp_e
pv = [x[2] for x in P]; ev = [x[2] for x in E]
# сдвиг октавы по лучшему совпадению классов высоты
sm0 = difflib.SequenceMatcher(None, [h % 12 for h in pv], [h % 12 for h in ev], autojunk=False)
raz = [pv[i + k] - ev[j + k] for i, j, n in sm0.get_matching_blocks() for k in range(n)]
sdv = int(round(np.median(raz) / 12)) * 12 if raz else 0
sm = difflib.SequenceMatcher(None, pv, [h + sdv for h in ev], autojunk=False)
pary = [(i + k, j + k) for i, j, n in sm.get_matching_blocks() for k in range(n)]
dl = collections.Counter()
for i, j in pary:
    r = ((P[i][1] - P[i][0]) / bp) / max(1e-9, (E[j][1] - E[j][0]) / be)
    dl['равна' if 0.8 <= r <= 1.25 else 'вдвое короче' if 0.4 <= r < 0.8 else 'вдвое длиннее' if 1.25 < r <= 2.5 else 'иначе'] += 1
takt = lambda t, b, m: int(t / b // m) + 1
print('партитура: %d нот | эталон: %d нот | сдвиг октавы эталона %+d' % (len(P), len(E), sdv))
print('совпало нота в ноту (высота точно, по порядку): %d — %.0f%% партитуры, %.0f%% эталона'
      % (len(pary), 100 * len(pary) / len(P), 100 * len(pary) / len(E)))
print('длительность у совпавших:', dict(dl))
print('\nрасхождения (такт партитуры / такт эталона):')
for op, i1, i2, j1, j2 in sm.get_opcodes():
    if op == 'equal': continue
    tp = takt(P[min(i1, len(P) - 1)][0], bp, g.metr_p); te = takt(E[min(j1, len(E) - 1)][0], be, g.metr_e)
    x = ' '.join(nm(P[k][2]) for k in range(i1, i2)); y = ' '.join(nm(E[k][2] + sdv) for k in range(j1, j2))
    print('  т.%3d / т.%3d  %-7s партитура: %-28s эталон: %s' % (tp, te, op, x[:28], y[:60]))
