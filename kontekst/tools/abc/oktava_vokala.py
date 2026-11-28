#!/usr/bin/env python3
"""oktava_vokala.py — поднять/опустить вокальную линию score.abc на целые октавы.

Зачем: в YuE2 тембр певца выбирает РЕГИСТР партитуры, а не теги стиля
(README yue2.cpp: "vocals sound an octave below the written pitch",
"in the semantic phase the score decides who sings"; линия, опущенная на
октаву, давала мужского певца на каждом seed даже при "female vocal" в теге).

Тональность, акциденты, аккордовые символы, длительности и паузы не трогаются —
меняется только октавный знак у нот голоса V: Vocal.

  python oktava_vokala.py score.abc 1 > score_vyshe.abc
"""
import re, sys

PC = {'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}
POLYA = re.compile(r'^[A-Za-z]:')
NOTA  = re.compile(r"([\^_=]*)([A-Ga-g])([',]*)")

def vysota(bukva, znaki):
    okt = (4 if bukva.isupper() else 5) + znaki.count("'") - znaki.count(',')
    return okt * 12 + PC[bukva.upper()]

def zapisat(bukva, okt):
    b = bukva.upper()
    if okt >= 5:
        return b.lower() + "'" * (okt - 5)
    return b + ',' * (4 - okt)

def sdvig(telo, oktav):
    """Сдвинуть все ноты строки тела на oktav октав. Аккорды в кавычках — мимо."""
    akkordy = []
    def spryatat(m):
        akkordy.append(m.group(0))
        return f'\x00{len(akkordy)-1}\x00'
    telo = re.sub(r'"[^"]*"', spryatat, telo)
    proverka = []
    def zamena(m):
        acc, bukva, znaki = m.groups()
        bylo = vysota(bukva, znaki)
        okt = (4 if bukva.isupper() else 5) + znaki.count("'") - znaki.count(',') + oktav
        novaya = zapisat(bukva, okt)
        proverka.append((bylo, vysota(novaya[0], novaya[1:])))
        return acc + novaya
    telo = NOTA.sub(zamena, telo)
    telo = re.sub(r'\x00(\d+)\x00', lambda m: akkordy[int(m.group(1))], telo)
    return telo, proverka

def main():
    put, oktav = sys.argv[1], int(sys.argv[2])
    golos = None
    vyhod, vse = [], []
    for stroka in open(put, encoding='utf-8').read().splitlines():
        if stroka.startswith('V:'):
            golos = stroka.split()[1] if len(stroka.split()) > 1 else golos
            vyhod.append(stroka); continue
        if not stroka.strip() or stroka.startswith('%') or POLYA.match(stroka):
            vyhod.append(stroka); continue
        if golos == 'Vocal':
            novaya, pr = sdvig(stroka, oktav)
            vyhod.append(novaya); vse += pr
        else:
            vyhod.append(stroka)
    plohie = [(a, b) for a, b in vse if b - a != oktav * 12]
    if plohie:
        sys.exit(f'ОТКАЗ: {len(plohie)} нот сдвинулись не на {oktav*12} полутонов: {plohie[:5]}')
    print('\n'.join(vyhod))
    print(f'нот голоса сдвинуто: {len(vse)}, каждая ровно на {oktav*12} полутонов', file=sys.stderr)

main()
