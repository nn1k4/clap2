#!/usr/bin/env python3
"""Только шаг gemini (слова песен) для первых N треков SPISOK, у кого машинный слой уже слит. Flamingo здесь не трогаем
(решение Laimis 06.11.2026: Flamingo для базы — на Kaggle acc3, домашние HF-квоты не тратить).
python3 tools/baza/gemini_vse.py --n 130 [--zhdat]
"""
import argparse, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import progon as P
ap = argparse.ArgumentParser(); ap.add_argument('--n', type=int, default=130); ap.add_argument('--zhdat', action='store_true')
a = ap.parse_args()
while True:
    ost = gotovo = 0
    for z in P.zagruzit_spisok()[:a.n]:
        t = P.Trek(z)
        if (t.otmetka('stemy') or {}).get('status') != 'gotovo': ost += 1; continue
        o = t.otmetka('gemini') or {}
        if o.get('status') in ('gotovo', 'propushcheno'): gotovo += 1; continue
        if not P.kvota_gemini_zhiva(): ost += 1; continue
        st = P.vypolnit(t, 'gemini', P.s_gemini, True)
        print(time.strftime('%H:%M'), os.path.basename(t.d), st, flush=True)
        if st in ('gotovo', 'propushcheno'):
            gotovo += 1; P.vypolnit(t, 'svodka', P.s_svodka, True)
        else: ost += 1
    print('gemini: готово %d, ждут %d' % (gotovo, ost), flush=True)
    if not a.zhdat or ost == 0: break
    time.sleep(900)
