#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Сверить лирику YuE2 с партитурой: блоков = меток, токенов в блоке = нот в секции.
Рассогласование здесь не даёт ни ошибки, ни предупреждения — только плохое пение.
Шаг 9 рецепта reports/Точная партитура из трёх приборов.md.
"""
import re, sys, argparse

def noty_po_sekciyam(put):
    """[(metka, chislo_not, chislo_fraz)] — фраза = отрезок нот между паузами >= 8 единиц."""
    sek, cur, metka = [], None, None
    for l in open(put, encoding='utf-8'):
        l = l.rstrip('\n')
        if l.startswith('%'):
            metka = l[1:].strip(); continue
        if l.startswith('V: Vocal'):
            cur = 'vocal'; continue
        if l.startswith(('V:', 'X:', 'T:', 'M:', 'L:', 'Q:', 'K:', 'Z')) or not l.strip():
            cur = None; continue
        if cur != 'vocal': continue
        s = re.sub(r'"[^"]*"', '', l)
        tok = re.findall(r"(z\d+|[\^=_]*[A-Ga-g][,']*\d+-?)", s)
        if not sek or (metka is not None and sek[-1][0] != metka):
            sek.append([metka, 0, 0, False])     # метка, нот, фраз, внутри фразы
            metka = None
        for t in tok:
            if t.startswith('z'):
                if int(t[1:]) >= 8: sek[-1][3] = False
            elif t.endswith('-'):
                if not sek[-1][3]: sek[-1][2] += 1; sek[-1][3] = True
                sek[-1][1] += 1                  # тай — продолжение той же ноты
            else:
                if not sek[-1][3]: sek[-1][2] += 1; sek[-1][3] = True
                sek[-1][1] += 1
    # тай: склеенные куски считать одной нотой
    return sek

def tochnyy_schet_not(put):
    """Число нотных событий (тай-цепочка = одна нота) по секциям."""
    sek, metka, idet, prodolzh = [], None, False, False
    for l in open(put, encoding='utf-8'):
        l = l.rstrip('\n')
        if l.startswith('%'): metka = l[1:].strip(); continue
        if l.startswith('V: Vocal'): idet = True; continue
        if l.startswith(('V: Ins', 'X:', 'T:', 'M:', 'L:', 'Q:', 'K:')) or l.startswith('Z'):
            idet = False; continue
        if not idet or not l.strip(): continue
        if not sek or metka is not None:
            sek.append([metka or (sek[-1][0] if sek else '?'), 0]); metka = None
        s = re.sub(r'"[^"]*"', '', l)
        # нота = токен высоты, не являющийся продолжением тая (тай живёт через строки)
        for t in re.findall(r"(z\d+|[\^=_]*[A-Ga-g][,']*\d+|-|\|)", s):
            if t == '-': prodolzh = True; continue
            if t == '|': continue
            if t.startswith('z'): prodolzh = False; continue
            if not prodolzh: sek[-1][1] += 1
            prodolzh = False
    return sek

def bloki_liriki(put):
    bloki, cur = [], None
    for l in open(put, encoding='utf-8'):
        l = l.rstrip('\n')
        if l.startswith('['):
            cur = [l.strip('[]'), []]; bloki.append(cur); continue
        if not l.strip(): continue
        if cur is not None: cur[1].append(l.split())
    return bloki

def main():
    a = argparse.ArgumentParser()
    a.add_argument('abc'); a.add_argument('lirika')
    g = a.parse_args()
    sek = tochnyy_schet_not(g.abc)
    bl = bloki_liriki(g.lirika)
    print('секций в партитуре: %d, блоков в лирике: %d' % (len(sek), len(bl)))
    oshibok = 0
    if len(sek) != len(bl):
        print('ОШИБКА: число секций не равно числу блоков'); oshibok += 1
    print('%-12s %8s %8s %6s %6s' % ('метка', 'нот', 'токенов', 'строк', 'Δ'))
    vn, vt = 0, 0
    for i in range(max(len(sek), len(bl))):
        m, n = (sek[i][0], sek[i][1]) if i < len(sek) else ('—', 0)
        t = sum(len(s) for s in bl[i][1]) if i < len(bl) else 0
        st = len(bl[i][1]) if i < len(bl) else 0
        vn += n; vt += t
        d = t - n
        print('%-12s %8d %8d %6d %+6d%s' % (m, n, t, st, d, '  <= РАСХОЖДЕНИЕ' if d else ''))
        if d: oshibok += 1
    print('ИТОГО нот %d, токенов %d, расхождение %+d' % (vn, vt, vt - vn))
    if oshibok:
        print('ПРОВАЛ: %d расхождений' % oshibok); sys.exit(1)
    print('ПРОЙДЕНО: токенов лирики ровно столько, сколько нот в партитуре')

if __name__ == '__main__':
    main()
