#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ПАРТИТУРА YuE2 → ФОРМАТ ACE MUSIC: смена размера — отдельной строкой `M:x/y`, а не внутри строки `[M:x/y]`.

26.11.2026, Pie Jesu. ACE Music v1.1 прочитал inline `[M:4/4]` неверно: потерял 2 такта вступления, сдвинул аккорды и
перемешал второй куплет (видно в score_abc, который сервис вернул для песни so_78b33f…). В собственной записи ACE
смена размера стоит отдельной строкой после `V: Vocal` и после `V: Ins`, а система (пара строк Vocal/Ins) рвётся на
месте смены. Здесь — то же самое; ноты, аккорды и части не меняются.

    python3 abc_dlya_ace.py score.abc score_ace.abc
"""
import re, sys


def main(vhod, vyhod):
    txt = open(vhod, encoding='utf-8').read().split('\n')
    hdr, body = [], []
    i = 0
    while i < len(txt) and not txt[i].startswith('K:'): hdr.append(txt[i]); i += 1
    hdr.append(txt[i]); i += 1
    tek = re.search(r'^M:(\S+)', '\n'.join(hdr), re.M).group(1)
    pishem = tek                                   # размер, объявленный последним
    lab = None
    while i < len(txt):
        l = txt[i]
        if l.startswith('% '): body.append(l); i += 1; continue
        if l.startswith('V: Vocal') and 'clef' not in l:
            vok = txt[i + 1]; i += 4                   # V: Vocal / линия / V: Ins / Z..
            # разрезать линию по [M:]
            kuski = []; cur_m = tek; buf = ''
            for bar in [b for b in vok.rstrip('|').split('|')]:
                m = re.match(r'^\[M:([^\]]+)\]', bar)
                if m:
                    if buf: kuski.append((cur_m, buf))
                    cur_m = m.group(1); bar = bar[m.end():]; buf = ''
                buf += bar + '|'
            if buf: kuski.append((cur_m, buf))
            for m_, b in kuski:
                n = b.count('|')
                body.append('V: Vocal')
                if m_ != pishem: body.append('M:' + m_)
                body.append(b)
                body.append('V: Ins')
                if m_ != pishem: body.append('M:' + m_)
                body.append('Z%d|' % n if n > 1 else 'Z|')
                pishem = m_
            tek = cur_m
            continue
        if l.strip(): body.append(l)
        i += 1
    open(vyhod, 'w', encoding='utf-8').write('\n'.join(hdr + body) + '\n')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
