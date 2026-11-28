#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Озвучить отдельные партии аранжировки на временах записи — чтобы проверить их ухом.

Каждая партия идёт своей дорожкой со своим тембром и громкостью. Времена берутся
из карты «доля партитуры -> секунда записи», снятой выравниванием по ведущей линии,
поэтому партии звучат с тем же рубато, что и запись.
"""
import argparse, importlib.util
import numpy as np, mido

TEMBRY = {'hor': 52, 'oohs': 53, 'golos': 54, 'bas_schipok': 32,
          'kontrabas': 43, 'truba': 56, 'sax': 65, 'fortepiano': 0}

def main():
    a = argparse.ArgumentParser()
    a.add_argument('--partitura', required=True)
    a.add_argument('--karta', required=True)
    a.add_argument('--golos', action='append', required=True,
                   help='партия:тембр:громкость:сдвиг[:vse], напр. P3:oohs:110:3')
    a.add_argument('--vyhod', required=True)
    a.add_argument('--konec', type=float, default=180.4)
    a.add_argument('--tolko-vosmye', help='оставить ноты только на этих восьмых такта, напр. 1,2,5,6')
    a.add_argument('--obrezat', type=float, help='обрезать длительность до стольких долей')
    a.add_argument('--dlina-sek', type=float, help='ВСЕ ноты ровно такой длины в секундах (стаккато)')
    g = a.parse_args()
    sp = importlib.util.spec_from_file_location('mx', 'noty_iz_musicxml.py')
    mx = importlib.util.module_from_spec(sp); sp.loader.exec_module(mx)
    root = mx.otkryt(g.partitura)
    kd = np.loadtxt(g.karta)
    TPB, TEMP = 480, 120.0          # 1 доля MIDI = 0.5 с
    mf = mido.MidiFile(ticks_per_beat=TPB)
    sl = mido.MidiTrack(); mf.tracks.append(sl)
    sl.append(mido.MetaMessage('set_tempo', tempo=int(60e6 / TEMP)))
    for k, opis in enumerate(g.golos):
        ch = opis.split(':')
        pid, tembr = ch[0], ch[1]
        gromk = int(ch[2]) if len(ch) > 2 else 100
        sdvig = int(ch[3]) if len(ch) > 3 else 0
        vse = 'vse' in ch
        n = mx.noty_partii(root, pid, vse=vse)
        if g.tolko_vosmye:
            razr = {int(x) for x in g.tolko_vosmye.split(',')}
            n = [x for x in n if round((x[0] % 4.0) * 2) % 8 in razr]
        if g.obrezat:
            n = [[t0, min(dl, g.obrezat), v] for t0, dl, v in n]
        tr = mido.MidiTrack(); mf.tracks.append(tr)
        tr.append(mido.Message('program_change', channel=k, program=TEMBRY.get(tembr, 53)))
        sob = []
        for t0, dl, v in n:
            s0 = float(np.interp(t0, kd[:, 0], kd[:, 1]))
            if g.dlina_sek:
                s1 = s0 + g.dlina_sek
            else:
                s1 = float(np.interp(t0 + dl, kd[:, 0], kd[:, 1]))
                if s1 <= s0: s1 = s0 + 0.1
            sob.append((s0, 1, v + sdvig)); sob.append((min(s1, g.konec), 0, v + sdvig))
        sob.sort(key=lambda e: (e[0], e[1]))
        tek = 0.0
        for s, vkl, v in sob:
            tr.append(mido.Message('note_on' if vkl else 'note_off', channel=k,
                                   note=int(v), velocity=gromk if vkl else 0,
                                   time=max(0, int(round((s - tek) * 2 * TPB)))))
            tek = s
        print('%s: %d нот, тембр %s, сдвиг %+d, звучит %d-%d'
              % (pid, len(n), tembr, sdvig,
                 min(x[2] for x in n) + sdvig, max(x[2] for x in n) + sdvig))
    mf.save(g.vyhod); print('MIDI:', g.vyhod)

if __name__ == '__main__':
    main()
