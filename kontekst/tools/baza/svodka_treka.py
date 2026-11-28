# -*- coding: utf-8 -*-
"""Свести всё измеренное по треку в один плоский SVODKA.json — для анализа базы.
Черновая версия: перечень шагов и файлов. Извлечение признаков дописывается ниже (izvlech)."""
import glob, json, os

def sobrat(d):
    sv = {'papka': d, 'shagi': {}}
    for f in sorted(glob.glob(os.path.join(d, '.shagi', '*.json'))):
        o = json.load(open(f, encoding='utf-8')); sv['shagi'][o['shag']] = o['status']
    try:
        sv['istochnik'] = json.load(open(os.path.join(d, 'istochnik.json'), encoding='utf-8'))
    except Exception: pass
    try:
        import izvlech
        sv['priznaki'] = izvlech.priznaki(d)
    except Exception as e:
        import traceback
        sv['priznaki_oshibka'] = traceback.format_exc()[-800:]
    out = os.path.join(d, 'SVODKA.json')
    json.dump(sv, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return out
