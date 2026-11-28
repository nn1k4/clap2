#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Самотест арбитража (ремонт конвейера 13.11.2026, REMONT_KONVEYERA.md, шаг 0).
    python3 test_arbitr.py
Числа в тестах — настоящие, из папок базы (источник указан у каждого)."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arbitr as A


class Golos(unittest.TestCase):
    def test_tihij_golos_najden(self):
        # Niagara «Soleil d'hiver»: UVR 4.02 % (ниже порога 5), вокал htdemucs_6s 21.26 %
        r = A.golos_golosovanie(uvr=4.02, st6=21.26, ess=0.9, flam=True)
        self.assertTrue(r['est_golos']); self.assertGreaterEqual(r['za'], 2)

    def test_instrumental_ostayotsya_bez_golosa(self):
        r = A.golos_golosovanie(uvr=1.2, st6=0.8, ess=0.1, flam=False)
        self.assertFalse(r['est_golos']); self.assertFalse(r['sporno'])

    def test_odin_sudya_malo(self):
        # одна голова Essentia «voice» при пустых стемах голосом не считается, но спор помечается
        r = A.golos_golosovanie(uvr=0.9, st6=1.0, ess=0.93, flam=False)
        self.assertFalse(r['est_golos']); self.assertTrue(r['sporno'])

    def test_uvr_vyshe_poroga_ne_teryaem(self):
        # прежнее правило не ухудшается: UVR ≥ 5 % — шаги голоса идут, даже если остальные против
        r = A.golos_golosovanie(uvr=6.0, st6=1.0, ess=0.2, flam=False)
        self.assertTrue(r['est_golos']); self.assertTrue(r['sporno'])

    def test_bez_flamingo_tri_sudi(self):
        # на Kaggle Flamingo ещё нет: решают трое
        r = A.golos_golosovanie(uvr=4.9, st6=20.0, ess=None, flam=None)
        self.assertTrue(r['est_golos']); self.assertEqual(r['sudej'], 2)

    def test_flamingo_tekst(self):
        self.assertIs(A.flamingo_slyshit_golos('This is a purely instrumental piece with no vocals.'), False)
        self.assertIs(A.flamingo_slyshit_golos('Male vocals dominate, delivered in Latin.'), True)
        self.assertIsNone(A.flamingo_slyshit_golos('A slow ambient piece built on synth pads.'))

    def test_flamingo_soprano_ne_otricanie(self):
        # ревью: «no singing» ловилось внутри «sopra-no singing»
        self.assertIs(A.flamingo_slyshit_golos('Lead vocals by a mezzo-soprano singing in English.'), True)
        self.assertIs(A.flamingo_slyshit_golos('A boy soprano voice floats above the strings.'), True)

    def test_flamingo_otvet_po_punktam(self):
        self.assertIs(A.flamingo_slyshit_golos('Vocals: none.'), False)
        self.assertIs(A.flamingo_slyshit_golos('Voices: None, purely an instrumental piece.'), False)

    def test_flamingo_golos_vstupaet_pozzhe(self):
        self.assertIs(A.flamingo_slyshit_golos('There are no vocals in the intro; later a female voice enters.'), True)


