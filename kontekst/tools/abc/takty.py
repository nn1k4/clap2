#!/usr/bin/env python3
"""Вывести такты линии V: Vocal из ABC по номерам: takty.py score.abc 12 19 23-25"""
import sys, re
def takty(put):
    t = []; v = None
    for l in open(put, encoding='utf-8'):
        l = l.rstrip('\n')
        if l.startswith('V:'): v = l.split()[1] if len(l.split()) > 1 else l[2:].strip(); continue
        if re.match(r'^[A-Za-z]:', l) or l.startswith('%') or not l.strip(): continue
        if v == 'Vocal': t += [x for x in l.split('|') if x.strip()]
    return t
T = takty(sys.argv[1]); nomera = []
for a in sys.argv[2:]:
    if '-' in a: x, y = map(int, a.split('-')); nomera += range(x, y + 1)
    else: nomera.append(int(a))
for n in nomera: print('%3d: %s' % (n, T[n - 1] if n <= len(T) else '—'))
