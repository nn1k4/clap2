#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Собрать партитуру YuE2 из трёх слоёв: ноты MuScriptor (по вокальному стему),
метрическая сетка + аккорды + тональность SheetSage2, число нотных слотов —
из ручной расшифровки слогов.

Рецепт: reports/Точная партитура из трёх приборов.md, шаги 3, 5-9.
Законы диалекта YuE2: множители длительности только из 1,2,3,4,6,8,12,16,24,32,48;
тай "-" — единственное средство удержать ноту; аккорды в кавычках только на V: Vocal.
"""
import argparse, os, sys, math, re
import numpy as np
import mido

MNOZH = [48, 32, 24, 16, 12, 8, 6, 4, 3, 2, 1]   # закрытый список, по убыванию

# ---------- чтение ----------

def noty_iz_midi(put, dorozhka=None):
    """Ноты MIDI в секундах: [(t0, t1, vysota)].

    Темп берётся по слитым дорожкам: set_tempo обычно лежит в нулевой дорожке, а ноты —
    в других, и чтение дорожек по отдельности сжимает время (стоило часа отладки)."""
    m = mido.MidiFile(put); tpb = m.ticks_per_beat
    nomer = {id(t): i for i, t in enumerate(m.tracks)}
    tempo = 500000; sec = 0.0; zhivye = {}; out = []
    for e in mido.merge_tracks(m.tracks):
        sec += mido.tick2second(e.time, tpb, tempo)
        if e.type == 'set_tempo': tempo = e.tempo
        elif e.type == 'note_on' and e.velocity > 0:
            zhivye.setdefault(e.note, []).append(sec)
        elif e.type == 'note_off' or (e.type == 'note_on' and e.velocity == 0):
            if zhivye.get(e.note):
                t0 = zhivye[e.note].pop(0)
                if sec > t0: out.append([t0, sec, e.note])
    return sorted(out, key=lambda n: (n[0], n[2]))

def karta_doley(put_beat):
    """Кусочно-линейная монотонная карта: секунды -> индекс доли."""
    bt = np.array([float(l.split('\t')[0]) for l in open(put_beat) if l.strip()])
    idx = np.arange(len(bt), dtype=float)
    d0, dn = bt[1] - bt[0], bt[-1] - bt[-2]
    def v_doli(s):
        s = np.asarray(s, dtype=float)
        r = np.interp(s, bt, idx)
        r = np.where(s < bt[0], (s - bt[0]) / d0, r)
        r = np.where(s > bt[-1], idx[-1] + (s - bt[-1]) / dn, r)
        return r
    return v_doli, bt

def frazy_iz_rasshifrovki(put, konec):
    """[(t0, t1, slogi[], slotov)] из файла мм:сс|ba-ba-da-a, ba-ra-da."""
    fr = []
    for l in open(put, encoding='utf-8'):
        l = l.strip()
        if not l or '|' not in l: continue
        mm, rest = l.split('|', 1)
        a, b = mm.split(':'); t = int(a) * 60 + float(b)      # секунды могут быть дробными (05.11.2026)
        rest = re.sub(r'\(fading out\)', '', rest)
        slogi = []
        for pod in rest.split(','):
            pod = pod.strip()
            if not pod: continue
            for s in pod.split('-'):
                s = s.strip()
                if not s: continue
                s = s.replace('(', '').replace(')', '')   # a(m) -> am
                slogi.append(s)
        fr.append([float(t), None, slogi, len(slogi)])
    for i in range(len(fr)):
        fr[i][1] = fr[i + 1][0] if i + 1 < len(fr) else konec
    return fr

# ---------- шаг 5: регистр ----------

def pochinit_oktavy(noty, okno=9, porog=10):
    """Поднять на октаву ноты, провалившиеся относительно локальной медианы линии.
    Лечит документированную путаницу сопрано->альт/тенор, не выдумывая высот."""
    h = np.array([n[2] for n in noty], dtype=float)
    ispr = 0
    for i in range(len(noty)):
        a, b = max(0, i - okno), min(len(noty), i + okno + 1)
        med = np.median(np.concatenate([h[a:i], h[i + 1:b]])) if b - a > 1 else h[i]
        if med - h[i] >= porog:
            k = int(round((med - h[i]) / 12.0))
            if k >= 1:
                noty[i][2] += 12 * k; h[i] += 12 * k; ispr += 1
    return ispr

# ---------- шаг 6: прореживание до числа слотов ----------

def slit_unisony(noty, shhel=0.25):
    """Слить соседние ноты ОДНОЙ высоты, разделённые паузой короче shhel:
    это документированная фрагментация выдержанных нот, а не две разные ноты."""
    out, sl = [], 0
    for n in noty:
        if out and out[-1][2] == n[2] and n[0] - out[-1][1] < shhel:
            out[-1][1] = max(out[-1][1], n[1]); sl += 1
        else:
            out.append(list(n))
    return out, sl


def proredit(noty, frazy):
    """Во фразе, где нот больше слотов, сливать соседние ноты: сначала осколки
    одной высоты, затем самые короткие. Нот меньше слотов — не трогаем."""
    itogo, sliyanij = [], 0
    for t0, t1, slogi, slotov in frazy:
        gr = [n for n in noty if t0 <= n[0] < t1]
        while len(gr) > slotov and len(gr) > 1:
            best, bi = None, None
            for i in range(len(gr) - 1):
                dv = abs(gr[i][2] - gr[i + 1][2])
                dlit = min(gr[i][1] - gr[i][0], gr[i + 1][1] - gr[i + 1][0])
                shhel = max(0.0, gr[i + 1][0] - gr[i][1])
                cena = dv * 10.0 + dlit * 4.0 + shhel * 8.0
                if best is None or cena < best: best, bi = cena, i
            a, b = gr[bi], gr[bi + 1]
            dolshe = a if (a[1] - a[0]) >= (b[1] - b[0]) else b
            gr[bi] = [a[0], b[1], dolshe[2]]
            del gr[bi + 1]; sliyanij += 1
        itogo.extend(gr)
    return sorted(itogo, key=lambda n: n[0]), sliyanij

# ---------- длительности и высоты ----------

def razbit_dlitelnost(n):
    """n единиц -> список множителей из закрытого списка (связываются таем)."""
    out = []
    while n > 0:
        for m in MNOZH:
            if m <= n: break
        out.append(m); n -= m
    return out

GAMMA_DB = {0: 'C', 1: 'D', 3: 'E', 5: 'F', 6: 'G', 8: 'A', 10: 'B'}
VNE_DB   = {2: '=D', 4: '=E', 7: '=G', 9: '=A', 11: '=B'}

# Ключ решает, какие буквы читаются со знаком, а какие без. Писать ноты по гамме
# одной тональности при заголовке другой — ошибка, которая не видна глазом и сдвигает
# всю мелодию (03.11.2026: при --kluch F# ноты писались по D-bemol, мелодия уехала на
# 2 полутона вверх). Поэтому таблица строится из самого ключа.
BUKVY = ['C', 'D', 'E', 'F', 'G', 'A', 'B']
PC_BUKVY = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
# сколько диезов (+) или бемолей (-) в ключе
ZNAKI_KLUCHA = {'C': 0, 'G': 1, 'D': 2, 'A': 3, 'E': 4, 'B': 5, 'F#': 6, 'C#': 7,
                'F': -1, 'Bb': -2, 'Eb': -3, 'Ab': -4, 'Db': -5, 'Gb': -6, 'Cb': -7,
                'Am': 0, 'Em': 1, 'Bm': 2, 'F#m': 3, 'C#m': 4, 'G#m': 5, 'D#m': 6,
                'Dm': -1, 'Gm': -2, 'Cm': -3, 'Fm': -4, 'Bbm': -5, 'Ebm': -6}
PORYADOK_DIEZOV   = ['F', 'C', 'G', 'D', 'A', 'E', 'B']
PORYADOK_BEMOLEY  = ['B', 'E', 'A', 'D', 'G', 'C', 'F']


def tablica_kluchа(kluch):
    """Для ключа: {pc: имя буквы без знака} и множество букв, уже альтерированных ключом."""
    n = ZNAKI_KLUCHA.get(kluch)
    if n is None:
        n = ZNAKI_KLUCHA.get(kluch.rstrip('m'), 0)
    alt = {}
    if n > 0:
        for b in PORYADOK_DIEZOV[:n]:
            alt[b] = 1
    elif n < 0:
        for b in PORYADOK_BEMOLEY[:-n]:
            alt[b] = -1
    # звучащий pc каждой буквы с учётом знаков ключа
    pc_bukvy = {b: (PC_BUKVY[b] + alt.get(b, 0)) % 12 for b in BUKVY}
    svoi = {pc: b for b, pc in pc_bukvy.items()}       # нота диатоническая: пишем буквой
    return svoi, alt


def imya_noty(pc, svoi, alt):
    """Имя ноты в ABC: буква, если она в гамме ключа, иначе буква с явным знаком."""
    if pc in svoi:
        return svoi[pc]
    for b in BUKVY:                                     # ищем ближайшую букву со знаком
        base = PC_BUKVY[b]
        for znak, simvol in ((0, '='), (1, '^'), (-1, '_')):
            if (base + znak) % 12 == pc and alt.get(b, 0) != znak:
                return simvol + b
    return '=' + svoi.get(pc, 'C')


def abc_vysota(midi, svoi=None, alt=None):
    """MIDI -> имя в ABC для заданного ключа. 'C'=60, 'c'=72, 'c''=84, 'C,'=48."""
    pc = midi % 12
    if svoi is None:                                    # поведение по умолчанию — как было, K:Db
        imya = GAMMA_DB.get(pc) or VNE_DB[pc]
    else:
        imya = imya_noty(pc, svoi, alt)
    znak, bukva = (imya[:-1], imya[-1]) if len(imya) > 1 else ('', imya)
    # опорная октава буквы: ближайшая C-октава снизу
    base = (midi - pc)                      # midi буквы C той же октавы
    okt = (base - 60) // 12                 # 0 -> 'C'..'B', 1 -> 'c'..'b'
    if okt <= 0:
        s = bukva.upper() + ',' * (-okt)
    else:
        s = bukva.lower() + "'" * (okt - 1)
    return znak + s

