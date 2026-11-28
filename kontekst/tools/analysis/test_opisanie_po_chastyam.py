#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Самотест описания трека по частям (ремонт, шаг 2).
    python3 test_opisanie_po_chastyam.py"""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import opisanie_po_chastyam as O


class Ierarhiya(unittest.TestCase):
    # Правило из уха Laimis 15.11.2026: совпали две разметки (±3 с) — крупная часть; только новая (SongFormer) —
    # подчасть (повтор куплета, вступление голоса); только старая (allin1) — сомнительная граница.
    def test_divano(self):
        al = [(0, 'вступление'), (29.9, 'припев'), (43.4, 'куплет'), (68.5, 'куплет'), (108.2, 'припев')]
        sf = [(0, 'вступление'), (4.0, 'куплет'), (30.3, 'куплет'), (43.6, 'припев'), (57.0, 'припев'), (69.8, 'куплет'), (108.0, 'припев')]
        ch = O.ierarhiya(al, sf, 120)
        self.assertEqual([round(c['s']) for c in ch], [0, 30, 44, 70, 108])
        self.assertEqual([round(p['s']) for p in ch[0]['podchasti']], [0, 4])
        self.assertEqual([round(p['s']) for p in ch[2]['podchasti']], [44, 57])
        self.assertEqual(ch[-1]['e'], 120)

    def test_tolko_staraya_somnitelna(self):
        al = [(0, 'вступление'), (50, 'куплет'), (80, 'припев')]
        sf = [(0, 'вступление'), (50.5, 'куплет')]
        ch = O.ierarhiya(al, sf, 100)
        self.assertEqual(len(ch), 2)
        self.assertEqual(ch[1]['somnitelnye_granicy'], [80])

    def test_bez_songformer(self):
        ch = O.ierarhiya([(0, 'вступление'), (20, 'куплет')], [], 60)
        self.assertEqual([c['s'] for c in ch], [0, 20])


class Doli(unittest.TestCase):
    def test_dolya_v_otrezke(self):
        self.assertAlmostEqual(O.dolya([[0, 10], [20, 30]], 5, 25), 0.5)
        self.assertEqual(O.dolya([], 0, 10), 0.0)


if __name__ == '__main__':
    unittest.main(verbosity=1)
