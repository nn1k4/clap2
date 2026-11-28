#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ПАСПОРТ ТРЕКА И ПРОМПТ ИЗ ОПИСАНИЯ ПО ЧАСТЯМ — шаг 2 ремонта, версия 1 (22.11.2026).

    python3 pasport_i_promt.py baza<трек> [...]   # → PASPORT_I_PROMT.md и .json в папке трека

Вход: OPISANIE_PO_CHASTYAM.json (opisanie_po_chastyam.py), SOSTAV.json (состав исполнения из открытых источников и уха:
как назвать каждую дорожку на самом деле — «гитара» в Pie Jesu это арфа, в Divano её нет), dvizhenie.json (концовка).
Выход: паспорт из восьми строк (отчёт «Слепые зоны анализа 260 треков» §4) и проза для Treblo (Style, ≤ 997 знаков).

Правила перевода (отчёт §4, вердикты Laimis): событие вместо координаты; назвать носителей — кто ведёт, кто отвечает,
что несёт движение; только позитив (нежелательное — в поле Avoid тегами, не в прозе); рояль в Treblo не называть; без
имён артистов; без квадратных скобок; латиница. Точные BPM и тональность в прозу не идут (их сервис не исполняет).
Промпт — гипотеза: что зайдёт, решает ухо (закон №1).
v2 (26.11.2026): необязательные поля SOSTAV.json kto_en, risunok_en, vhod_en, konec_en (свой текст строки паспорта;
мужской солист, инструментал); manera_en = '' — строки манеры нет. Без них поведение v1.
"""
import argparse, json, os, re, statistics

STROKI = ['kto_vedyot_i_otvechaet', 'manera_golosa', 'risunok_melodii', 'nositel_dvizheniya', 'vhod_i_rost',
          'kontrast_i_vershina', 'prostranstvo', 'konec']
IMENA_STROK = {'kto_vedyot_i_otvechaet': 'кто ведёт и кто отвечает', 'manera_golosa': 'манера голоса',
               'risunok_melodii': 'рисунок мелодии', 'nositel_dvizheniya': 'носитель движения', 'vhod_i_rost': 'вход и рост',
               'kontrast_i_vershina': 'контраст и вершина', 'prostranstvo': 'пространство', 'konec': 'конец'}
KLYUCH_DOROZHKI = {'ударные': 'drums', 'низкие звуки (бас, орган, виолончель…)': 'bass', 'дорожка «гитара»': 'guitar',
                   'дорожка «рояль / клавиши»': 'piano', '«всё остальное» (струнные, синтезатор, орган…)': 'other'}
LIMIT = 997


def j(p):
    try: return json.load(open(p, encoding='utf-8'))
    except Exception: return None


def artikulyaciya(c):
    p = c.get('provaly')
    return 'otryvisto' if p is not None and p >= 0.42 else 'plavno' if p is not None and p <= 0.36 else None


def sobytiya(o, sost, uho=None):
    """События во времени: вступления дорожек (названных по составу), смена манеры, паузы, громкость."""
    dz = sost.get('dorozhki_en') or {}
    ev = []
    pred_art = None
    for i, c in enumerate(o['chasti']):
        art = artikulyaciya(c)
        if c['golos_dolya'] >= 0.3 and art and art != pred_art:
            ev.append({'t': c['s'], 'chto': 'art', 'art': art, 'nomer': i})
            pred_art = art
        for t, imya in c.get('vstupayut', []):
            k = KLYUCH_DOROZHKI.get(imya)
            if k and dz.get(k): ev.append({'t': t, 'chto': 'vhod', 'kto': dz[k]})
        if not (uho and 'golos_pauzy' in uho):       # паузы прибора — только если нет разметки уха
            for a, b in c.get('pauzy_golosa', []):
                ev.append({'t': a, 'chto': 'pauza', 'dl': b - a})
        g = c.get('gromche_predydushchej_db')
        if g is not None and abs(g) >= 4: ev.append({'t': c['s'], 'chto': 'gromkost', 'db': g})
    if uho and 'golos_pauzy' in uho:                 # ухо Laimis: паузы голоса (Pie Jesu — не дольше 2 с)
        for a, b in uho['golos_pauzy']:
            if a > 0: ev.append({'t': a, 'chto': 'pauza', 'dl': b - a})
    for x in sost.get('osobye_sobytiya_en', []):
        # [время, событие, (где: «Before the second verse» / «Near the end»…)] — место словами, а не координатой
        ev.append({'t': x[0], 'chto': 'osoboe', 'txt': x[1], 'gde': x[2] if len(x) > 2 else None})
    # первое вступление каждой дорожки — только раз
    vid = set(); out = []
    for e in sorted(ev, key=lambda e: e['t']):
        if e['chto'] == 'vhod':
            if e['kto'] in vid: continue
            vid.add(e['kto'])
        out.append(e)
    return out


def pasport(d):
    o = j(d + '/OPISANIE_PO_CHASTYAM.json'); sost = j(d + '/SOSTAV.json') or {}
    dv = (j(d + '/dvizhenie.json') or {}).get('smes', {}).get('arka', {})
    gl = sost.get('golosa_en') or {}
    ch = o['chasti']
    # 1. кто ведёт и кто отвечает
    if sost.get('kto_en'):                       # v2: свой текст (мужской солист, инструментал, поп-вокал)
        kto = sost['kto_en']
    elif gl.get('solist'):
        kto = '%s leads; %s answer her lines, then %s, then both together' % (
            gl['solist'], gl.get('hor_vysokie', 'a choir'), gl.get('hor_nizkie', 'the low voices'))
    else:
        kto = '%s carries the song from start to end' % gl.get('hor', 'a choir')
    # 2. манера
    manera = sost.get('manera_en', 'natural tone')   # v2: '' у инструментала — строки манеры нет
    # 3. рисунок мелодии
    arts = [artikulyaciya(c) for c in ch if c['golos_dolya'] >= 0.3]
    if sost.get('risunok_en'):
        risunok = sost['risunok_en']
    elif 'otryvisto' in arts and 'plavno' in arts:
        risunok = 'chanted verses in short detached staccato syllables alternate with long gliding refrains that seem to fly'
    elif 'plavno' in arts or not arts:
        risunok = 'long legato phrases on held notes'
    else:
        risunok = 'short detached staccato syllables'
    # 4. носитель движения
    dz = sost.get('dorozhki_en') or {}
    nos = [v for k, v in dz.items() if v and k in ('guitar', 'drums', 'bass')]
    nositel = ' and '.join(nos[:2]) + ' keep the music moving' if nos else 'the voices themselves carry the motion'
    if sost.get('flejta_v_proigryshah'): nositel += '; a flute sings in the interludes'
    # 5. вход и рост
    # первое вступление голоса: первая подчасть со словами; иначе первая часть, где голос звучит больше трети времени
    pervyj_golos = next((p['s'] for c in ch for p in c['podchasti'] if p.get('slova')),
                        next((c['s'] for c in ch if c['golos_dolya'] >= 0.3), 0))
    intro = [dz.get(KLYUCH_DOROZHKI.get(im)) for t, im in ch[0].get('vstupayut', []) if t < pervyj_golos + 1]
    intro = [x for x in intro if x] or [dz.get('other') or 'soft instruments']
    dolgo = pervyj_golos >= 10
    vhod = ('it opens quietly on %s, and the voice enters only after a long hush' if dolgo else
            'after a brief opening on %s the voices enter at once') % ' and '.join(dict.fromkeys(intro))
    if sost.get('vhod_en'): vhod = sost['vhod_en']
    # 6. контраст и вершина
    gr = [(c['gromkost_db'], i) for i, c in enumerate(ch) if c.get('gromkost_db') is not None]
    pik = max(gr)[1] if gr else len(ch) - 1
    dolya_pika = ch[pik]['s'] / max(1, o['dlit_s'])
    kontrast = ('the music swells in waves and is fullest late, in the last refrains' if dolya_pika >= 0.6 else
                'the fullest moment comes in the middle, then the music settles')
    # 7. пространство
    prostr = sost.get('prostranstvo_en')
    # 8. конец
    k_db = dv.get('konec_minus_seredina_db')
    konec = ('the voices hold the last word long and slow while everything slowly fades into silence'
             if k_db is not None and k_db <= -15 else 'a clear full final chord, clean stop')
    if sost.get('konec_en'): konec = sost['konec_en']
    # эхо хора (по разметке уха): «вторая часть хора как эхом чуть тише повторяет»
    uho = j(d + '/RAZMETKA_UHA.json') or {}
    eho = any(p.get('eho') for c in uho.get('chasti', []) for p in (c.get('podchasti') or []))
    if eho: kto += ', and in the refrains its words are echoed softly by a second, third and fourth part of the choir, one over another'
    return {'kto_vedyot_i_otvechaet': kto, 'manera_golosa': manera, 'risunok_melodii': risunok, 'nositel_dvizheniya': nositel,
            'vhod_i_rost': vhod, 'kontrast_i_vershina': kontrast, 'prostranstvo': prostr, 'konec': konec,
            '_intro': list(dict.fromkeys(intro))}, o, sost


def proza(ps, ev, sost):
    uzhe = set(ps.get('_intro') or [])      # что уже названо во вступлении — второй раз не «вступает»
    ansambl = 'the band' if (sost.get('dorozhki_en') or {}).get('drums') else 'the instruments'
    """Связная проза по времени. Предложения по важности; лишнее отбрасывается, чтобы уложиться в LIMIT."""
    zhanr = (sost.get('zhanr_en') or 'song').rstrip('.')
    S = [(10, zhanr[0].upper() + zhanr[1:] + ('. In %s.' % ps['prostranstvo'] if ps.get('prostranstvo') else '.'))]
    S.append((9, ps['vhod_i_rost'][0].upper() + ps['vhod_i_rost'][1:] + '.'))
    S.append((10, ps['kto_vedyot_i_otvechaet'][0].upper() + ps['kto_vedyot_i_otvechaet'][1:] +
              (', with a %s.' % ps['manera_golosa'] if ps.get('manera_golosa') else '.')))
    S.append((9, 'The form: ' + ps['risunok_melodii'] + '.'))
    # события по ходу трека — главное, без координат
    perv = True
    for e in ev:
        if e['chto'] == 'vhod' and e['kto'] in uzhe: continue
        if e['chto'] == 'vhod' and not perv: S.append((6, 'Then %s come%s in.' % (e['kto'], '' if e['kto'].endswith('s') else 's')))
        elif e['chto'] == 'osoboe':
            gde = e.get('gde') or 'Later'
            S.append((8, '%s %s.' % (gde, e['txt'])))
        elif e['chto'] == 'pauza' and e['dl'] >= 3: S.append((5, 'Once the voices fall silent for a breath while %s play%s on.' % (ansambl, 's' if ansambl == 'the band' else '')))
        elif e['chto'] == 'gromkost' and e['db'] <= -8: S.append((7, 'Toward the end the whole song softens.'))
        if e['chto'] == 'vhod': perv = False
    S.append((8, ps['nositel_dvizheniya'][0].upper() + ps['nositel_dvizheniya'][1:] + '.'))
    S.append((8, ps['kontrast_i_vershina'][0].upper() + ps['kontrast_i_vershina'][1:] + '.'))
    # ANTI-HUM (validate_package.py): затухание в прошлых генерациях давало гул — в промпте характер оригинала
    # (долго тянут последнее слово) + разрешённый чёткий финал; в паспорте остаётся описание оригинала.
    konec = ps['konec']
    if 'fade' in konec and not sost.get('konec_en'): konec = 'the voices hold the last word long and slow, then a clear final chord, clean stop'
    S.append((10, 'At the end ' + konec))
    # убрать повторы и уложиться в лимит, выбрасывая наименее важное
    uniq = []
    for v, t in S:
        if t not in [x for _, x in uniq]: uniq.append((v, t))
    while len(' '.join(t for _, t in uniq)) > LIMIT:
        i = min(range(len(uniq)), key=lambda k: (uniq[k][0], -k)); uniq.pop(i)
    return ' '.join(t for _, t in uniq)


def sobrat(d):
    ps, o, sost = pasport(d)
    ev = sobytiya(o, sost, j(d + '/RAZMETKA_UHA.json'))
    pr = proza(ps, ev, sost)
    pr = re.sub(r'\s+', ' ', pr).strip()
    return {'trek': o['trek'], 'pasport': ps, 'sobytiya': ev, 'promt': pr, 'dlina': len(pr),
            'pribor': 'pasport_i_promt.py v2 (26.11.2026)', 'forma': 'Treblo Style (проза), без Avoid — Avoid только тегами',
            'PRIMECHANIE': 'гипотеза; что зайдёт — решает ухо Laimis (закон №1). Слова — отдельно, от сочинителя, 3-граммы = 0 (закон №2).'}


def tekst(r):
    L = ['# %s — паспорт и промпт (черновик конвейера)' % r['trek'], '',
         'Собрано `pasport_i_promt.py` из описания по частям (`OPISANIE_PO_CHASTYAM.md`) и состава (`SOSTAV.json`). Это гипотеза для',
         'генерации: что зайдёт, решает ухо. Слова песни сюда не входят — их пишет сочинитель, с проверкой 3-грамм.', '',
         '## Паспорт трека', '']
    for k in STROKI:
        if k.startswith('_'): continue
        L.append('- **%s:** %s' % (IMENA_STROK[k], r['pasport'][k] or '— (не измерено)'))
    L += ['', '## Промпт для Treblo (Style, %d знаков из 997)' % r['dlina'], '', '```', r['promt'], '```', '']
    return '\n'.join(L)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('papki', nargs='+')
    a = ap.parse_args()
    for d in a.papki:
        d = d.rstrip('/'); r = sobrat(d)
        json.dump(r, open(d + '/PASPORT_I_PROMT.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        open(d + '/PASPORT_I_PROMT.md', 'w', encoding='utf-8').write(tekst(r))
        print(os.path.basename(d), 'промпт', r['dlina'], 'знаков')
