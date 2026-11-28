#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ЧТО НА ДОРОЖКЕ: слушающая модель (Gemini) называет, что реально звучит на ОТДЕЛЬНОЙ дорожке (стеме).
Пилот ремонта, 14.11.2026. Повод — ухо Laimis: разделитель кладёт в «гитару» мужской бас а капеллы, синтезатор и
неизвестный инструмент; «рояль» — синтезатор. Название дорожки — не название инструмента. Вопрос задаётся по
дорожке без остального трека, чтобы модель не угадывала по жанру; ответ — второй свидетель (закон №7), решает ухо.

    python3 chto_v_dorozhke.py <дорожка.mp3> [...] --out chto_v_dorozhke.json

Ключи и ротация моделей — как в gemini_slova.py (ключ не печатается).
"""
import argparse, json, os, sys, time, urllib.error
sys.path.insert(0, 'baza')
import gemini_slova as G

PROMPT = """Это ОДНА дорожка, которую программа вырезала из музыкальной записи (её назвали «%s», но программа часто ошибается
с названием). Послушай и скажи, что на ней РЕАЛЬНО звучит. Не угадывай по жанру и не называй то, чего не слышно.
Если там только обрывки, призвуки других инструментов или шум — так и скажи.
Ответ строго в формате, по строке на источник звука, от самого заметного:
ИСТОЧНИК: <инструмент или голос, как можно точнее: например «мужские голоса поют низкие слоги», «арфа», «синтезатор-пэд»,
«электропиано», «контрабас щипком», «орган», «щётки по малому барабану»> | УВЕРЕННОСТЬ: высокая/средняя/низкая | ГДЕ: мм:сс–мм:сс, ...
Последней строкой: ВЫВОД: <одной фразой, что это за дорожка на самом деле>"""

KLUCHI = ['GeminiApiKey.txt', 'GeminiApiKey3.txt', 'GeminiApiKey2.txt']
MODELI = ['gemini-3.8-flash', 'gemini-3.7-flash', 'gemini-3.6-flash']


def sprosit(put, imya):
    G.PROMPT = PROMPT % imya             # sprosit из gemini_slova берёт текст из G.PROMPT
    for kf in KLUCHI:
        try: kl = open(kf).read().strip()
        except OSError: continue
        for m in MODELI:
            try:
                txt, _ = G.sprosit(m, kl, put, 0.0, timeout=600)
                if txt.strip(): return {'otvet': txt.strip(), 'model': m}
            except urllib.error.HTTPError as e:
                if e.code in (429, 402, 403): break          # квота ключа — следующий ключ
                if e.code >= 500: time.sleep(5); continue    # перегрузка — следующая модель
                return {'oshibka': 'HTTP %s' % e.code}
            except TimeoutError: continue                    # тайм-аут — следующая модель
            except Exception as e: return {'oshibka': repr(e)[:200]}
    return {'oshibka': 'квота: все ключи исчерпаны'}


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('dorozhki', nargs='+'); ap.add_argument('--out', required=True)
    ap.add_argument('--imena', help='имена дорожек через запятую (по умолчанию — имя файла)')
    a = ap.parse_args()
    imena = a.imena.split(',') if a.imena else [os.path.splitext(os.path.basename(p))[0] for p in a.dorozhki]
    try: rez = json.load(open(a.out, encoding='utf-8'))
    except Exception: rez = {}
    for p, im in zip(a.dorozhki, imena):
        if 'otvet' in rez.get(im, {}): continue      # ошибка/тайм-аут прошлого раза — повторить
        rez[im] = dict(sprosit(p, im), fajl=p); time.sleep(4)
        json.dump(rez, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print(im, '→', (rez[im].get('otvet') or rez[im].get('oshibka', ''))[-200:].replace('\n', ' / '), flush=True)
