#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Черновик партитуры YuE2 для трека базы — без своих слов и без проверки ухом (решение Laimis 05.11.2026).

Вход: baza/<трек>/sheetsage2/ (melody_vocal.mid или melody.mid, beat.lab, chord.lab, key.lab, structure.lab)
и SVODKA.json (длина, регистр голоса, профили тональности). Выход: baza/<трек>/yue2_chernovik/
  score.abc            — диалект YuE2 (запись = звучание +12, V: Ins пустая, аккорды на Vocal);
  lyrics_zaglushka.txt — «la» на каждую ноту (ЗАГЛУШКА: перед генерацией писать свои слова под фразы);
  slogi_zaglushka.txt  — фразы по паузам мелодии SheetSage2;
  PARAMS.json          — что решено и почему, флаги «спорно».
Рецепт — Divano v2 / Torrini / Era DGA (05.11.2026): ритм и ноты SheetSage2 без дробления и прореживания,
сетка с первой ПОЛНОЙ сильной доли (у SheetSage2 первый такт бывает неполным → сдвиг на полтакта),
ключ — самый длинный отрезок key.lab SheetSage2, профили записи — второй голос (расхождение = флаг).
Что черновик НЕ проверяет: модальность (Ab миксолидийский читается как Db), сетку allin1 vs SheetSage2
при плывущем темпе (Jane Weaver), длину > 360 с (потолок yue2.cpp — флаг, не режем).

