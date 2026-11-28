#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ВЕДУЩАЯ ЛИНИЯ ИЗ ХОРОВОЙ ПАРТИТУРЫ MusicXML — для YuE2 (одна мелодия поверх всего).

22.11.2026, Pie Jesu (партитура от Laimis): солистка-сопрано и отвечающий хор (женщины, мужчины) поют попеременно.
Ведущая линия в каждый момент — та партия, что поёт: по приоритету партий (солистка → женщины → мужчины).
Слоги берутся из-под нот; нота-распев без слога продолжает гласную предыдущего слога.
Время — в секундах по карте темпа партитуры (все смены темпа учтены: adagietto 66, largamente 33, adagio 58, lento 50).

    python3 vedushchaya_liniya_mxl.py partitura.mxl --partii Soprano,Women,Men --vyhod-midi lead.mid --vyhod-json lead.json

Выход: MIDI ведущей линии (реальные секунды при темпе 60 = 1 доля в секунду) и JSON
[{t, dl, midi, slog, partiya}] — из него собирается файл слогов для sobrat_partituru.py.
"""
import argparse, json, re


def glasnaya(sl):
    g = [c for c in sl.lower() if c in 'aeiouy']
    return g[-1] if g else 'a'


def sobrat(put, partii, tolko_pervaya_s=None, porog=0.5):
    import music21 as m
    s = m.converter.parse(put)
    imena = [p.partName for p in s.parts]
    vybor = [s.parts[imena.index(x)] for x in partii]
    sek = s.secondsMap if hasattr(s, 'secondsMap') else None
    # карта «доля → секунда» по всем меткам темпа партитуры
    mm = s.metronomeMarkBoundaries()                     # [(начало, конец, MetronomeMark)] в долях (четвертях)
    def v_sek(q):
        t = 0.0
        for a, b, mark in mm:
            sec_na_dolyu = 60.0 / mark.getQuarterBPM()
            if q >= b: t += (b - a) * sec_na_dolyu
            else: t += max(0.0, q - a) * sec_na_dolyu; break
        return t
    noty = {}                                            # партия → [(начало, конец, midi, слог)]
    for imya, p in zip(partii, vybor):
        lst = []
        for n in p.flatten().notes:
            if n.isChord: n = sorted(n.notes, key=lambda x: -x.pitch.midi)[0] if hasattr(n, 'notes') else n
            if n.tie is not None and n.tie.type in ('stop', 'continue') and lst:
                a, b, h, sl = lst[-1]; lst[-1] = (a, float(n.offset) + float(n.quarterLength), h, sl); continue
            o = float(n.getOffsetInHierarchy(s)) if hasattr(n, 'getOffsetInHierarchy') else float(n.offset)
            lst.append((o, o + float(n.quarterLength), n.pitch.midi, (n.lyric or '').strip()))
        noty[imya] = sorted(lst)
    # ведущая: идём по всем началам нот; в каждый момент — первая по приоритету партия, у которой звучит нота
    nachala = sorted({a for v in noty.values() for a, _, _, _ in v})
    out = []
    for q in nachala:
        for imya in partii:
            hit = next((x for x in noty[imya] if x[0] == q), None)
            # партия выше по приоритету мешает, только если её нота началась недавно (< 1 доли назад);
            # если она просто тянет долгий звук, а ниже вступает нота со слогом — линия переходит к ней
            # (иначе у ответов хора терялся первый слог «Do»: солистка ещё держала последнюю ноту)
            meshaet = any(any(a < q < b and (q - a < porog or not (hit and hit[3])) for a, b, _, _ in noty[k])
                          for k in partii[:partii.index(imya)])
            # финал (по разметке уха): ведёт одна солистка, хор поёт поверх — линию не переключать
            if tolko_pervaya_s is not None and v_sek(q) >= tolko_pervaya_s and imya != partii[0]: continue
            if hit and not meshaet:
                a, b, h, sl = hit
                if out and out[-1]['_konec'] > a: out[-1]['_konec'] = a       # обрезать предыдущую (одна линия)
                out.append({'_nach': a, '_konec': b, 'midi': h, 'slog': sl, 'partiya': imya})
                # перекличка хора (22.11.2026, Pie Jesu): на той же доле одна партия поёт последний слог фразы
                # («ne,»), а другая начинает новую фразу («Do») — оба слова в одну линию: нота делится пополам
                konec_frazy = lambda t: bool(t) and t.rstrip()[-1:] in ',.:;!?'
                if sl and not (tolko_pervaya_s is not None and v_sek(q) >= tolko_pervaya_s):
                    for drug in partii:
                        if drug == imya: continue
                        h2 = next((x for x in noty[drug] if x[0] == q and x[3]), None)
                        if not h2 or konec_frazy(sl) == konec_frazy(h2[3]): continue
                        pervyj, vtoroj = ((hit, imya), (h2, drug)) if konec_frazy(sl) else ((h2, drug), (hit, imya))
                        pol = (min(pervyj[0][1], vtoroj[0][1]) - a) / 2.0
                        out[-1] = {'_nach': a, '_konec': a + pol, 'midi': pervyj[0][2], 'slog': pervyj[0][3], 'partiya': pervyj[1]}
                        out.append({'_nach': a + pol, '_konec': vtoroj[0][1], 'midi': vtoroj[0][2], 'slog': vtoroj[0][3],
                                    'partiya': vtoroj[1]})
                        break
                break
    # слоги: распев — гласная предыдущего; дефисы и знаки препинания убрать
    pred = None
    for x in out:
        sl = re.sub(r"[^\w']", '', x['slog'])
        if sl: pred = sl
        x['slog'] = sl if sl else (glasnaya(pred) if pred else 'a')
        x['t'] = round(v_sek(x['_nach']), 3); x['dl'] = round(v_sek(x['_konec']) - x['t'], 3)
        x['dolya'] = x['_nach']
    return [{k: v for k, v in x.items() if not k.startswith('_')} for x in out], v_sek(s.highestTime)


def zapisat_midi(noty, put):
    import mido
    mf = mido.MidiFile(ticks_per_beat=480); tr = mido.MidiTrack(); mf.tracks.append(tr)
    tr.append(mido.MetaMessage('set_tempo', tempo=1000000))            # 60 в минуту: тик-время = секунды
    sob = []
    for n in noty:
        sob.append((n['t'], 1, n['midi'])); sob.append((n['t'] + max(0.05, n['dl']), 0, n['midi']))
    sob.sort(key=lambda x: (x[0], x[1]))
    tek = 0
    for t, on, h in sob:
        tick = int(round(t * 480)); d = max(0, tick - tek); tek = tick
        tr.append(mido.Message('note_on' if on else 'note_off', note=h, velocity=80 if on else 0, time=d))
    mf.save(put)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('mxl'); ap.add_argument('--partii', required=True)
    ap.add_argument('--vyhod-midi', required=True); ap.add_argument('--vyhod-json', required=True)
    ap.add_argument('--tolko-pervaya-s', type=float, help='с этой секунды (по карте темпа) — только первая партия (финал солистки)')
    a = ap.parse_args()
    noty, dlit = sobrat(a.mxl, a.partii.split(','), a.tolko_pervaya_s)
    zapisat_midi(noty, a.vyhod_midi)
    json.dump({'dlit_s': round(dlit, 2), 'noty': noty}, open(a.vyhod_json, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    from collections import Counter
    print('ведущая линия: нот %d, длительность по карте темпа %.1f с, по партиям %s' % (
        len(noty), dlit, dict(Counter(n['partiya'] for n in noty))))