def znak_v_takte(imya, midi, alt, znaki_takta):
    """Случайный знак в ABC действует до конца такта на ту же букву в той же октаве (05.11.2026,
    найдено на Torrini: после `=c` следующая `c` звучала C вместо C#). Пишем знак, только если
    действующая в такте высота буквы не равна нужной, и запоминаем его до черты."""
    m = re.match(r"(\^\^|__|\^|_|=)?([A-Ga-g][,']*)$", imya)
    if not m or alt is None:
        return imya
    bukva_okt = m.group(2); b = bukva_okt[0].upper()
    nuzhno = (midi % 12 - PC_BUKVY[b] + 6) % 12 - 6          # -1, 0, +1 относительно чистой буквы
    deystvuet = znaki_takta.get(bukva_okt, alt.get(b, 0))
    if nuzhno == deystvuet:
        return bukva_okt
    znaki_takta[bukva_okt] = nuzhno
    return {2: '^^', 1: '^', 0: '=', -1: '_', -2: '__'}[nuzhno] + bukva_okt

# ---------- аккорды Harte -> ABC ----------

KACH = {'maj': '', 'min': 'm', 'dim': 'dim', 'aug': '+', 'maj7': 'maj7',
        'min7': 'm7', '7': '7', 'dim7': 'dim7', 'hdim7': 'm7b5',
        'minmaj7': 'mMaj7', 'maj6': '6', 'min6': 'm6', '9': '9',
        'maj9': 'maj9', 'min9': 'm9', 'sus4': 'sus4', 'sus2': 'sus2',
        '11': '11', '13': '13', 'min11': 'm11', 'maj13': 'maj13'}