запуск: chernovik_abc.py baza/<трек> [baza/<трек2> ...]   |   --vse (все треки с sheetsage2/score.abc)
"""
import glob, json, os, re, subprocess, sys
import numpy as np
sys.path.insert(0, 'abc')
from sobrat_partituru import noty_iz_midi

KOREN = 'clap2'
SBORSHHIK = os.path.join(KOREN, 'tools', 'abc', 'sobrat_partituru.py')
ABC2MIDI = os.path.join(KOREN, 'env', 'abcmidi', 'usr', 'bin', 'abc2midi')
NOTY = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
DOPUSTIMYE = {'C', 'G', 'D', 'A', 'E', 'B', 'F#', 'F', 'Bb', 'Eb', 'Ab', 'Db', 'Gb',
              'Am', 'Em', 'Bm', 'F#m', 'C#m', 'G#m', 'Dm', 'Gm', 'Cm', 'Fm', 'Bbm', 'Ebm'}
ENGARM = {'C#': 'Db', 'D#': 'Eb', 'G#': 'Ab', 'A#': 'Bb', 'Cb': 'B', 'Fb': 'E', 'E#': 'F', 'B#': 'C',
          'D#m': 'Ebm', 'A#m': 'Bbm', 'Dbm': 'C#m', 'Gbm': 'F#m', 'Abm': 'G#m', 'Ebm': 'Ebm'}
METKI = {'intro': 'intro', 'verse': 'verse', 'chorus': 'chorus', 'pre-chorus': 'verse', 'bridge': 'bridge',
         'interlude': 'interlude', 'inst': 'interlude', 'solo': 'interlude', 'outro': 'outro'}
LIMIT_YUE2_S = 360.0


def midi_noty(imya):
    m = re.match(r'([A-G])([#b]?)(-?\d)$', imya or '')
    if not m: return None
    return 12 * (int(m.group(3)) + 1) + NOTY[m.group(1)] + {'#': 1, 'b': -1, '': 0}[m.group(2)]


def kluch_iz(tonika, lad):
    k = tonika + ('m' if lad.startswith('min') else '')
    k = ENGARM.get(k, k)
    return k if k in DOPUSTIMYE else None


def odin(d):
    ss = os.path.join(d, 'sheetsage2')
    out = os.path.join(d, 'yue2_chernovik'); os.makedirs(out, exist_ok=True)
    sv = json.load(open(os.path.join(d, 'SVODKA.json'), encoding='utf-8'))['priznaki']
    flagi, par = [], {}
    dlina = float(sv.get('dlitelnost_s') or 0)
    # мелодия: голос SheetSage2, если он есть, иначе общая
    mel = os.path.join(ss, 'melody_vocal.mid')
    noty = noty_iz_midi(mel) if os.path.exists(mel) else []
    if len(noty) < 20:
        mel = os.path.join(ss, 'melody.mid'); noty = noty_iz_midi(mel)
        flagi.append('мелодия из melody.mid (голоса у SheetSage2 нет или <20 нот)')
    if len(noty) < 20: raise RuntimeError('нот мелодии < 20')
    par['melodiya'] = os.path.relpath(mel, d); par['not'] = len(noty)
    # сетка: с первой полной сильной доли
    doli = [l.split('\t') for l in open(os.path.join(ss, 'beat.lab')) if l.strip()]
    pos = [int(x[1]) for x in doli]; metr_n = max(set(int(x[2]) for x in doli), key=lambda v: sum(int(x[2]) == v for x in doli))
    start = next(i for i in range(len(pos) - metr_n) if pos[i:i + metr_n] == list(range(1, metr_n + 1)))
    beat = os.path.join(out, 'beat_s_polnoy_doli.lab')
    open(beat, 'w').write(''.join('\t'.join(x) + ('' if x[-1].endswith('\n') else '\n') for x in doli[start:]))
    if start: flagi.append('сетка SheetSage2 начиналась с неполного такта: отброшено долей %d' % start)
    t = np.array([float(x[0]) for x in doli[start:]]); temp = round(60 / float(np.median(np.diff(t))), 1)
    dt = np.diff(t); razbros = float(np.percentile(dt, 90) / np.percentile(dt, 10))
    if razbros > 1.25: flagi.append('доли SheetSage2 плывут (p90/p10 = %.2f) — проверить сетку allin1' % razbros)
    fa = sv.get('fa_bpm_setki')
    if fa and min(abs(temp / fa - k) for k in (0.5, 1, 2)) > 0.05:
        flagi.append('СПОРНО темп: SheetSage2 %.1f, сетка full_analysis %.1f — проверить доли (allin1/beat_this)' % (temp, fa))
    par.update(temp=temp, metr='%d/4' % metr_n, start_doli=start)
    # ключ: самый длинный отрезок SheetSage2; профили записи — второй голос
    otr = [l.split('\t') for l in open(os.path.join(ss, 'key.lab')) if l.strip()]
    dl = {}
    for a, b, k in otr:
        dl[k.strip()] = dl.get(k.strip(), 0) + float(b) - float(a)
    ss_k = max(dl, key=dl.get); ton, lad = ss_k.split(':')
    kl = kluch_iz(ton, lad)
    prof = sv.get('fa_profili_tonalnosti') or {}
    golosa = [kluch_iz(v[0], v[1]) for v in prof.values()]
    bolshinstvo = max(set(golosa), key=golosa.count) if golosa else None
    if kl is None: kl = bolshinstvo or 'C'; flagi.append('ключ SheetSage2 %s не поддержан сборщиком' % ss_k)
    if len(dl) > 1: flagi.append('SheetSage2 меняет тональность: ' + ', '.join('%s %.0f с' % (k, v) for k, v in dl.items()))
    if bolshinstvo and bolshinstvo != kl:
        # Калибровка: на 130 треках профили выигрывали споры (6:1), на 260 — нет (новые 130: SheetSage2 14 из 21,
        # Essentia 10; споры 3:0 за SheetSage2; итог 6:4 при 3 обоюдных ошибках; baza/KALIBROVKA_260.md, 10.11.2026).
        # Правило «ключ от профилей» отменено — ключ от SheetSage2, расхождение остаётся флагом.
        flagi.append('СПОРНО ключ: SheetSage2 %s, профили записи %s (%d из %d) — решать по аккордам/ухом'
                     % (kl, bolshinstvo, golosa.count(bolshinstvo), len(golosa)))
    par['kluch'] = kl; par['profili'] = golosa
    # регистр: запись = голос +12
    med = float(np.median([n[2] for n in noty]))
    golos = midi_noty(sv.get('voc_nota_mediany')) if sv.get('est_golos') else None
    if golos:
        sdvig = 12 * int(round((golos + 12 - med) / 12))
    else:
        sdvig = 0; flagi.append('голоса нет — регистр SheetSage2 как есть')
    par.update(mediana_ss2=med, golos_midi=golos, sdvig=sdvig)
    # секции: structure.lab, соседние одинаковые слиты, куски < 4 с приклеены к предыдущим
    sek = []
    for l in open(os.path.join(ss, 'structure.lab')):
        if not l.strip(): continue
        a, b, m = l.rstrip('\n').split('\t'); m = METKI.get(m.strip())
        if m is None: continue
        if sek and (sek[-1][1] == m or float(b) - float(a) < 4): continue
        sek.append((float(a), m))
    if not sek or sek[0][0] > 0.5: sek.insert(0, (0.0, 'intro'))
    sek[0] = (0.0, sek[0][1])
    sekcii = ','.join('%s:%s' % (round(a, 2) if a else 0, m) for a, m in sek)
    par['sekcii'] = sekcii
    # фразы-заглушки: паузы мелодии > 0.6 с
    fr, cur = [], [noty[0]]
    for n in noty[1:]:
        if n[0] - cur[-1][1] > 0.6: fr.append(cur); cur = [n]
        else: cur.append(n)
    fr.append(cur)
    slogi = os.path.join(out, 'slogi_zaglushka.txt')
    with open(slogi, 'w', encoding='utf-8') as f:
        for p in fr:
            s = max(0.0, p[0][0] - 0.03)
            f.write('%02d:%05.2f|%s\n' % (int(s // 60), s % 60, '-'.join(['la'] * len(p))))
    if dlina > LIMIT_YUE2_S: flagi.append('длина %.0f с больше потолка yue2.cpp %d с — сокращать форму перед генерацией' % (dlina, LIMIT_YUE2_S))
    # сборка
    score = os.path.join(out, 'score.abc'); lyr = os.path.join(out, 'lyrics_zaglushka.txt')
    cmd = [sys.executable, SBORSHHIK, '--midi', mel, '--beat', beat, '--chord', os.path.join(ss, 'chord.lab'),
           '--slogi', slogi, '--vyhod', score, '--lirika', lyr, '--setka', '2', '--temp', str(temp),
           '--metr', par['metr'], '--kluch', kl, '--sdvig', str(sdvig), '--konec', str(dlina),
           '--bez-oktav', '--drobit-pod-slogi', '--bez-prorezhivaniya', '--sekcii', sekcii]
    r = subprocess.run(cmd, capture_output=True, text=True)
    open(os.path.join(out, 'sborka.log'), 'w').write(' '.join(cmd) + '\n\n' + r.stdout + r.stderr)
    if r.returncode or not os.path.exists(score): raise RuntimeError('сборщик: ' + (r.stderr or r.stdout)[-300:])
    if 'ВНИМАНИЕ' in r.stdout: flagi.append('сборщик: ' + '; '.join(l for l in r.stdout.splitlines() if 'ВНИМАНИЕ' in l)[:200])
    # проверка: abc2midi без ошибок, высоты = SheetSage2 со сдвигом
    mid = os.path.join(out, 'score.mid')
    r2 = subprocess.run([ABC2MIDI, score, '-o', mid], capture_output=True, text=True)
    oshibki = [l for l in (r2.stdout + r2.stderr).splitlines() if 'rror' in l]
    if oshibki: flagi.append('abc2midi: ' + oshibki[0][:150])
    vys_s = [n[2] for n in noty_iz_midi(mid, None)] if os.path.exists(mid) else []
    # дорожка мелодии abc2midi — без аккордов: берём ноты, совпадающие по числу с мелодией
    import mido
    m = mido.MidiFile(mid); vys = []
    for tr in m.tracks[1:2]:
        vys = [e.note for e in tr if e.type == 'note_on' and e.velocity > 0]
    tsel = [n[2] + sdvig for n in noty]
    import difflib
    sm = difflib.SequenceMatcher(None, [b - a for a, b in zip(tsel, tsel[1:])], [b - a for a, b in zip(vys, vys[1:])], autojunk=False)
    sovp = sum(b.size for b in sm.get_matching_blocks()) / max(1, len(tsel) - 1)
    par['sovpadenie_intervalov_s_ss2_proc'] = round(100 * sovp, 1)
    par['not_v_partiture'] = len(vys)
    if sovp < 0.9: flagi.append('интервалы партитуры совпадают с SheetSage2 только на %.0f %%' % (100 * sovp))
    par['flagi'] = flagi
    par['ZAGLUSHKA'] = 'слова — «la» на ноту; перед генерацией: свои слова под фразы (3-граммы = 0), style, проверка ухом'
    json.dump(par, open(os.path.join(out, 'PARAMS.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return par


def main():
    dirs = sys.argv[1:]
    if dirs == ['--vse']:
        dirs = sorted(os.path.dirname(os.path.dirname(p)) for p in glob.glob(KOREN + '/baza/*/sheetsage2/score.abc'))
    for d in dirs:
        try:
            p = odin(d)
            print('OK  %-55s %s %s %s sdvig=%+d совп=%s%% флагов=%d' % (os.path.basename(d), p['kluch'], p['temp'], p['metr'],
                  p['sdvig'], p['sovpadenie_intervalov_s_ss2_proc'], len(p['flagi'])))
            for f in p['flagi']: print('      ·', f)
        except Exception as e:
            print('ERR %-55s %s' % (os.path.basename(d), str(e)[:200]))


if __name__ == '__main__':
    main()
