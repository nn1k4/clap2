#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Самотест: сдвиг мелодии партитуры YuE2 на октаву по частям.
    python3 test_oktava_sekcij.py"""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import oktava_sekcij as O


class Sdvig(unittest.TestCase):
    def test_vniz(self):
        self.assertEqual(O.sdvinut_stroku('"Cm"z4e4c\'8B4_B4|', -1), '"Cm"z4E4c8B,4_B,4|')

    def test_vverh(self):
        self.assertEqual(O.sdvinut_stroku('E4B,4c8', +1), "e4B4c'8")

    def test_akkordy_ne_trogat(self):
        self.assertEqual(O.sdvinut_stroku('"Eb/G"g8', -1), '"Eb/G"G8')

    def test_tolko_vybrannye_sekcii(self):
        abc = 'X:1\nK:Cm\n% verse\nV: Vocal\ne4g4|\nV: Ins\nZ2|\n% chorus\nV: Vocal\ne4g4|\n'
        out = O.sdvinut_abc(abc, {'verse'}, -1)
        self.assertIn('% verse\nV: Vocal\nE4G4|', out)
        self.assertIn('% chorus\nV: Vocal\ne4g4|', out)


if __name__ == '__main__':
    unittest.main(verbosity=1)
