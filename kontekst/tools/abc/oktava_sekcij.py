#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Сдвинуть мелодию (V: Vocal) партитуры YuE2 на октаву в выбранных частях.

22.11.2026, Divano: замер SwiftF0 показал, что YuE2 по партитуре v8 поёт почти на октаву выше оригинала (медиана MIDI
67.0 против 57.8) — отсюда «детский хор» в ухе Laimis. Регистр задаёт партитура, а не стиль.

    python3 oktava_sekcij.py score.abc vyhod.abc --sekcii verse --sdvig -1      # куплеты на октаву ниже
    python3 oktava_sekcij.py score.abc vyhod.abc --sekcii vse --sdvig -1        # вся мелодия на октаву ниже

Число нот и длительности не меняются (сверка слов `sverit_lirku.py` остаётся в силе); аккорды в кавычках не трогаются.
"""
import argparse, re

NOTA = re.compile(r"(\"[^\"]*\")|([\^=_]*)([A-Ga-g])([,']*)")


def oktava(bukva, znaki, n):
    """Нота ABC → на n октав (n = ±1, ±2…). c = C5? Нет: в ABC C — до первой октавы, c — второй, c' — третьей, C, — малой."""
    uroven = (1 if bukva.islower() else 0) + znaki.count("'") - znaki.count(',') + n
    b = bukva.upper()
    if uroven >= 1: return b.lower() + "'" * (uroven - 1)
    return b + ',' * (-uroven)


def sdvinut_stroku(s, n):
    def zam(m):
        if m.group(1): return m.group(1)                  # аккорд в кавычках
        return m.group(2) + oktava(m.group(3), m.group(4), n)
    # «z» (пауза) и «Z» (такты паузы) — не ноты: латинская z не входит в A-G
    return NOTA.sub(zam, s)


def sdvinut_abc(txt, sekcii, n):
    out = []; metka = None; vokal = False
    for l in txt.split('\n'):
        if l.startswith('%'): metka = l[1:].strip()
        elif l.startswith('V: Vocal'): vokal = True; out.append(l); continue
        elif l.startswith('V:') or re.match(r'^[A-Za-z]:', l): vokal = False
        elif vokal and l.strip() and ('vse' in sekcii or metka in sekcii):
            l = sdvinut_stroku(l, n)
        out.append(l)
    return '\n'.join(out)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('vhod'); ap.add_argument('vyhod')
    ap.add_argument('--sekcii', required=True, help='метки частей через запятую (verse,chorus…) или vse')
    ap.add_argument('--sdvig', type=int, default=-1, help='октав: -1 вниз, +1 вверх')
    a = ap.parse_args()
    t = sdvinut_abc(open(a.vhod, encoding='utf-8').read(), set(a.sekcii.split(',')), a.sdvig)
    open(a.vyhod, 'w', encoding='utf-8').write(t)
    print('oktava_sekcij: %s → %s, части %s, сдвиг %+d окт.' % (a.vhod, a.vyhod, a.sekcii, a.sdvig))