class Temp(unittest.TestCase):
    def test_tri_urovnya_divano(self):
        # Divano: сетка 103.4, ощущаемый 51.7, пульс 25.7 (0048_era_divano)
        r = A.urovni_tempa(setka=103.4, oshch=51.7, puls=25.7)
        self.assertEqual(r['kratnost_setka_k_oshch'], 2)
        self.assertEqual(r['kratnost_setka_k_pulsu'], 4)
        self.assertEqual(r['urovnej_raznyh'], 3)

    def test_nekratno(self):
        r = A.urovni_tempa(setka=100.0, oshch=87.0, puls=None)
        self.assertIsNone(r['kratnost_setka_k_oshch']); self.assertTrue(r['nekratno'])

    def test_pereskok_urovnya_ne_plyvet(self):
        # Divano, куски 30 с: первый кусок вдвое быстрее — это перескок уровня, темп не плывёт
        r = A.puls_po_kuskam([1.161, 2.334, 2.345, 2.334, 2.334, 2.334, 2.334])
        self.assertEqual(r['pereskokov_urovnya'], 1); self.assertFalse(r['temp_plyvet'])
        self.assertLess(r['razbros_posle_privedeniya_proc'], 2)

    def test_polovina_na_dvuh_urovnyah(self):
        # ревью: при чётном числе кусков медиана падала между уровнями (1.5 для [1,1,2,2]) → ложное «плывёт»
        for k in ([1, 1, 2, 2], [0.5, 0.5, 0.5, 1, 1, 1]):
            r = A.puls_po_kuskam(k)
            self.assertFalse(r['temp_plyvet'], k); self.assertLess(r['razbros_posle_privedeniya_proc'], 2)

    def test_mauriat(self):
        r = A.puls_po_kuskam([0.441, 0.441, 0.441, 0.441, 0.877, 0.441])
        self.assertFalse(r['temp_plyvet']); self.assertEqual(r['pereskokov_urovnya'], 1)

    def test_nastoyashchee_rubato(self):
        r = A.puls_po_kuskam([1.00, 1.20, 1.35, 1.13, 0.85, 1.28])
        self.assertTrue(r['temp_plyvet']); self.assertEqual(r['pereskokov_urovnya'], 0)
        self.assertEqual(r['rovnost'], 'плывёт')

    def test_pochti_rovnyj(self):
        # те же пороги, что у прибора puls_i_roli: <5 ровный, 5–12 почти ровный, ≥12 плывёт
        r = A.puls_po_kuskam([1.00, 1.09, 1.21, 1.13, 0.95, 1.18])
        self.assertFalse(r['temp_plyvet']); self.assertEqual(r['rovnost'], 'почти ровный')

    def test_razbor_teksta_pulsa(self):
        t = 'период 2.3336 с = 25.7 в минуту (сила 0.798)\nпо кускам 30 с: 1.161 2.334 2.345\nразброс периода 19.0%\n'
        r = A.razbor_pulsa(t)
        self.assertEqual(r['v_minutu'], 25.7); self.assertEqual(r['kuski'], [1.161, 2.334, 2.345])

    def test_temp_iz_dolej(self):
        # 101 доля ровно через 0.5 с → 120.0, а не квантованное значение
        self.assertAlmostEqual(A.temp_iz_dolej([i * 0.5 for i in range(101)]), 120.0, places=2)


class Tonalnost(unittest.TestCase):
    def test_edinoglasno(self):
        r = A.tonalnost_bolshinstvo({'profili': [('C', 'minor')] * 5, 'sheetsage2': ('C', 'minor'), 'librosa': ('C', 'minor')})
        self.assertEqual(r['tonalnost'], 'C minor'); self.assertFalse(r['spor']); self.assertEqual(r['za'], 3)

    def test_profili_schitayutsya_odnim_svidetelem(self):
        # пять профилей — один алгоритм: 4 из 5 профилей не перевешивают двух других свидетелей
        r = A.tonalnost_bolshinstvo({'profili': [('E', 'minor')] * 4 + [('G', 'major')],
                                     'sheetsage2': ('G', 'major'), 'librosa': ('G', 'major')})
        self.assertEqual(r['tonalnost'], 'G major'); self.assertTrue(r['spor'])
        self.assertEqual(r['vid_spora'], 'параллельные'); self.assertTrue(r['lad_sporen'])

    def test_bemoli_i_diezy_odno(self):
        r = A.tonalnost_bolshinstvo({'profili': [('C#', 'major')] * 5, 'sheetsage2': ('Db', 'major'), 'librosa': ('C#', 'major')})
        self.assertFalse(r['spor'])

    def test_net_bolshinstva(self):
        r = A.tonalnost_bolshinstvo({'profili': [('C', 'major')] * 5, 'sheetsage2': ('G', 'major'), 'librosa': ('A', 'minor')})
        self.assertTrue(r['spor']); self.assertEqual(r['za'], 1); self.assertTrue(r['net_bolshinstva'])

    def test_bolshinstvo_profilej(self):
        self.assertEqual(A.bolshinstvo_profilej([('C', 'minor')] * 3 + [('Eb', 'major')] * 2), ((0, 'minor'), 3))


