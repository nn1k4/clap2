#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ПАРТИТУРА YuE2 ИЗ ХОРОВОЙ MusicXML (ноты, слова, аккорды — из партитуры; время — под запись).

22.11.2026, Pie Jesu (партитура от Laimis). Ведущая линия и слоги — vedushchaya_liniya_mxl.py; аккорды — из партий
переложения оркестра (chordify по долям); части — по тому, кто поёт (первая партия → verse, хор → chorus); время
растягивается кусочно-линейно под запись: вход голоса --vhod-zapis с, конец — --konec-zapis с.
Сборка — sobrat_partituru.py (законы диалекта YuE2 там).

    python3 partitura_yue2_iz_mxl.py partitura.mxl --vyhod <папка> --partii Soprano,Women,Men --akkordy "Piano Reduction" \
        --vhod-zapis 20 --konec-zapis 216.4 --tolko-pervaya-s 151.5 --kluch F --sdvig 12
"""
import argparse, json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import vedushchaya_liniya_mxl as V


def karta(s):
    mm = s.metronomeMarkBoundaries()
    def v_sek(q):
        t = 0.0
        for a, b, mark in mm:
            spd = 60.0 / mark.getQuarterBPM()
            if q >= b: t += (b - a) * spd
            else: t += max(0.0, q - a) * spd; break
        return t
    return v_sek


def akkord_imya(ch):
    try:
        r = ch.root().name.replace('-', 'b'); q = ch.quality
        return '%s:%s' % (r, 'min' if q == 'minor' else 'maj')
    except Exception:
        return 'N'


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('mxl'); ap.add_argument('--vyhod', required=True); ap.add_argument('--partii', required=True)
    ap.add_argument('--akkordy', default='Piano Reduction'); ap.add_argument('--vhod-zapis', type=float, required=True)
    ap.add_argument('--konec-zapis', type=float, required=True); ap.add_argument('--tolko-pervaya-s', type=float)
    ap.add_argument('--kluch', default='C'); ap.add_argument('--sdvig', type=int, default=12); ap.add_argument('--metr', default='4/4')
    a = ap.parse_args()
    import music21 as m, mido
    os.makedirs(a.vyhod, exist_ok=True)
    s = m.converter.parse(a.mxl); v_sek = karta(s)
    noty, dlit = V.sobrat(a.mxl, a.partii.split(','), a.tolko_pervaya_s)
    t0 = noty[0]['t']; t_kon = dlit
    k1 = a.vhod_zapis / t0 if t0 > 0 else 1.0
    k2 = (a.konec_zapis - a.vhod_zapis) / (t_kon - t0)
    rast = lambda t: t * k1 if t < t0 else a.vhod_zapis + (t - t0) * k2
    for n in noty: n['t'], n['dl'] = round(rast(n['t']), 3), round(rast(n['t'] + n['dl']) - rast(n['t']), 3)
    V.zapisat_midi(noty, os.path.join(a.vyhod, 'lead.mid'))
    json.dump(noty, open(os.path.join(a.vyhod, 'lead.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    # доли (четверти) в секундах записи
    q = 0.0; beat = []
    while q <= s.highestTime:
        beat.append(rast(v_sek(q))); q += 1.0
    open(os.path.join(a.vyhod, 'beat.lab'), 'w').write(''.join('%.3f\t%d\t4\t4\n' % (t, i % 4 + 1) for i, t in enumerate(beat)))
    # аккорды из переложения оркестра: chordify, по доле
    pr = [p for p in s.parts if p.partName == a.akkordy]
    if pr:
        sc = m.stream.Score(); [sc.insert(0, p) for p in pr]
        ch = sc.chordify().flatten().getElementsByClass('Chord')
        akk = []
        for c in ch:
            o = float(c.offset); nm = akkord_imya(c)
            if akk and akk[-1][2] == nm: continue
            akk.append([rast(v_sek(o)), None, nm])
        for i in range(len(akk)): akk[i][1] = akk[i + 1][0] if i + 1 < len(akk) else a.konec_zapis
        open(os.path.join(a.vyhod, 'chord.lab'), 'w').write(''.join('%.3f\t%.3f\t%s\n' % tuple(x) for x in akk if x[1] - x[0] > 0.2))
    # слоги по фразам (паузы > 0.6 с) и части по партиям
    fr, cur = [], [noty[0]]
    for n in noty[1:]:
        if n['t'] - (cur[-1]['t'] + cur[-1]['dl']) > 0.6 or n['partiya'] != cur[-1]['partiya']: fr.append(cur); cur = [n]
        else: cur.append(n)
    fr.append(cur)
    with open(os.path.join(a.vyhod, 'slogi.txt'), 'w', encoding='utf-8') as f:
        for p in fr:
            st = max(0.0, p[0]['t'] - 0.03); f.write('%02d:%05.2f|%s\n' % (int(st // 60), st % 60, '-'.join(x['slog'] for x in p)))
    pervaya = a.partii.split(',')[0]
    sek = [(0.0, 'intro')]
    for p in fr:
        mt = 'verse' if p[0]['partiya'] == pervaya else 'chorus'
        if sek[-1][1] != mt: sek.append((max(0.0, p[0]['t'] - 0.05), mt))
    sekcii = ','.join('%s:%s' % (round(t, 2) if t else 0, mt) for t, mt in sek)
    temp = round(60.0 / ((beat[-1] - beat[0]) / (len(beat) - 1)), 1)
    cmd = [sys.executable, os.path.join(HERE, 'sobrat_partituru.py'), '--midi', os.path.join(a.vyhod, 'lead.mid'),
           '--beat', os.path.join(a.vyhod, 'beat.lab'), '--chord', os.path.join(a.vyhod, 'chord.lab'),
           '--slogi', os.path.join(a.vyhod, 'slogi.txt'), '--vyhod', os.path.join(a.vyhod, 'score.abc'),
           '--lirika', os.path.join(a.vyhod, 'lyrics.txt'), '--setka', '2', '--temp', str(temp), '--metr', a.metr,
           '--kluch', a.kluch, '--sdvig', str(a.sdvig), '--konec', str(a.konec_zapis), '--bez-oktav',
           '--bez-prorezhivaniya', '--sekcii', sekcii]
    r = subprocess.run(cmd, capture_output=True, text=True)
    open(os.path.join(a.vyhod, 'sborka.log'), 'w').write(' '.join(cmd) + '\n\n' + r.stdout + r.stderr)
    print(r.stdout[-800:], r.stderr[-800:])
    json.dump({'not': len(noty), 'temp': temp, 'k_vstuplenie': round(k1, 3), 'k_rastyazhka': round(k2, 3), 'sekcii': sekcii,
               'istochnik': a.mxl}, open(os.path.join(a.vyhod, 'PARAMS.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
