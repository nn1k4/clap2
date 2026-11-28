#!/usr/bin/env python3
"""Многодорожечный MIDI (найденный в открытом доступе) → кандидаты в мелодию для sverka_not.
Какая дорожка несёт мелодию, заранее не знаем (у секвенсоров она то «Melody», то флейта, то гитара) —
каждая нотная дорожка (кроме ударных, от 20 нот) ложится отдельным кандидатом; sverka_not выберет ту,
что ≥50 % совпадает с записью. Полный файл — *.mid.ref (справка).
    python3 tools/baza/midi_v_kandidaty.py ВХОД.mid ПАПКА_partitura ПРЕФИКС"""
import os, sys, mido
src, out, pref = sys.argv[1:4]
os.makedirs(out, exist_ok=True)
m = mido.MidiFile(src)
import shutil
if os.path.abspath(src) != os.path.abspath(os.path.join(out, pref + '.mid.ref')): shutil.copy(src, os.path.join(out, pref + '.mid.ref'))
meta = [msg for msg in mido.merge_tracks(m.tracks)]
n_out = 0
# Формат 0 (все инструменты в одной дорожке, Dido/Adele с storth): делить по MIDI-каналам
dorozhki = list(enumerate(m.tracks))
if len(m.tracks) == 1 or m.type == 0:
    t0 = m.tracks[0]; kanaly = sorted({x.channel for x in t0 if hasattr(x, 'channel')})
    dorozhki = []
    for ch in kanaly:
        tr, nak = [], 0
        for x in t0:
            nak += x.time
            if (not hasattr(x, 'channel')) or x.channel == ch:
                tr.append(x.copy(time=nak)); nak = 0
        dorozhki.append((ch, mido.MidiTrack(tr)))
for i, t in dorozhki:
    noty = [x for x in t if x.type == 'note_on' and x.velocity > 0]
    if len(noty) < 20 or all(getattr(x, 'channel', 0) == 9 for x in noty): continue
    nf = mido.MidiFile(ticks_per_beat=m.ticks_per_beat, type=1)
    mt = mido.MidiTrack()
    for msg in meta:
        mt.append(msg.copy() if msg.is_meta and msg.type in ('set_tempo', 'time_signature')
                  else mido.MetaMessage('text', text='', time=msg.time))
    nf.tracks.append(mt)
    tr = mido.MidiTrack([x for x in t if not (hasattr(x, 'channel') and x.channel == 9)])
    nf.tracks.append(tr)
    imya = next((x.name for x in t if x.type == 'track_name'), '').strip().replace('/', '_')[:20]
    nf.save(os.path.join(out, '%s_d%02d.mid' % (pref, i))); n_out += 1
    print('  дорожка %2d %-20s нот %d' % (i, imya, len(noty)))
print('кандидатов:', n_out)
