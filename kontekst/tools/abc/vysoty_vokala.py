#!/usr/bin/env python3
"""vysoty_vokala.py — вывести ноты линии V: Vocal с их временем и высотой.

Нужно, чтобы видеть, где мелодия уходит в низкий регистр: в YuE2 регистр
партитуры выбирает, кто поёт (вокал звучит октавой НИЖЕ написанного).

  python vysoty_vokala.py score.abc [--ot 150] [--do 185]
"""
import re, sys
PC = {'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}
IMYA = ['C','C#','D','D#','E','F','F#','G','G#','A','A#','B']
POLYA = re.compile(r'^[A-Za-z]:')
TOKEN = re.compile(r"([\^_=]*)([A-Ga-gzZ])([',]*)(\d*)")

def main():
    put = sys.argv[1]
    ot = float(sys.argv[sys.argv.index('--ot')+1]) if '--ot' in sys.argv else 0
    do = float(sys.argv[sys.argv.index('--do')+1]) if '--do' in sys.argv else 1e9
    L, Q, M = 32, 59, (2, 4)          # L:1/32, Q:1/4=59, M:2/4 — из заголовка
    for s in open(put, encoding='utf-8'):
        if s.startswith('L:'): L = int(s.split('/')[1])
        if s.startswith('Q:'): Q = float(s.strip().split('=')[1])
    sek_na_edinicu = (60.0 / Q) * (4.0 / L)   # длительность "1" при L:1/32
    golos, t = None, 0.0
    noty = []
    for s in open(put, encoding='utf-8').read().splitlines():
        if s.startswith('V:'):
            novyy = s.split()[1] if len(s.split()) > 1 else golos
            if novyy != golos and novyy == 'Vocal': t_vocal = t
            golos = novyy
            if golos == 'Vocal': t = t_vocal if 't_vocal' in dir() else 0.0
            continue
        if not s.strip() or s.startswith('%') or POLYA.match(s): continue
        if golos != 'Vocal': continue
        telo = re.sub(r'"[^"]*"', '', s)
        for acc, bukva, znaki, dlina in TOKEN.findall(telo):
            d = (int(dlina) if dlina else 1) * sek_na_edinicu
            if bukva in 'zZ':
                t += d * (1 if bukva == 'z' else L * M[0] / M[1])
                continue
            okt = (4 if bukva.isupper() else 5) + znaki.count("'") - znaki.count(',')
            pc = (PC[bukva.upper()] + (1 if '^' in acc else -1 if '_' in acc else 0)) % 12
            gerc = 440.0 * 2 ** ((okt * 12 + pc - 57) / 12.0)
            noty.append((t, f'{IMYA[pc]}{okt}', gerc, bukva + znaki))
            t += d
        t_vocal = t
    nizkie = [n for n in noty if ot <= n[0] <= do]
    print(f'нот голоса: {len(noty)}, в окне {ot}-{do} с: {len(nizkie)}')
    print(f'{"время":>8} {"нота":>6} {"звучит (окт. ниже)":>20}  запись')
    for t, imya, gerc, zapis in nizkie:
        zvuchit_okt = int(imya[-1]) - 1
        print(f'{int(t)//60}:{int(t)%60:02d}{"":>4} {imya:>6} {imya[:-1]+str(zvuchit_okt):>20}  {zapis}')

main()
