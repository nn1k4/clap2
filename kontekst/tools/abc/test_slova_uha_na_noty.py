#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Самотест: слова из разметки уха Laimis на ноты партитуры YuE2.
    python3 test_slova_uha_na_noty.py"""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import slova_uha_na_noty as S


class Slogi(unittest.TestCase):
    def test_latinskie_slogi(self):
        self.assertEqual(S.slogi_slova('Domine'), ['Do', 'mi', 'ne'])
        self.assertEqual(S.slogi_slova('requiem'), ['re', 'qui', 'em'])
        self.assertEqual(S.slogi_slova('Infana'), ['In', 'fa', 'na'])
        self.assertEqual(S.slogi_slova('aeternam'), ['ae', 'ter', 'nam'])
        self.assertEqual(S.slogi_slova('Jesu'), ['Je', 'su'])

    def test_chistka_stroki(self):
        # пометки уха в скобках и кириллица — не слова песни
        self.assertEqual(S.chistaya_stroka('Dona eis Domine (мальчишеский)'), 'Dona eis Domine')
        self.assertEqual(S.chistaya_stroka('Divano messiah (эхо: messiah)'), 'Divano messiah')
        self.assertEqual(S.chistaya_stroka('Messiah, messiah, mes...'), 'Messiah messiah mes')


class Podgonka(unittest.TestCase):
    def test_raspev_glasnoj(self):
        # нот больше, чем слогов: тянется гласная конца строки (как «a a a» в Largo)
        self.assertEqual(S.podognat([['Do', 'na']], 4), ['Do', 'na', 'a', 'a'])

    def test_slijanie(self):
        # слогов больше, чем нот: два слога на одну ноту, ноты не дробятся (решение Laimis для Divano)
        r = S.podognat([['Pi', 'e', 'Je', 'su']], 3)
        self.assertEqual(len(r), 3); self.assertEqual(''.join(r), 'PieJesu')

    def test_rovno(self):
        self.assertEqual(S.podognat([['a', 'b'], ['c']], 3), ['a', 'b', 'c'])


class Dyry(unittest.TestCase):
    def test_nota_bez_slova_prodolzhaet_glasnuyu(self):
        # 22.11.2026: ноты вне разметки (барабаны Divano 1:08–1:10) получали «a» → «хааа» на вдохе; теперь — гласная соседа
        self.assertEqual(S.zapolnit_dyry(['Do', None, None, 'na']), ['Do', 'o', 'o', 'na'])
        self.assertEqual(S.zapolnit_dyry([None, 'Re', 'qui']), ['e', 'Re', 'qui'])


if __name__ == '__main__':
    unittest.main(verbosity=1)
