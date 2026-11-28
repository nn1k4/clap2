#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Самотест паспорта и промпта из описания по частям (ремонт, шаг 2).
    python3 test_pasport_i_promt.py"""
import os, re, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pasport_i_promt as P

BAZA = 'baza'
TREKI = ['0048_era_divano', '0208_john_rutter_requiem_pie_jesu']


class Pravila(unittest.TestCase):
    """Правила проекта для текста Treblo (AGENTS.md законы 4, 5, 10; отчёт «Слепые зоны» §4–5)."""
    @classmethod
    def setUpClass(cls):
        cls.r = {k: P.sobrat(BAZA + k) for k in TREKI}

    def test_dlina(self):
        for k, r in self.r.items(): self.assertLessEqual(len(r['promt']), 997, k)

    def test_tolko_latinica_i_bez_skobok(self):
        for k, r in self.r.items():
            self.assertTrue(all(ord(ch) < 128 for ch in r['promt']), k)
            self.assertNotIn('[', r['promt'], k)

    def test_bez_otricanij_i_royalya(self):
        for k, r in self.r.items():
            self.assertIsNone(re.search(r'\b(no|not|never|without|piano|keys|keyboard|rhodes)\b', r['promt'], re.I), k)

    def test_pasport_vosem_strok(self):
        for k, r in self.r.items():
            self.assertEqual([x for x in r['pasport'] if not x.startswith('_')], P.STROKI, k)

    def test_sobytiya_po_vremeni(self):
        for k, r in self.r.items():
            t = [s['t'] for s in r['sobytiya']]
            self.assertEqual(t, sorted(t), k)

    def test_dolgoe_vstuplenie_pie_jesu(self):
        # солистка вступает в 0:20 — промпт не должен говорить «голоса вступают сразу»
        self.assertIn('long hush', self.r['0208_john_rutter_requiem_pie_jesu']['promt'])

    def test_neverno_nazvannye_dorozhki_ne_v_tekste(self):
        # в Divano гитары нет (ухо Laimis) — слово guitar не должно появиться
        self.assertNotIn('guitar', self.r['0048_era_divano']['promt'].lower())


if __name__ == '__main__':
    unittest.main(verbosity=1)