STEPEN = {'1': 0, 'b2': 1, '2': 2, 'b3': 3, '3': 4, '4': 5, '#4': 6, 'b5': 6,
          '5': 7, '#5': 8, 'b6': 8, '6': 9, 'b7': 10, '7': 11, 'b9': 1, '9': 2,
          '11': 5, '13': 9}
KORNI = {'C': 0, 'C#': 1, 'Db': 1, 'D': 2, 'D#': 3, 'Eb': 3, 'E': 4, 'F': 5,
         'F#': 6, 'Gb': 6, 'G': 7, 'G#': 8, 'Ab': 8, 'A': 9, 'A#': 10,
         'Bb': 10, 'B': 11}
IMYA_PC = {0: 'C', 1: 'Db', 2: 'D', 3: 'Eb', 4: 'E', 5: 'F', 6: 'Gb',
           7: 'G', 8: 'Ab', 9: 'A', 10: 'Bb', 11: 'B'}

def harte_v_abc(m):
    """'Ab:maj/3' -> 'Ab/C'; 'Bb:min' -> 'Bbm'; 'N' -> None."""
    m = m.strip()
    if m in ('N', 'X', ''): return None
    bas = None
    if '/' in m: m, st = m.split('/', 1); bas = st.strip()
    if ':' in m: kor, kach = m.split(':', 1)
    else: kor, kach = m, 'maj'
    kach = kach.split('(')[0].strip()
    if kor not in KORNI: return None
    s = kor + KACH.get(kach, '')
    if bas is not None and bas in STEPEN:
        s += '/' + IMYA_PC[(KORNI[kor] + STEPEN[bas]) % 12]
    return s

