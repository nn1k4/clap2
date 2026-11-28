#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""СЛОВА ДЛЯ ACE MUSIC v1.1 ИЗ ЛИРИКИ YuE2 (слоги) — целыми словами и строками, по частям партитуры.

26.11.2026. ACE Music v1.1 поёт присланную партитуру; его лирика — по строкам, части [verse]/[chorus] в том же
порядке, что `% части` партитуры (навык score-format/lyrics). Лирика YuE2 — слоги по одному на ноту; здесь слоги
собираются обратно в слова по образцу (строки слов Laimis/партитуры), распевные гласные («o o», «a a») отбрасываются,
строки — по строкам образца. Слово, разрезанное границей части, уходит в ту часть, где началось.

    python3 slova_ace_po_sekciyam.py lyrics_yue2.txt obrazec.txt > lyrics_ace.txt
"""
import re, sys


def norm(s): return re.sub(r'[^a-zà-ÿ]', '', s.lower())


def razobrat(yue):
    sek = []
    for l in yue.split('\n'):
        m = re.match(r'^\[(.+)\]$', l.strip())
        if m: sek.append([m.group(1).lower(), []]); continue
        if sek: sek[-1][1] += l.split()
    return sek


def slova(sek, obr_slova):
    """Слоги → слова; слово, начатое в части, дочитывается из следующих."""
    vse = [(i, t) for i, (_, ts) in enumerate(sek) for t in ts]
    po_sek = [[] for _ in sek]; j = 0
    slovar = sorted({norm(w): w for w in obr_slova}.items(), key=lambda x: -len(x[0]))
    while j < len(vse):
        hvost = ''
        najd = None
        for k in range(1, 12):
            if j + k > len(vse): break
            tok = norm(vse[j + k - 1][1])
            # распев: одиночная гласная, повторяющая последнюю гласную слова, — не новый слог
            if k > 1 and len(tok) == 1 and tok in 'aeiouy' and hvost and tok == [c for c in hvost if c in 'aeiouy'][-1]:
                pass
            else:
                hvost += tok
            for n, w in slovar:
                if n == hvost: najd = (k, w)
        if najd:
            chasti = [vse[j + x][0] for x in range(najd[0])]
            i0 = max(set(chasti), key=lambda c: (chasti.count(c), -c))      # где больше слогов; поровну — где начато
            po_sek[i0].append(najd[1]); j += najd[0]
        else: j += 1                                   # распевная гласная / обрывок — не слово
    return po_sek


def stroki(ws, obr_stroki):
    out, j = [], 0
    while j < len(ws):
        best = None
        for s in obr_stroki:
            n = len(s)
            if n and [norm(x) for x in ws[j:j + n]] == [norm(x) for x in s] and (not best or n > len(best)): best = s
        if best: out.append(' '.join(ws[j:j + len(best)])); j += len(best)
        else: out.append(ws[j]); j += 1
    # одиночные слова приклеить к предыдущей строке
    res = []
    for s in out:
        if res and ' ' not in s: res[-1] += ' ' + s
        else: res.append(s)
    return res


def main():
    yue, obr = open(sys.argv[1], encoding='utf-8').read(), open(sys.argv[2], encoding='utf-8').read()
    obr_stroki = [re.sub(r'[(),]', ' ', l).split() for l in obr.split('\n') if l.strip() and not l.strip().startswith('[')]
    sek = razobrat(yue)
    ps = slova(sek, [w for s in obr_stroki for w in s])
    # слово в конце части, с которого начинается строка образца, продолжающаяся в следующей части, — туда
    for i in range(len(ps) - 1):
        while ps[i] and ps[i + 1] and any(len(s) > 1 and norm(s[0]) == norm(ps[i][-1]) and
                [norm(x) for x in s[1:1 + len(ps[i + 1])]] == [norm(x) for x in ps[i + 1][:len(s) - 1]] for s in obr_stroki):
            ps[i + 1].insert(0, ps[i].pop())
    for (imya, _), ws in zip(sek, ps):
        print('[%s]' % imya)
        for s in stroki(ws, obr_stroki): print(s)
        print()


if __name__ == '__main__':
    main()
