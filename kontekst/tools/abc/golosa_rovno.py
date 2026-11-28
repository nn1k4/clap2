#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Три голоса Swingle Singers на РОВНОЙ сетке восьмых — рецепт, подтверждённый ухом Laimis
02.11.2026 («вот именно так и звучит оригинал»).

Ключевое: запись идёт РОВНЫМ темпом, без рубато. Карта времени из DTW по транскрипции
давала «дыхание», которого в записи нет, — это были ошибки транскрипции, а не исполнение.
Все ноты аккомпанемента одной длины, стаккато, строгое чередование без наложений:
мужские dum на восьмых 0,3,4,7 такта 4/4; женские tu на остальных.

Исходник: js-bach-largo-from-the-harpsichord-concerto-no5-trumpet.mxl
  P1 Cornet or Trumpet  -> солистка (Кристиана Легран), +3 полутона (B♭ -> D♭)
  P2 Keyboard as strings -> женские tu, ВСЕ ноты созвучий
  P3 Bass guitar         -> мужские dum
"""
import argparse, collections, importlib.util
import mido

def main():
    a = argparse.ArgumentParser()
    a.add_argument('--partitura', required=True)
    a.add_argument('--vyhod', required=True)
    a.add_argument('--vosmyh', type=int, default=168, help='всего восьмых (21 такт x 8)')
    a.add_argument('--nachalo', type=float, default=0.6, help='секунда первой ноты')
    a.add_argument('--konec', type=float, default=180.4)
    a.add_argument('--sdvig', type=int, default=3, help='полутонов (B♭ -> D♭)')
    a.add_argument('--stakkato', type=float, default=0.5396, help='длина нот аккомпанемента, с')
    a.add_argument('--bez-solistki', action='store_true')
    g = a.parse_args()

    sp = importlib.util.spec_from_file_location('mx', 'noty_iz_musicxml.py')
    mx = importlib.util.module_from_spec(sp); sp.loader.exec_module(mx)
    root = mx.otkryt(g.partitura)
    solo = mx.noty_partii(root, 'P1')
    bas  = mx.noty_partii(root, 'P3')
    zhen = mx.noty_partii(root, 'P2', vse=True)

    SHAG = (g.konec - g.nachalo) / g.vosmyh        # секунд на восьмую
    TPB = 480                                       # одна восьмая = ровно 480 тиков
    TEMPO = int(round(SHAG * 1e6))                  # и ровно SHAG секунд
    DL = int(round(g.stakkato / SHAG * TPB))

    mf = mido.MidiFile(ticks_per_beat=TPB)
    sl = mido.MidiTrack(); mf.tracks.append(sl)
    sl.append(mido.MetaMessage('set_tempo', tempo=TEMPO))
    tr = [mido.MidiTrack() for _ in range(3)]
    for i, (ch, prog, imya) in enumerate(((0, 54, 'solistka'), (1, 53, 'bas_dum'), (2, 52, 'zhenskie_tu'))):
        tr[i].append(mido.MetaMessage('track_name', name=imya))
        tr[i].append(mido.Message('program_change', channel=ch, program=prog))
        mf.tracks.append(tr[i])

    m_po, z_po = collections.defaultdict(list), collections.defaultdict(list)
    for t0, dl, v in bas:  m_po[int(round(t0 * 2))].append(v + g.sdvig)
    for t0, dl, v in zhen: z_po[int(round(t0 * 2))].append(v + g.sdvig)

    sb, sz, st = [], [], collections.Counter()
    for k in range(g.vosmyh):
        t0 = k * TPB
        if m_po.get(k):                              # мужские имеют приоритет: не наслаиваются
            for v in m_po[k]: sb += [(t0, 1, v), (t0 + DL, 0, v)]
            st['dum'] += 1
        elif z_po.get(k):
            for v in z_po[k]: sz += [(t0, 1, v), (t0 + DL, 0, v)]
            st['tu'] += 1
        else:
            st['пусто'] += 1
    ss = []
    if not g.bez_solistki:
        for t0, dl, v in solo:                       # доля партитуры = 2 восьмых; длительности свои
            n0 = int(round(t0 * 2 * TPB))
            n1 = n0 + max(60, int(round(dl * 2 * TPB)) - 20)
            ss += [(n0, 1, v + g.sdvig), (n1, 0, v + g.sdvig)]

    def zapis(t, sob, ch, gr):
        sob.sort(key=lambda e: (e[0], e[1])); tek = 0
        for x, vkl, v in sob:
            t.append(mido.Message('note_on' if vkl else 'note_off', channel=ch, note=int(v),
                                  velocity=gr if vkl else 0, time=max(0, x - tek)))
            tek = x
    zapis(tr[0], ss, 0, 110); zapis(tr[1], sb, 1, 100); zapis(tr[2], sz, 2, 85)
    mf.save(g.vyhod)
    print('%s: солистка %d, dum %d, tu %d, пустых восьмых %d'
          % (g.vyhod, len(ss) // 2, st['dum'], st['tu'], st['пусто']))
    print('шаг восьмой %.4f с (темп %.2f), стаккато %d тиков = %.4f с, длина %.1f с'
          % (SHAG, 60 / SHAG, DL, DL / TPB * SHAG, mido.MidiFile(g.vyhod).length))

if __name__ == '__main__':
    main()