def akkordy_iz_lab(put, v_doli, ed_v_dole):
    """[(nachalo_v_edinicah, simvol)] со слиянием одинаковых подряд."""
    out = []
    for l in open(put):
        p = l.rstrip('\n').split('\t')
        if len(p) < 3: continue
        u = int(round(float(v_doli(float(p[0]))) * ed_v_dole))
        s = harte_v_abc(p[2])
        if s is None: continue
        if out and out[-1][1] == s: continue
        out.append((u, s))
    return out

# ---------- сборка ----------

def main():
    a = argparse.ArgumentParser()
    a.add_argument('--midi', required=True)
    a.add_argument('--midi-ins', help='MIDI второй линии — пойдёт в V: Ins вместо пустых тактов')
    a.add_argument('--beat', required=True)
    a.add_argument('--chord', required=True)
    a.add_argument('--slogi', required=True)
    a.add_argument('--vyhod', required=True)
    a.add_argument('--lirika', required=True)
    a.add_argument('--setka', type=int, default=2, help='шаг квантования в единицах 1/32')
    a.add_argument('--temp', type=float, default=59.0)
    a.add_argument('--metr', default='2/4')
    a.add_argument('--kluch', default='Db')
    a.add_argument('--sdvig', type=int, default=12, help='полутонов в запись (YuE2 звучит октавой ниже)')
    a.add_argument('--sdvig-ins', type=int, default=12, help='то же для второй линии')
    a.add_argument('--sekcii', default='0:intro,19.78:verse,53.48:verse,86.56:interlude,120.28:chorus,155.67:outro')
    a.add_argument('--konec', type=float, default=181.0)
    a.add_argument('--bez-oktav', action='store_true', help='не починять октавные провалы')
    a.add_argument('--bez-prorezhivaniya', action='store_true', help='не сливать осколки до числа слотов')
    a.add_argument('--drobit-pod-slogi', action='store_true',
                   help='во фразе, где нот меньше слогов, делить длинные ноты — чтобы не терять ни одного слога расшифровки')
    a.add_argument('--bez-akkordov', action='store_true')
    a.add_argument('--spasat', action='store_true', help='при коллизии дробить до 1/32 вместо выброса ноты')
    a.add_argument('--slit-unisony', action='store_true', help='слить соседние ноты одной высоты (фрагментация)')
    a.add_argument('--shhel', type=float, default=0.25, help='максимальная щель при слиянии унисонов, с')
    g = a.parse_args()

    chisl, znam = (int(x) for x in g.metr.split('/'))
    ed_v_dole = 32 // znam                      # L:1/32
    ed_v_takte = ed_v_dole * chisl
    v_doli, bt = karta_doley(g.beat)

    noty = noty_iz_midi(g.midi)
    print('нот из MuScriptor: %d (%.1f-%.1f с), высоты %d-%d'
          % (len(noty), noty[0][0], noty[-1][1],
             min(n[2] for n in noty), max(n[2] for n in noty)))

    if not g.bez_oktav:
        k = pochinit_oktavy(noty)
        print('шаг 5: поднято на октаву нот (провалы к нижним голосам): %d' % k)

    frazy = frazy_iz_rasshifrovki(g.slogi, g.konec)
    slotov = sum(f[3] for f in frazy)
    print('расшифровка: фраз %d, слотов %d' % (len(frazy), slotov))

    def drobit(ns, fr):
        """Во фразе с нехваткой нот делить самые длинные пополам, пока не хватит.
        Расшифровка — то, что реально спето; ноты партитуры — скелет без украшений,
        поэтому подгонять надо ноты, а не резать слоги."""
        out, dobavleno = [], 0
        for fi, (t0, t1, slogi, slotov) in enumerate(fr):
            gr = [list(n) for n in ns if t0 <= n[0] < t1]
            # нот больше слогов — слить ближайшие по высоте соседние (сперва унисоны)
            while len(gr) > slotov and len(gr) > 1:
                i = min(range(len(gr) - 1),
                        key=lambda j: abs(gr[j][2] - gr[j + 1][2]) * 10
                                      + min(gr[j][1] - gr[j][0], gr[j + 1][1] - gr[j + 1][0]))
                a, b = gr[i], gr[i + 1]
                dolshe = a if (a[1] - a[0]) >= (b[1] - b[0]) else b
                gr[i] = [a[0], b[1], dolshe[2]]
                del gr[i + 1]
                dobavleno -= 1
            while gr and len(gr) < slotov:
                i = max(range(len(gr)), key=lambda j: gr[j][1] - gr[j][0])
                a, b, v = gr[i]
                if b - a < 0.18: break               # мельче не дробим
                sered = (a + b) / 2
                gr[i] = [a, sered, v]
                gr.insert(i + 1, [sered, b, v])
                dobavleno += 1
            for x in gr: x.append(fi)          # жёсткая метка фразы
            out.extend(gr)
        ostatok = [list(n) + [None] for n in ns if not any(f[0] <= n[0] < f[1] for f in fr)]
        return sorted(out + ostatok, key=lambda n: n[0]), dobavleno

    if g.drobit_pod_slogi:
        noty, db = drobit(noty, frazy)
        print('шаг 6: подгонка под слоги расшифровки: %+d нот -> всего %d' % (db, len(noty)))

    if g.slit_unisony:
        noty, su = slit_unisony(noty, g.shhel)
        print('слито осколков одной высоты: %d -> нот %d' % (su, len(noty)))
    if g.bez_prorezhivaniya:
        print('шаг 6: прореживание отключено')
    else:
        noty, sl = proredit(noty, frazy)
        print('шаг 6: слияний осколков %d -> нот %d' % (sl, len(noty)))

    # квантование в единицы
    sob = []
    for n in noty:
        t0, t1, v = n[0], n[1], n[2]
        fi = n[3] if len(n) > 3 else None
        u0 = int(round(float(v_doli(t0)) * ed_v_dole / g.setka)) * g.setka
        u1 = int(round(float(v_doli(t1)) * ed_v_dole / g.setka)) * g.setka
        if u1 <= u0: u1 = u0 + g.setka
        sob.append([u0, u1, v + g.sdvig, fi])
    sob.sort(key=lambda e: e[0])
    # коллизии: обрезать предыдущую, при нулевой длине — выбросить
    # при --drobit-pod-slogi ноту терять нельзя: счёт слогов расшифровки должен сойтись,
    # поэтому столкнувшуюся ноту сдвигаем на свободный слот сетки, а не выбрасываем
    if g.drobit_pod_slogi:
        zanyato = set()
        for e in sob:
            u = e[0]
            while u in zanyato: u += g.setka
            sdvig_u = u - e[0]
            e[0] = u; e[1] = max(u + g.setka, e[1] + sdvig_u)
            zanyato.add(u)
        sob.sort(key=lambda e: e[0])
    chist, poteryano, spaseno = [], 0, 0
    mind = 1 if g.spasat else g.setka
    for e in sob:
        if chist and e[0] <= chist[-1][0]:
            if g.spasat and chist[-1][0] + 1 < e[1]:
                e[0] = chist[-1][0] + 1; spaseno += 1
            else:
                poteryano += 1; continue
        if chist and e[0] < chist[-1][1]:
            if e[0] - chist[-1][0] >= mind: chist[-1][1] = e[0]
            elif g.spasat and e[0] - chist[-1][0] >= 1:
                chist[-1][1] = e[0]; spaseno += 1
            else: poteryano += 1; continue
        if e[1] <= e[0]: e[1] = e[0] + 1
        chist.append(e)
    if g.spasat: print('спасено нот дроблением до 1/32: %d' % spaseno)
    print('квантование (сетка %d/32): нот %d, потеряно на коллизиях %d'
          % (g.setka, len(chist), poteryano))

    vsego_ed = int(math.ceil(float(v_doli(g.konec)) * ed_v_dole / ed_v_takte)) * ed_v_takte

    def v_cepochku(sobytiya):
        cep, u = [], 0
        for e in sobytiya:
            u0, u1, v = e[0], e[1], e[2]
            if u0 > u: cep.append(('z', u, u0 - u, None))
            cep.append(('n', u0, u1 - u0, v)); u = u1
        if u < vsego_ed: cep.append(('z', u, vsego_ed - u, None))
        return cep

    def po_taktam_iz(cep):
        d = {}
        for tip, u0, dl, v in cep:
            while dl > 0:
                takt = u0 // ed_v_takte
                v_takte = ed_v_takte - (u0 % ed_v_takte)
                kus = min(dl, v_takte)
                d.setdefault(takt, []).append((tip, u0, kus, v, kus < dl))
                u0 += kus; dl -= kus
        return d

    cep = v_cepochku(chist)
    ins_po_taktam = None
    if g.midi_ins:
        ins = noty_iz_midi(g.midi_ins)
        print('вторая линия: нот %d (%.1f-%.1f с)' % (len(ins), ins[0][0], ins[-1][1]))
        si = []
        for t0, t1, v in ins:
            u0 = int(round(float(v_doli(t0)) * ed_v_dole / g.setka)) * g.setka
            u1 = int(round(float(v_doli(t1)) * ed_v_dole / g.setka)) * g.setka
            if u1 <= u0: u1 = u0 + g.setka
            si.append([u0, u1, v + g.sdvig_ins])
        si.sort(key=lambda e: e[0])
        ch2, pot2 = [], 0
        for e in si:
            if ch2 and e[0] < ch2[-1][1]:
                if e[0] - ch2[-1][0] >= g.setka: ch2[-1][1] = e[0]
                else: pot2 += 1; continue
            if ch2 and e[0] == ch2[-1][0]: pot2 += 1; continue
            ch2.append(e)
        print('вторая линия после квантования: нот %d, потеряно %d' % (len(ch2), pot2))
        ins_po_taktam = po_taktam_iz(v_cepochku(ch2))

    akk = [] if g.bez_akkordov else akkordy_iz_lab(g.chord, v_doli, ed_v_dole)
    sek = []     # (nomer_takta, imya)
    for p in g.sekcii.split(','):
        s, imya = p.split(':')
        sek.append((int(round(float(v_doli(float(s))) * ed_v_dole / ed_v_takte)), imya))

    po_taktam = po_taktam_iz(cep)
    vsego_taktov = vsego_ed // ed_v_takte

    # текст партитуры
    sek_po_taktu = {t: i for t, i in sek}
    akk_i = 0
    stroki, cur_akk = [], None
    sistemy = []          # [(metka|None, [takty])]
    t = 0
    while t < vsego_taktov:
        metka = sek_po_taktu.get(t)
        gran = min(vsego_taktov, t + 4)
        for tt in range(t + 1, gran):
            if tt in sek_po_taktu: gran = tt; break
        sistemy.append((metka, list(range(t, gran))))
        t = gran

    SVOI, ALT = tablica_kluchа(g.kluch)      # запись нот зависит от ключа, см. abc_vysota
    vyh = ['X:1', 'T:', 'M:' + g.metr, 'L:1/32', 'Q:1/4=%g' % g.temp,
           'V: Vocal clef=treble name="Vocal Melody" snm="Vocal"',
           'V: Ins clef=treble name="Ins Melody" snm="Inst."',
           'K:' + g.kluch]
    # ноты для лирики: (такт, порядок) -> высота; соберём попутно
    def stroka_golosa(takty, d, s_akkordami):
        nonlocal akk_i, cur_akk
        s = ''
        znaki_takta = {}
        for takt in takty:
            for tip, u0, dl, v, tyanet in d.get(takt, []):
                if s_akkordami:
                    while akk_i < len(akk) and akk[akk_i][0] <= u0:
                        if akk[akk_i][1] != cur_akk:
                            cur_akk = akk[akk_i][1]
                            s += '"%s"' % cur_akk
                        akk_i += 1
                mn = razbit_dlitelnost(dl)
                if tip == 'z':
                    s += ''.join('z%d' % m for m in mn)
                else:
                    im = znak_v_takte(abc_vysota(v, SVOI, ALT), v, ALT, znaki_takta)
                    s += '-'.join('%s%d' % (im, m) for m in mn)
                    if tyanet: s += '-'
            s += '|'
            znaki_takta.clear()
        return s

    for metka, takty in sistemy:
        if metka: vyh.append('% ' + metka)
        vyh.append('V: Vocal')
        vyh.append(stroka_golosa(takty, po_taktam, True))
        vyh.append('V: Ins')
        if ins_po_taktam is None:
            vyh.append('Z%d|' % len(takty))
        else:
            vyh.append(stroka_golosa(takty, ins_po_taktam, False))
    open(g.vyhod, 'w', encoding='utf-8').write('\n'.join(vyh) + '\n')
    print('партитура: %s (%d тактов, %d систем)' % (g.vyhod, vsego_taktov, len(sistemy)))

    # ---------- шаг 9: лирика, строка на фразу, токен на ноту ----------
    gr_sek = [t * ed_v_takte for t, _ in sek] + [vsego_ed]
    imena = [i for _, i in sek]
    TEG = {'intro': 'Intro', 'verse': 'Verse', 'chorus': 'Chorus',
           'interlude': 'Interlude', 'outro': 'Outro', 'bridge': 'Bridge'}
    # границы фраз в единицах
    gr_fraz = [float(v_doli(f[0])) * ed_v_dole for f in frazy] + [float(vsego_ed)]
    def nomer(gr, u):
        k = 0
        for i in range(len(gr) - 1):
            if gr[i] <= u: k = i
        return k
    # строка лирики = (секция, фраза): нота наследует секцию по тактовой черте,
    # фразу — по времени, поэтому лирика сходится с партитурой нота в ноту
    gruppy = []
    for nn in chist:
        u0, u1, v = nn[0], nn[1], nn[2]
        si = nomer(gr_sek, u0)
        fi = nn[3] if len(nn) > 3 and nn[3] is not None else nomer(gr_fraz, u0)
        if gruppy and gruppy[-1][0] == si and gruppy[-1][1] == fi:
            gruppy[-1][2] += 1
        else:
            gruppy.append([si, fi, 1])
    bloki = [[] for _ in imena]
    # 04.11.2026: фраза, разрезанная границей секции, продолжает слоги со своего места,
    # а не с первого (было «Ma re» + «Ma» вместо «Ma re» + «na»)
    sdelano = {}
    for si, fi, n in gruppy:
        slogi = frazy[fi][2]; o = sdelano.get(fi, 0)
        tok = [slogi[o + i] if o + i < len(slogi) else slogi[-1] for i in range(n)]
        sdelano[fi] = o + n
        bloki[si].append(' '.join(tok))
    razrezano = sum(1 for k in range(1, len(gruppy)) if gruppy[k][1] == gruppy[k - 1][1])
    if razrezano: print('ВНИМАНИЕ: фраз, разрезанных границей секции: %d' % razrezano)
    lir = []
    for i, imya in enumerate(imena):
        lir.append('[%s]' % TEG[imya])
        lir.extend(bloki[i]); lir.append('')
    open(g.lirika, 'w', encoding='utf-8').write('\n'.join(lir).rstrip() + '\n')
    tokenov = sum(len(s.split()) for b in bloki for s in b)
    print('лирика: %s (%d блоков, %d строк, %d токенов против %d нот)'
          % (g.lirika, len(imena), sum(len(b) for b in bloki), tokenov, len(chist)))
    print('слотов расшифровки %d, нот в партитуре %d' % (slotov, len(chist)))

if __name__ == '__main__':
    main()
