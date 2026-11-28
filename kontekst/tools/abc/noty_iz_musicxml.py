#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Ноты одной партии MusicXML -> MIDI и список (доля, высота, длительность).

Учитывает transpose (транспонирующие инструменты: сопрано-саксофон звучит
большой секундой ниже написанного), divisions, аккорды (<chord/>), тай и паузы.
Высоты печатаются ЗВУЧАЩИЕ.
"""
import argparse, sys, zipfile, os
import xml.etree.ElementTree as ET

SHAG = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}

def otkryt(put):
    if put.lower().endswith('.mxl'):
        z = zipfile.ZipFile(put)
        imya = next(n for n in z.namelist()
                    if n.lower().endswith(('.xml', '.musicxml')) and 'META-INF' not in n)
        return ET.fromstring(z.read(imya))
    return ET.parse(put).getroot()

def noty_partii(root, pid, verh_golos=True, vse=False):
    part = next((p for p in root.findall('part') if p.get('id') == pid), None)
    if part is None: raise SystemExit('нет партии ' + pid)
    div, tr = 1, 0
    noty = []           # (dolya_nachala, dlitelnost_v_dolyah, vysota)
    pos = 0.0           # в делениях
    for m in part.findall('measure'):
        for e in m:
            if e.tag == 'attributes':
                d = e.findtext('divisions')
                if d: div = int(d)
                t = e.find('transpose')
                if t is not None: tr = int(t.findtext('chromatic') or 0)
            elif e.tag == 'backup':
                pos -= float(e.findtext('duration') or 0)
            elif e.tag == 'forward':
                pos += float(e.findtext('duration') or 0)
            elif e.tag == 'note':
                dur = float(e.findtext('duration') or 0)
                akkord = e.find('chord') is not None
                if akkord: pos -= poslednyaya_dur
                p = e.find('pitch')
                if p is None:                       # пауза
                    noty.append((pos / div, dur / div, None))
                else:
                    v = (int(p.findtext('octave')) + 1) * 12 + SHAG[p.findtext('step')] \
                        + int(p.findtext('alter') or 0) + tr
                    tie_stop = any(t.get('type') == 'stop' for t in e.findall('tie'))
                    noty.append((pos / div, dur / div, v, akkord, tie_stop))
                poslednyaya_dur = dur
                pos += dur
    # склеить тай, убрать паузы, при аккорде оставить верхний (или нижний) голос
    out = []
    for n in noty:
        if len(n) == 3: continue                    # пауза
        t0, dl, v, akkord, tie_stop = n
        if akkord and out:
            if vse:
                out.append([t0, dl, v]); continue
            if (verh_golos and v > out[-1][2]) or (not verh_golos and v < out[-1][2]):
                out[-1] = [t0, dl, v]
            continue
        if tie_stop and out and out[-1][2] == v and abs(out[-1][0] + out[-1][1] - t0) < 1e-6:
            out[-1][1] += dl; continue
        out.append([t0, dl, v])
    return out

def main():
    a = argparse.ArgumentParser()
    a.add_argument('fayl'); a.add_argument('--partiya', default='P1')
    a.add_argument('--midi'); a.add_argument('--temp', type=float, default=30.0)
    a.add_argument('--sdvig', type=int, default=0, help='полутонов транспозиции на выходе')
    a.add_argument('--nizhniy', action='store_true', help='в созвучиях брать нижний голос')
    a.add_argument('--vse', action='store_true', help='оставить ВСЕ ноты созвучий (многоголосие)')
    a.add_argument('--spisok', action='store_true')
    g = a.parse_args()
    root = otkryt(g.fayl)
    n = noty_partii(root, g.partiya, verh_golos=not g.nizhniy, vse=g.vse)
    for x in n: x[2] += g.sdvig
    vys = [x[2] for x in n]
    print('партия %s: нот %d, долей %.1f (= %.1f с при четверти=%g)'
          % (g.partiya, len(n), n[-1][0] + n[-1][1], (n[-1][0] + n[-1][1]) * 60 / g.temp, g.temp))
    print('звучащие высоты: %d-%d, медиана %d' % (min(vys), max(vys), sorted(vys)[len(vys) // 2]))
    import collections
    kl = collections.Counter(v % 12 for v in vys)
    IM = ['C', 'C#', 'D', 'Eb', 'E', 'F', 'F#', 'G', 'Ab', 'A', 'Bb', 'B']
    print('классы высот:', ', '.join('%s:%d' % (IM[k], c) for k, c in kl.most_common()))
    if g.spisok:
        for t0, dl, v in n: print('  %7.2f  %5.2f  %3d' % (t0, dl, v))
    if g.midi:
        import mido
        tpb = 480
        mf = mido.MidiFile(ticks_per_beat=tpb); tr = mido.MidiTrack(); mf.tracks.append(tr)
        tr.append(mido.MetaMessage('set_tempo', tempo=int(60e6 / g.temp)))
        sob = []
        for t0, dl, v in n:
            sob.append((t0, 1, v)); sob.append((t0 + dl, 0, v))
        sob.sort(key=lambda e: (e[0], e[1]))
        tek = 0.0
        for t0, vkl, v in sob:
            tr.append(mido.Message('note_on' if vkl else 'note_off', note=int(v),
                                   velocity=80 if vkl else 0,
                                   time=max(0, int(round((t0 - tek) * tpb)))))
            tek = t0
        mf.save(g.midi); print('MIDI:', g.midi)

if __name__ == '__main__':
    main()
