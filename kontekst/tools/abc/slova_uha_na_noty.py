#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""СЛОВА УХА НА НОТЫ: положить слова из разметки Laimis (RAZMETKA_UHA.json) на ноты партитуры YuE2 — по слогу на ноту.

Решение Laimis 22.11.2026: в этом прогоне YuE2 петь его слова (то, что он записал на слух), а не слова сочинителя —
отступление от закона №2 только для YuE2, записано в журнал. Для Treblo/Suno закон №2 в силе.

    python3 slova_uha_na_noty.py --abc score.abc --midi melody_vocal.mid --razmetka RAZMETKA_UHA.json --vyhod lyrics.txt

Время каждой ноты партитуры берётся из исходной мелодии (партитура собрана из неё нота в нота; лига = одна нота).
Нота попадает в подчасть разметки по времени; слоги строк этой подчасти раскладываются на её ноты:
  нот больше — гласная конца строки тянется на лишние ноты («a a a», как в удачном Largo);
  слогов больше — два слога сливаются на одну ноту (ноты под слоги не дробятся — решение Laimis для Divano);
  ноты вне разметки (вокализ, хвосты) — гласная «a».
Выход — лирика блоками по секциям партитуры ([Intro], [Verse]…), строки — фразы (паузы > 0.6 с); сверка числа токенов —
`sverit_lirku.py`.
"""
import argparse, json, re, sys, os

GLASNYE = 'aeiouyAEIOUYāēīūĀĒĪŪ'
DIFTONGI = ('ae', 'au', 'oe', 'ei', 'eu')
SPLOCH = ('qu', 'ch', 'ph', 'th', 'gu')


def chistaya_stroka(s):
    s = re.sub(r'\(.*?\)', ' ', s)                       # пометки уха в скобках
    s = re.sub(r'[А-Яа-яЁё<\-]+', ' ', s)                # кириллица и стрелки комментариев
    s = re.sub(r"[^\w\s']", ' ', s)
    return re.sub(r'\s+', ' ', s).strip()


def slogi_slova(w):
    """Латинские (и латиноподобные) слоги: ядро — гласная или дифтонг; одна согласная между ядрами — к следующему
    слогу, две и больше — первая к предыдущему (qu, ch, ph, th — неделимы)."""
    lw = w.lower(); n = len(w)
    yadra = []; i = 0
    while i < n:
        if lw[i] in GLASNYE.lower():
            if lw[i:i + 2] in DIFTONGI and not (yadra and False): yadra.append((i, i + 2)); i += 2; continue
            # «u» после «q»/«g» — часть согласной
            if lw[i] == 'u' and i > 0 and lw[i - 1] in 'qg' and i + 1 < n and lw[i + 1] in GLASNYE.lower(): i += 1; continue
            yadra.append((i, i + 1)); i += 1
        else: i += 1
    if len(yadra) <= 1: return [w]
    granicy = []
    for (a1, b1), (a2, b2) in zip(yadra, yadra[1:]):
        sogl = b1, a2
        k = a2 - b1
        if k == 0: granicy.append(b1)
        elif k == 1: granicy.append(b1)
        else:
            if lw[a2 - 2:a2] in SPLOCH: granicy.append(a2 - 2)
            else: granicy.append(b1 + 1)
    out = []; s = 0
    for g in granicy: out.append(w[s:g]); s = g
    out.append(w[s:])
    return [x for x in out if x]


def slogi_stroki(s):
    return [sl for w in chistaya_stroka(s).split() for sl in slogi_slova(w)]


def glasnaya(sl):
    g = [ch for ch in sl if ch in GLASNYE]
    return (g[-1] if g else 'a').lower()


def podognat(stroki, k):
    """stroki — список строк, строка — список слогов. → ровно k токенов."""
    toks = [(sl, i == len(st) - 1) for st in stroki for i, sl in enumerate(st)]
    if not toks: return ['a'] * k
    while len(toks) > k:                                   # слить два слога на одну ноту — самые короткие соседние
        i = min(range(len(toks) - 1), key=lambda j: len(toks[j][0]) + len(toks[j + 1][0]))
        toks[i:i + 2] = [(toks[i][0] + toks[i + 1][0], toks[i + 1][1])]
    lishnie = k - len(toks)
    if lishnie > 0:
        koncy = [i for i, (_, kon) in enumerate(toks) if kon] or [len(toks) - 1]
        dob = {i: 0 for i in koncy}
        for q in range(lishnie): dob[koncy[q % len(koncy)]] += 1
        out = []
        for i, (sl, _) in enumerate(toks):
            out.append(sl); out += [glasnaya(sl)] * dob.get(i, 0)
        return out
    return [sl for sl, _ in toks]


def zapolnit_dyry(tok):
    """Ноты без слов из разметки: продолжить гласную предыдущего слога (распев), в начале — следующего.
    22.11.2026: прежняя «a» на таких нотах (барабаны Divano 1:08–1:10) спелась выдохом «хааа»."""
    out = list(tok)
    for i, w in enumerate(out):
        if w: continue
        pred = next((out[k] for k in range(i - 1, -1, -1) if out[k]), None)
        sled = next((x for x in tok[i + 1:] if x), None)
        out[i] = glasnaya(pred) if pred else glasnaya(sled) if sled else 'a'
    return out


def noty_abc(put):
    """[(секция, индекс_ноты)] по порядку; лига = одна нота (как tochnyy_schet_not в sverit_lirku)."""
    out = []; metka = None; idet = False; prodolzh = False; tek = '?'
    for l in open(put, encoding='utf-8'):
        l = l.rstrip('\n')
        if l.startswith('%'): metka = l[1:].strip(); continue
        if l.startswith('V: Vocal'): idet = True; continue
        if l.startswith(('V: Ins', 'X:', 'T:', 'M:', 'L:', 'Q:', 'K:')) or l.startswith('Z'): idet = False; continue
        if not idet or not l.strip(): continue
        if metka is not None: tek = metka; metka = None; out.append(('__new__', tek))
        s = re.sub(r'"[^"]*"', '', l)
        for t in re.findall(r"(z\d+|[\^=_]*[A-Ga-g][,']*\d+|-|\|)", s):
            if t == '-': prodolzh = True; continue
            if t == '|': continue
            if t.startswith('z'): prodolzh = False; continue
            if not prodolzh: out.append(('nota', tek))
            prodolzh = False
    return out


def vremena_midi(put):
    import mido
    m = mido.MidiFile(put); tempo = 500000; t = 0.0; on = []
    for e in mido.merge_tracks(m.tracks):
        t += mido.tick2second(e.time, m.ticks_per_beat, tempo)
        if e.type == 'set_tempo': tempo = e.tempo
        if e.type == 'note_on' and e.velocity > 0 and getattr(e, 'channel', 0) != 9: on.append(t)
    on.sort(); verh = []
    for x in on:
        if not verh or x - verh[-1] >= 0.05: verh.append(x)
    return verh


def sobrat(abc, midi, razmetka):
    sob = noty_abc(abc); noty = [s for s in sob if s[0] == 'nota']
    vr = vremena_midi(midi)
    if len(vr) != len(noty):
        raise SystemExit('нот в партитуре %d, в мелодии %d — время по индексам не годится' % (len(noty), len(vr)))
    r = json.load(open(razmetka, encoding='utf-8'))
    pod = []
    for c in r.get('chasti', []):
        for p in (c.get('podchasti') or [c]):
            # «~» — эхо-строка (вторая–четвёртая части хора), на основную мелодию не кладётся
            if p.get('stroki'): pod.append((p['s'], p['e'], [slogi_stroki(x) for x in p['stroki'] if not x.startswith('<путь>')]))
    def kuda(t):
        for i, (s, e, _) in enumerate(pod):
            if s - 1.0 <= t < e - 0.3: return i
        return None
    naznach = [kuda(t) for t in vr]
    tok = [None] * len(vr)
    for i, (s, e, st) in enumerate(pod):
        idx = [k for k, n in enumerate(naznach) if n == i]
        st = [x for x in st if x]
        if not idx: continue
        for k, w in zip(idx, podognat(st, len(idx))): tok[k] = w
    tok = zapolnit_dyry(tok)
    # блоки по секциям партитуры, строки — фразы (паузы > 0.6 с)
    METKI = {'intro': 'Intro', 'verse': 'Verse', 'chorus': 'Chorus', 'bridge': 'Bridge', 'outro': 'Outro',
             'interlude': 'Interlude', 'inst': 'Interlude'}
    bloki = []; k = 0
    for s in sob:
        if s[0] == '__new__': bloki.append([METKI.get(s[1], s[1].capitalize()), []]); continue
        if not bloki: bloki.append(['Verse', []])
        bloki[-1][1].append(k); k += 1
    L = []
    for imya, idx in bloki:
        L.append('[%s]' % imya)
        stroka = []
        for j, ki in enumerate(idx):
            if stroka and vr[ki] - vr[idx[j - 1]] > 0.6: L.append(' '.join(stroka)); stroka = []
            stroka.append(tok[ki])
        if stroka: L.append(' '.join(stroka))
        L.append('')
    pokryto = sum(1 for n in naznach if n is not None)
    return '\n'.join(L).rstrip() + '\n', {'not': len(vr), 'pokryto_razmetkoj': pokryto, 'blokov': len(bloki)}


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--abc', required=True); ap.add_argument('--midi', required=True)
    ap.add_argument('--razmetka', required=True); ap.add_argument('--vyhod', required=True)
    a = ap.parse_args()
    txt, st = sobrat(a.abc, a.midi, a.razmetka)
    open(a.vyhod, 'w', encoding='utf-8').write(txt)
    print('slova_uha_na_noty: нот %(not)d, из них по разметке уха %(pokryto_razmetkoj)d, блоков %(blokov)d' % st)
