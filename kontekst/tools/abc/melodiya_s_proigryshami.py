#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Мелодия трека из MusicXML: партия голоса + проигрыши из аккомпанемента там, где голос молчит.

Зачем (Laimis 06.11.2026, Amanda Lear «Follow Me»): одна партия голоса «рвётся». В этих нотах голос молчит
44 такта из 127 — вступление, ответы между фразами, проигрыши. Мелодию там ведёт аккомпанемент. Из него
в паузы голоса берётся верхний голос (правая рука).

python3 tools/abc/melodiya_s_proigryshami.py <файл.mxl> --golos P1 --akkomp P2 --temp 130 --out <папка> [--min-pauza 1.0]
Выход:
  <имя>_melodiya_polnaya.mid   — одна линия: голос + проигрыши (для слуха и сверки);
  <имя>_melodiya_2dorozhki.mid — дорожка 1 голос, дорожка 2 проигрыши (видно, что откуда; под V: Ins в ABC);
  <имя>_melodiya_polnaya.json  — такты, где вставлен аккомпанемент.
Проигрыш вставляется только в паузу голоса не короче --min-pauza долей. Ноты аккомпанемента обрезаются по краям паузы.
"""
import argparse, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from noty_iz_musicxml import otkryt, noty_partii
import mido

a = argparse.ArgumentParser()
a.add_argument('fayl'); a.add_argument('--golos', default='P1'); a.add_argument('--akkomp', default='P2')
a.add_argument('--temp', type=float, required=True); a.add_argument('--out', required=True)
a.add_argument('--min-pauza', type=float, default=1.0, help='минимальная пауза голоса в долях, куда вставлять проигрыш')
a.add_argument('--doley-v-takte', type=float, default=4.0)
g = a.parse_args()
root = otkryt(g.fayl)
gol = sorted(noty_partii(root, g.golos))
akk = sorted(noty_partii(root, g.akkomp))          # верхний голос созвучий
konec = max(t + d for t, d, _ in gol + akk)
# паузы голоса
pauzy, t_prev = [], 0.0
for t0, dl, v in gol:
    if t0 - t_prev >= g.min_pauza: pauzy.append((t_prev, t0))
    t_prev = max(t_prev, t0 + dl)
if konec - t_prev >= g.min_pauza: pauzy.append((t_prev, konec))
vstavki = []
for p0, p1 in pauzy:
    for t0, dl, v in akk:
        s, e = max(t0, p0), min(t0 + dl, p1)
        if e - s > 1e-6: vstavki.append([s, e - s, v])
# в одну линию: на одном времени оставить верхнюю
vstavki.sort(); lin = []
for n in vstavki:
    if lin and abs(lin[-1][0] - n[0]) < 1e-6:
        if n[2] > lin[-1][2]: lin[-1] = n
        continue
    if lin and lin[-1][0] + lin[-1][1] > n[0]: lin[-1][1] = n[0] - lin[-1][0]
    lin.append(n)

def dorozhka(noty, imya, kanal=0, programma=73):
    # голос — флейта (73), проигрыши — фортепиано (0) на своём канале: на слух видно, что откуда
    tr = mido.MidiTrack(); tr.append(mido.MetaMessage('track_name', name=imya))
    tr.append(mido.Message('program_change', channel=kanal, program=programma, time=0))
    sob = sorted([(t, 1, v) for t, d, v in noty] + [(t + d, 0, v) for t, d, v in noty], key=lambda e: (e[0], e[1]))
    tek = 0.0
    for t, vkl, v in sob:
        tr.append(mido.Message('note_on' if vkl else 'note_off', channel=kanal, note=int(v), velocity=80 if vkl else 0,
                               time=max(0, int(round((t - tek) * 480)))))
        tek = t
    return tr

os.makedirs(g.out, exist_ok=True)
baza = os.path.splitext(os.path.basename(g.fayl))[0]
for imya, dor in (('polnaya', [('golos+proigryshi', sorted(gol + lin))]),
                  ('2dorozhki', [('golos', gol), ('proigryshi_akkomp', lin)])):
    mf = mido.MidiFile(ticks_per_beat=480)
    t0 = mido.MidiTrack(); t0.append(mido.MetaMessage('set_tempo', tempo=int(60e6 / g.temp))); mf.tracks.append(t0)
    for i, (nm, nt) in enumerate(dor): mf.tracks.append(dorozhka(nt, nm, kanal=i, programma=73 if i == 0 else 0))
    mf.save(os.path.join(g.out, '%s_melodiya_%s.mid' % (baza, imya)))
takty = sorted({int(t // g.doley_v_takte) + 1 for t, _, _ in lin})
json.dump({'istochnik': os.path.basename(g.fayl), 'golos': g.golos, 'akkomp': g.akkomp, 'temp': g.temp,
           'not_golosa': len(gol), 'not_vstavleno': len(lin), 'pauz_golosa': len(pauzy),
           'takty_so_vstavkoy': takty}, open(os.path.join(g.out, baza + '_melodiya_polnaya.json'), 'w'),
          ensure_ascii=False, indent=1)
print('голос %d нот, вставлено из аккомпанемента %d нот в %d пауз, тактов со вставкой %d' % (len(gol), len(lin), len(pauzy), len(takty)))
