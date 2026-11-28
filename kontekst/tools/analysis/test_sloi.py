#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Самотест прибора слоёв на синтетике с известной правдой.
    python3 test_sloi.py"""
import os, sys, tempfile, unittest
import numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sloi

SR = 22050

def ton(f, dl, amp=0.3):
    t = np.arange(int(dl * SR)) / SR
    return (amp * np.sin(2 * np.pi * f * t)).astype('float32')

def kusok(dl_vsego, s, po, sig):
    y = np.zeros(int(dl_vsego * SR), dtype='float32'); a = int(s * SR); y[a:a + len(sig)] = sig[:len(y) - a]
    return y


class Sloi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = tempfile.mkdtemp()
        # правда: бас 0–60; голос 10–30 и 40–55; ударные 20–60; рояль — только утечка (−50 дБ к басу)
        stemy = {'bass': ton(80, 60),
                 'vocals': kusok(60, 10, 30, ton(440, 20)) + kusok(60, 40, 55, ton(440, 15)),
                 'drums': kusok(60, 20, 60, (0.2 * np.random.RandomState(1).randn(40 * SR)).astype('float32')),
                 'piano': ton(1000, 60, amp=0.001), 'other': np.zeros(60 * SR, dtype='float32')}
        for k, y in stemy.items(): sf.write(os.path.join(cls.d, k + '.wav'), y, SR)
        cls.r = sloi.razobrat(cls.d)

    def test_otrezki_golosa(self):
        o = self.r['sloi']['vocals']['otrezki_s']
        self.assertEqual(len(o), 2)
        for (a, b), (ea, eb) in zip(o, [(10, 30), (40, 55)]):
            self.assertLessEqual(abs(a - ea), 1.5); self.assertLessEqual(abs(b - eb), 1.5)

    def test_bas_vsyo_vremya(self):
        self.assertEqual(len(self.r['sloi']['bass']['otrezki_s']), 1)
        self.assertGreater(self.r['sloi']['bass']['zvuchit_dolya'], 0.95)

    def test_utechka_ne_sloj(self):
        self.assertEqual(self.r['sloi']['piano']['otrezki_s'], [])
        self.assertEqual(self.r['sloi']['other']['otrezki_s'], [])

    def test_sobytiya_po_vremeni(self):
        s = [(e['sloj'], e['chto'], round(e['t_s'] / 5) * 5) for e in self.r['sobytiya']]
        self.assertEqual(s, [('bass', 'вход', 0), ('vocals', 'вход', 10), ('drums', 'вход', 20), ('vocals', 'уход', 30),
                             ('vocals', 'вход', 40), ('vocals', 'уход', 55), ('bass', 'уход', 60), ('drums', 'уход', 60)])

    def test_krivye_est(self):
        self.assertEqual(len(self.r['sloi']['vocals']['gromkost_db_1s']), 60)
        self.assertEqual(self.r['sloev_odnovremenno_max'], 3)

    def test_golos_itog_tolko_gde_oba(self):
        # голос «итог» — только там, где его видят оба способа (ухо Laimis 15.11.2026: каждый способ по отдельности
        # даёт ложный голос — способ 1 в Soleil d'hiver 0:06, способ 2 в Alla Figaro 2:10 и паузах Divano)
        d = tempfile.mkdtemp()
        sf.write(os.path.join(d, 'vocals.wav'), kusok(60, 5, 40, ton(440, 35)), SR)
        sf.write(os.path.join(d, 'other.wav'), ton(200, 60, amp=0.05), SR)
        uvr = os.path.join(d, 'uvr.wav'); sf.write(uvr, kusok(60, 15, 50, ton(440, 35)), SR)
        o = sloi.razobrat(d, uvr)['golos_itog']['otrezki_s']
        self.assertEqual(len(o), 1); self.assertLessEqual(abs(o[0][0] - 15), 1.5); self.assertLessEqual(abs(o[0][1] - 40), 1.5)

    def test_otryvisto_i_plavno(self):
        # стаккато (слоги по 0.12 с через 0.25 с) против тянутого звука: доля провалов голоса между слогами
        d = tempfile.mkdtemp(); y = ton(440, 20)
        t = np.arange(len(y)) / SR; y[(t % 0.25) > 0.12] *= 0.01
        sf.write(os.path.join(d, 'vocals.wav'), np.concatenate([y, ton(440, 20)]), SR)
        uvr = os.path.join(d, 'u.wav'); sf.write(uvr, np.concatenate([y, ton(440, 20)]), SR)
        pr = sloi.razobrat(d, uvr)['vokal_uvr']['provaly_1s']
        self.assertGreater(np.mean(pr[2:18]), 0.3); self.assertLess(np.mean(pr[22:38]), 0.05)

    def test_korotkij_proval_ne_uhod(self):
        # пауза голоса 1.5 с (вдох между фразами) — не «уход слоя»
        d = tempfile.mkdtemp()
        y = ton(440, 30); y[int(10 * SR):int(11.5 * SR)] = 0
        sf.write(os.path.join(d, 'vocals.wav'), y, SR)
        self.assertEqual(len(sloi.razobrat(d)['sloi']['vocals']['otrezki_s']), 1)


if __name__ == '__main__':
    unittest.main(verbosity=1)
