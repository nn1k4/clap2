#!/usr/bin/env python3
"""Вынуть одну дорожку из MIDI (с картой темпа из всех дорожек) — мелодию из найденного многодорожечного MIDI.
    python3 tools/baza/dorozhka_iz_midi.py ВХОД.mid НОМЕР_ДОРОЖКИ ВЫХОД.mid"""
import sys, mido
m = mido.MidiFile(sys.argv[1]); n = int(sys.argv[2])
out = mido.MidiFile(ticks_per_beat=m.ticks_per_beat, type=1)
meta = mido.MidiTrack()
for msg in mido.merge_tracks(m.tracks):
    meta.append(msg.copy(type=msg.type) if msg.is_meta and msg.type in ('set_tempo', 'time_signature') else
                mido.MetaMessage('text', text='', time=msg.time))
out.tracks.append(meta)
out.tracks.append(m.tracks[n].copy())
out.save(sys.argv[3])
print('дорожка', n, '->', sys.argv[3], 'нот', sum(1 for x in m.tracks[n] if x.type == 'note_on' and x.velocity > 0))