class Razmer(unittest.TestCase):
    def test_chetyre_chetverti(self):
        r = A.razmer_bolshinstvo(bt=4.0, allin1=4, ss2='4/4')
        self.assertEqual(r['razmer'], '4/4'); self.assertFalse(r['spor']); self.assertFalse(r['tryohdolnyj'])

    def test_tri_chetverti(self):
        r = A.razmer_bolshinstvo(bt=3.0, allin1=3, ss2='3/4')
        self.assertEqual(r['razmer'], '3/4'); self.assertTrue(r['tryohdolnyj'])

    def test_shest_vosmyh(self):
        r = A.razmer_bolshinstvo(bt=6.1, allin1=3, ss2='6/8')
        self.assertEqual(r['razmer'], '6/8'); self.assertTrue(r['tryohdolnyj']); self.assertFalse(r['spor'])

    def test_spor(self):
        r = A.razmer_bolshinstvo(bt=3.9, allin1=3, ss2='4/4')
        self.assertEqual(r['razmer'], '4/4'); self.assertTrue(r['spor'])

    def test_dve_chetverti_odnogo_sudi_ne_reshayut(self):
        # SheetSage2 пишет 2/4 там, где двое считают по четыре: числитель — по большинству, спор помечен
        r = A.razmer_bolshinstvo(bt=4.0, allin1=4, ss2='2/4')
        self.assertEqual(r['razmer'], '4/4'); self.assertFalse(r['spor']); self.assertTrue(r['spor_chislitelya'])

    def test_allin1_odna_dolya_musor(self):
        r = A.razmer_bolshinstvo(bt=4.0, allin1=1, ss2='4/4')
        self.assertEqual(r['sudej'], 2); self.assertEqual(r['razmer'], '4/4')

    def test_musor_v_bt(self):
        r = A.razmer_bolshinstvo(bt=0.8, allin1=4, ss2='4/4')
        self.assertEqual(r['razmer'], '4/4'); self.assertEqual(r['sudej'], 2)


class Soglasie(unittest.TestCase):
    PARY = {'partitura:a_t1.mid <путь> partitura:a_t2.mid': {'proc': 100.0},
            'sheetsage2 <путь> partitura:a_t1.mid': {'proc': 41.0},
            'sheetsage2 <путь> crepe': {'proc': 63.0},
            'sheetsage2 <путь> muscriptor_vokal_verh': {'proc': 55.0}}

    def test_dorozhki_odnogo_midi_ne_schitayutsya(self):
        r = A.soglasie_not(self.PARY)
        self.assertEqual(r['zvuk_max_proc'], 63.0)
        self.assertEqual(r['zvuk_s_partituroj_max_proc'], 41.0)
        self.assertEqual(r['partitury_mezhdu_soboj_max_proc'], 100.0)

    def test_korotkie_pary_ne_schitayutsya(self):
        # ревью: пара «звук <путь> партитура» из одного интервала давала 100 %
        r = A.soglasie_not({'sheetsage2 <путь> partitura:x_d11.mid': {'proc': 100.0, 'iz': 1, 'dlinnejshij_kusok': 1},
                            'sheetsage2 <путь> crepe': {'proc': 58.0, 'iz': 200, 'dlinnejshij_kusok': 20}})
        self.assertIsNone(r['zvuk_s_partituroj_max_proc']); self.assertEqual(r['zvuk_max_proc'], 58.0)

    def test_odin_istochnik_midi(self):
        self.assertTrue(A.odin_istochnik('partitura:lmd_Orinoco_Flow_Sail_Away_d01.mid', 'partitura:lmd_Orinoco_Flow_Sail_Away_d07.mid'))
        self.assertFalse(A.odin_istochnik('partitura:lmd_Mea_Culpa_d01.mid', 'partitura:mk_Meaculpa_d01.mid'))

    def test_pusto(self):
        r = A.soglasie_not({'partitura:a.mid <путь> partitura:b.mid': {'proc': 100.0}})
        self.assertIsNone(r['zvuk_max_proc'])

    def test_oktava(self):
        # SheetSage2 стоит на октаву выше голоса (медианы 79 против 67) → поправка −12
        self.assertEqual(A.popravka_oktavy(79, [67, 66]), -12)
        self.assertEqual(A.popravka_oktavy(68, [67, 66]), 0)
        self.assertEqual(A.popravka_oktavy(91, [67]), -24)
        self.assertIsNone(A.popravka_oktavy(79, []))


class FlamingoOdinSvidetel(unittest.TestCase):
    def test_sostav_tolko_nazvannoe_obeimi(self):
        r = A.flamingo_odin_svidetel(['Female vocals over piano and strings.', 'A soprano with strings and synth pads.'])
        self.assertEqual(r['instrumenty_obe_modeli'], ['strings']); self.assertEqual(r['pol'], 'женский')
        self.assertIn('один свидетель', r['POMETKA'])

    def test_pol_sporen(self):
        r = A.flamingo_odin_svidetel(['Male vocals dominate.', 'Mixed choir with a wordless female soprano.'])
        self.assertEqual(r['pol'], 'спорно')

    def test_pol_detskij_s_razdelitelem(self):
        r = A.flamingo_odin_svidetel(['A boys choir with a female soprano soloist.'])
        self.assertEqual(r['pol'], 'детский+женский')


if __name__ == '__main__':
    unittest.main(verbosity=1)
