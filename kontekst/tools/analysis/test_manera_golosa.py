#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Самотест прибора манеры голоса на синтетике с известной правдой (пилот ремонта, шаг 1).
    python test_manera_golosa.py"""
import os, sys, unittest
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import manera_golosa as M

SR = 16000

def golos(f0, sek, vibr_gc=0.0, vibr_centy=0.0, amp=0.3):
    """Голосоподобный сигнал: основной тон + 4 гармоники, вибрато синусом по высоте."""
    t = np.arange(int(sek * SR)) / SR
    f = f0 * 2 ** (vibr_centy * np.sin(2 * np.pi * vibr_gc * t) / 1200.0)
    faza = 2 * np.pi * np.cumsum(f) / SR
    return (amp * sum(np.sin(k * faza) / k for k in range(1, 5))).astype('float32')

def tishina(sek): return np.zeros(int(sek * SR), dtype='float32')


class Manera(unittest.TestCase):
    def test_vibrato(self):
        r = M.razobrat(golos(440, 3.0, vibr_gc=5.5, vibr_centy=60), SR)
        self.assertAlmostEqual(r['vibrato_gc_mediana'], 5.5, delta=0.4)
        self.assertAlmostEqual(r['vibrato_glubina_centov_mediana'], 60, delta=12)
        self.assertLess(r['pryamoj_ton_dolya'], 0.2)

    def test_neslyshnoe_kolebanie(self):
        # ±20 центов — колебание есть, но на слух его нет (калибровка ухом 14.11.2026)
        r = M.razobrat(golos(440, 3.0, vibr_gc=6.0, vibr_centy=20), SR)
        self.assertEqual(r['slyshimoe_vibrato_not'], 0)

    def test_medlennoe_ne_vibrato(self):
        # 3 Гц ±80 — это не вибрато (смена голоса/ноты), прибор не должен его засчитывать
        r = M.razobrat(golos(440, 3.0, vibr_gc=3.0, vibr_centy=80), SR)
        self.assertIsNone(r['vibrato_gc_mediana'])

    def test_slyshimoe(self):
        r = M.razobrat(golos(440, 3.0, vibr_gc=5.5, vibr_centy=60), SR)
        self.assertGreaterEqual(r['slyshimoe_vibrato_not'], 1)

    def test_pryamoj_ton(self):
        r = M.razobrat(golos(440, 3.0), SR)
        self.assertGreater(r['pryamoj_ton_dolya'], 0.8)
        self.assertIsNone(r['vibrato_gc_mediana'])

    def test_frazy_i_vdohi(self):
        # три фразы по 2 с с паузами 0.8 с — три фразы, медиана длины 2 с
        y = np.concatenate([golos(330, 2), tishina(0.8), golos(392, 2), tishina(0.8), golos(440, 2)])
        r = M.razobrat(y, SR)
        self.assertEqual(r['fraz'], 3)
        self.assertAlmostEqual(r['fraza_s_mediana'], 2.0, delta=0.25)

    def test_registr(self):
        r = M.razobrat(golos(220, 2.0), SR)          # A3
        self.assertAlmostEqual(r['vysota_midi_p50'], 57, delta=0.5)

    def test_skolzhenie(self):
        # плавный подъезд на кварту за 0.3 с — портаменто
        t = np.arange(int(0.3 * SR)) / SR
        f = 330 * 2 ** ((5 * t / 0.3) / 12)
        faza = 2 * np.pi * np.cumsum(f) / SR
        glide = (0.3 * sum(np.sin(k * faza) / k for k in range(1, 5))).astype('float32')
        y = np.concatenate([golos(330, 1.0), glide, golos(440, 1.0)])
        r = M.razobrat(y, SR)
        self.assertGreaterEqual(r['skolzhenij'], 1)

    def test_bez_golosa(self):
        r = M.razobrat(tishina(3.0), SR)
        self.assertEqual(r['fraz'], 0); self.assertIsNone(r['vysota_midi_p50'])


if __name__ == '__main__':
    unittest.main(verbosity=1)
