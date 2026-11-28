#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""200+ признаков мелодии библиотекой melody-features (MIT, github.com/dmwhyatt/melody-features) — пилот ремонта,
шаг 1 (REMONT_KONVEYERA.md). Вместо 14 самодельных `mel_*` из izvlech.py — признаки FANTASTIC,
jSymbolic, Simonton, Narmour, тональное напряжение и др. IDyOM (нужен Lisp) пропускается.

    python priznaki_melodii.py <мелодия.mid> --out priznaki_melodii.json

Библиотека принимает только одноголосие и молча пропускает файл с перекрытиями нот (так выпали Largo, Divano,
Jane Weaver). Поэтому мелодия сначала сводится к верхнему голосу: одновременные ноты (окно 50 мс) — берётся
верхняя, длительность обрезается до начала следующей ноты.
"""
import argparse, json, math, os, tempfile, time


def odnogolosie(vhod, vyhod, okno=0.05):
    import pretty_midi
    pm = pretty_midi.PrettyMIDI(vhod)
    noty = sorted((n for i in pm.instruments if not i.is_drum for n in i.notes), key=lambda n: (n.start, -n.pitch))
    verh = []
    for n in noty:
        if verh and n.start - verh[-1].start < okno:
            if n.pitch > verh[-1].pitch: verh[-1] = n
        else: verh.append(n)
    out = pretty_midi.PrettyMIDI(); ins = pretty_midi.Instrument(program=0)
    for a, b in zip(verh, verh[1:] + [None]):
        konec = min(a.end, b.start) if b else a.end
        if konec - a.start > 0.01: ins.notes.append(pretty_midi.Note(velocity=80, pitch=a.pitch, start=a.start, end=konec))
    out.instruments.append(ins); out.write(vyhod)
    return len(noty), len(ins.notes)


def priznaki(vhod):
    import melody_features as mf
    with tempfile.TemporaryDirectory() as d:
        m = os.path.join(d, 'mono.mid'); bylo, stalo = odnogolosie(vhod, m)
        df = mf.get_all_features([m], skip_idyom=True, log_level=40)
    if df is None or not len(df): raise RuntimeError('melody-features ничего не вернул: ' + vhod)
    row = df.iloc[0].to_dict()
    chisla = {}
    for k, v in row.items():
        if k in ('melody_num', 'melody_id'): continue
        if isinstance(v, (int, float)) and not isinstance(v, bool) and not (isinstance(v, float) and math.isnan(v)):
            chisla[k] = round(float(v), 5)
    return {'pribor': 'priznaki_melodii.py v1 (13.11.2026), melody-features', 'vhod': vhod,
            'not_vhod': bylo, 'not_odnogolosie': stalo, 'priznakov': len(chisla), 'priznaki': chisla}


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('midi'); ap.add_argument('--out', required=True)
    a = ap.parse_args(); t0 = time.time()
    r = priznaki(a.midi); r['sek'] = round(time.time() - t0, 1)
    json.dump(r, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('priznaki_melodii: %d признаков, нот %d → %d, %.0f с' % (r['priznakov'], r['not_vhod'], r['not_odnogolosie'], r['sek']))
