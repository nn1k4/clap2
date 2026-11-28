#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ОПИСАНИЕ ТРЕКА ПО ЧАСТЯМ — шаг 2 ремонта конвейера (REMONT_KONVEYERA.md), первая версия 21.11.2026.

Из того, что прошло пилот на ухо Laimis, собирает связное описание: крупные части и подчасти с таймкодами, кто поёт
(голос / солист / хор), какие дорожки звучат и что вступает, громче или тише предыдущей части, манера голоса (прямой тон,
слышимое вибрато), слова по фразам (Gemini). Метки времени ставит конвейер, а не языковая модель.

    python3 opisanie_po_chastyam.py baza<трек>      # → OPISANIE_PO_CHASTYAM.md и .json в папке трека

Правила (все — из ответов уха, UHO_*.md):
  части — две разметки: совпали allin1 и SongFormer (±3 с) → крупная часть; только SongFormer → подчасть (повтор,
          вступление голоса после вдоха); только allin1 → «сомнительная граница» (бывает посреди строки);
  голос — где его видят оба способа (sloi.json → golos_itog); если есть разделение pilot-002 — новая модель + способ 1;
  солист / хор — из pilot-002, с пометкой: верно, когда солист в другом регистре, чем хор;
  названия дорожек — НЕ названия инструментов («гитара» бывала контрабасом и синтезатором): пишутся как «дорожка …»;
  манера — только слышимое вибрато (от ±35 центов) и прямой тон.
"""
import argparse, json, os, re, statistics, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
CHAST = {'intro': 'вступление', 'verse': 'куплет', 'chorus': 'припев', 'bridge': 'переход', 'inst': 'проигрыш',
         'solo': 'проигрыш', 'break': 'проигрыш', 'interlude': 'проигрыш', 'outro': 'концовка', 'pre-chorus': 'перед припевом',
         'silence': 'тишина', 'start': 'начало', 'end': 'конец'}
DOROZHKA = {'drums': 'ударные', 'bass': 'низкие звуки (бас, орган, виолончель…)', 'other': '«всё остальное» (струнные, синтезатор, орган…)',
            'guitar': 'дорожка «гитара»', 'piano': 'дорожка «рояль / клавиши»'}
DOPUSK = 3.0


def j(p):
    try: return json.load(open(p, encoding='utf-8'))
    except Exception: return None

def mmss(s): s = int(round(s)); return '%d:%02d' % (s // 60, s % 60)


def ierarhiya(al, sf, dlit):
    """al, sf — [(начало, метка)]. → крупные части с подчастями (см. правила в шапке)."""
    A = [t for t, _ in al]; S = [t for t, _ in sf]
    krupnye = sorted({0.0} | {next(s for s in S if abs(s - a) <= DOPUSK) for a in A if any(abs(s - a) <= DOPUSK for s in S)})
    if not S: krupnye = sorted({0.0} | set(A))
    # склеить совпавшие границы ближе DOPUSK
    k2 = []
    for t in krupnye:
        if not k2 or t - k2[-1] > DOPUSK: k2.append(t)
    metka = lambda t, L: next((m for s, m in reversed(L) if s <= t + DOPUSK), '')
    chasti = []
    for i, s in enumerate(k2):
        e = k2[i + 1] if i + 1 < len(k2) else dlit
        pod = sorted({s} | {t for t in S if s + DOPUSK < t < e - DOPUSK})
        chasti.append({'s': s, 'e': e, 'metka': metka(s, sf or al),
                       'podchasti': [{'s': p, 'e': (pod[k + 1] if k + 1 < len(pod) else e), 'metka': metka(p, sf)} for k, p in enumerate(pod)],
                       'somnitelnye_granicy': [a for a in A if s + DOPUSK < a < e - DOPUSK and not any(abs(a - t) <= DOPUSK for t in S)]})
    return chasti


def dolya(otrezki, s, e):
    if e <= s: return 0.0
    return sum(max(0.0, min(b, e) - max(a, s)) for a, b in otrezki) / (e - s)


def gromkost(sloi, s, e):
    """Средняя громкость всех дорожек вместе в части, дБ (по окнам 1 с из sloi.json)."""
    import math
    st = sloi.get('sloi') or {}
    if not st: return None
    n = min(len(v['gromkost_db_1s']) for v in st.values())
    vals = []
    for i in range(int(s), min(int(e), n)):
        en = sum(10 ** (v['gromkost_db_1s'][i] / 10) for v in st.values())
        vals.append(10 * math.log10(en + 1e-12))
    return round(statistics.mean(vals), 1) if vals else None


def golos_otrezki(d, sl):
    """Голос: новая модель + способ 1, если есть pilot/razdel; иначе — итог двух старых способов."""
    rz = j(d + '/pilot/razdel/razdel.json')
    if rz and 'golos_bs1297__vocals' in (rz.get('gromkost_db_1s') or {}):
        import numpy as np, sloi as SL
        db = np.array(rz['gromkost_db_1s']['golos_bs1297__vocals'], float); pk = np.percentile(db, 99)
        bs = np.zeros(len(db), bool)
        for a, b in SL.otrezki((db > -55) & (db > pk - 45)): bs[int(a):int(b)] = True
        m1 = np.zeros(len(db), bool)
        for a, b in sl['sloi']['vocals']['otrezki_s']: m1[int(a):min(int(b), len(db))] = True
        return SL.otrezki(bs & m1), 'новая модель + способ 1'
    return (sl.get('golos_itog') or {}).get('otrezki_s', []), 'оба старых способа'


def solist_hor(d):
    rz = j(d + '/pilot/razdel/razdel.json')
    g = (rz or {}).get('gromkost_db_1s') or {}
    if 'solist_hor__vocals' not in g: return None
    import numpy as np, sloi as SL
    def akt(k):
        db = np.array(g[k], float); pk = np.percentile(db, 99)
        return SL.otrezki((db > -55) & (db > pk - 45))
    return {'solist': akt('solist_hor__vocals'), 'hor': akt('solist_hor__instrumental')}


def slova(d):
    txt = open(d + '/gemini/out_t0.txt', encoding='utf-8').read() if os.path.exists(d + '/gemini/out_t0.txt') else ''
    return [(int(m) * 60 + int(s), kto, t.strip()) for m, s, kto, t in re.findall(r'^\s*-?\s*\[(\d+):(\d+)\]\s*([A-Z]+):\s*(.*)', txt, re.M)]


def slova_uha(d):
    """Строки слов из разметки уха Laimis (RAZMETKA_UHA.json) — точнее Gemini (Divano: «Divano», а не «Tiva ro»)."""
    r = j(d + '/RAZMETKA_UHA.json')
    if not r: return None
    out = []
    for c in r.get('chasti', []):
        for p in (c.get('podchasti') or [c]):
            if p.get('stroki'): out.append((p['s'], p['e'], p['stroki']))
    return out


def kto_uha(d, s, e):
    """Кто поёт в части — по разметке уха (поле kto), если она есть."""
    r = j(d + '/RAZMETKA_UHA.json')
    if not r: return None
    g = r.get('golosa') or {}
    kto = []
    for c in r.get('chasti', []):
        if c.get('kto') and min(c['e'], e) - max(c['s'], s) > 2:
            for k in re.split(r'[^a-z_0-9]+', c['kto']):
                if k in g:
                    kor = re.sub(r'\s*\(.*?\)', '', g[k]).split(' — ')[0].strip()     # без пояснений в скобках
                    if kor not in kto: kto.append(kor)
    return ', '.join(kto) if kto else None


def opisat(d):
    ist = j(d + '/istochnik.json') or {}; dlit = ist.get('dlitelnost_s') or 0
    fa = j(d + '/full_analysis.json') or {}; a = next(iter(fa.values()), {}) if isinstance(fa, dict) else {}
    al = [(s['start'], CHAST.get(s['label'], s['label'])) for s in (a.get('структура_allin1') or {}).get('segments', [])
          if s.get('end', 0) - s.get('start', 0) > 1 and s.get('label') not in ('start', 'end')]
    sf = [(s['start'], CHAST.get(s['label'], s['label'])) for s in (j(d + '/songformer.json') or []) if s.get('label') not in ('end', 'silence')]
    sl = j(d + '/sloi.json') or {}; mg = j(d + '/manera_golosa.json') or {}
    sv = (j(d + '/SVODKA.json') or {}).get('priznaki') or {}
    golos, golos_kak = golos_otrezki(d, sl) if sl else ([], 'нет данных')
    sh = solist_hor(d); sl_words = slova(d); uho = slova_uha(d)
    prov = (sl.get('vokal_uvr') or {}).get('provaly_1s') or []
    est_solist = sh and sum(b - a for a, b in sh['solist']) > 10
    chasti = ierarhiya(al, sf, dlit)
    pred_gr = None; out = []
    for c in chasti:
        s, e = c['s'], c['e']
        g = gromkost(sl, s, e)
        zap = {'s': s, 'e': e, 'metka': c['metka'], 'golos_dolya': round(dolya(golos, s, e), 2),
               'gromkost_db': g, 'gromche_predydushchej_db': round(g - pred_gr, 1) if g is not None and pred_gr is not None else None}
        pred_gr = g if g is not None else pred_gr
        zvuchat = {DOROZHKA[k]: round(dolya(v.get('otrezki_s', []), s, e), 2) for k, v in (sl.get('sloi') or {}).items() if k in DOROZHKA}
        zap['dorozhki'] = {k: v for k, v in zvuchat.items() if v >= 0.3}
        zap['vstupayut'] = [(round(ev['t_s']), DOROZHKA.get(ev['sloj'], 'голос' if ev['sloj'] == 'vocals' else ev['sloj']))
                            for ev in sl.get('sobytiya', []) if ev['chto'] == 'вход' and s + 1 <= ev['t_s'] < e and ev['sloj'] in DOROZHKA]
        if sh:
            zap['solist_dolya'] = round(dolya(sh['solist'], s, e), 2); zap['hor_dolya'] = round(dolya(sh['hor'], s, e), 2)
        noty = [x for x in mg.get('dolgie_noty', []) if s <= x[0] < e]
        zap['vibrato_slyshno'] = [round(x[0]) for x in noty if x[4] and x[3] >= 35]
        zap['pryamyh_not'] = sum(1 for x in noty if x[3] < 10); zap['dolgih_not'] = len(noty)
        def slova_v(ps, pe):
            if uho:     # слова уха: строки той подчасти разметки, что больше всего перекрывается
                best = max(uho, key=lambda u: min(u[1], pe) - max(u[0], ps))
                if min(best[1], pe) - max(best[0], ps) > 0.5 * (pe - ps): return best[2], 'ухо'
            return [t for (tt, kto, t) in sl_words if ps - 1 <= tt < pe - 1 and kto == 'LEAD'], 'gemini'
        zap['podchasti'] = []
        for p in c['podchasti']:
            w, otkuda = slova_v(p['s'], p['e'])
            zap['podchasti'].append({'s': p['s'], 'e': p['e'], 'metka': p['metka'], 'slova': w, 'slova_iz': otkuda})
        # отрывисто / плавно: средняя доля провалов голоса (sloi.py), только где голос
        v = [prov[i] for i in range(int(s), min(int(e), len(prov))) if prov[i] is not None and dolya(golos, i, i + 1) > 0.5]
        zap['provaly'] = round(statistics.mean(v), 2) if len(v) >= 5 else None
        # паузы голоса ≥ 2 с внутри части
        zap['pauzy_golosa'] = [(round(a), round(b)) for a, b in
                               [(golos[k][1], golos[k + 1][0]) for k in range(len(golos) - 1)] if s <= a and b <= e and b - a >= 2]
        zap['somnitelnye_granicy'] = c['somnitelnye_granicy']
        ku = kto_uha(d, s, e)
        if ku: zap['kto_uho'] = ku
        out.append(zap)
    return {'trek': ist.get('nazvanie'), 'dlit_s': dlit, 'golos_kak': golos_kak, 'est_solist': bool(est_solist), 'razdelyali': bool(sh),
            'chasti': out, 'pribor': 'opisanie_po_chastyam.py v1 (21.11.2026)'}


def tekst(o):
    L = ['# %s — описание по частям (черновик конвейера)' % o['trek'], '',
         'Собрано прибором `opisanie_po_chastyam.py` из приборов, прошедших пилот на ухо. Времена — прибора; где есть разметка уха',
         '(`RAZMETKA_UHA.md`), верна она. Голос: %s. %s' % (o['golos_kak'],
         'Солист выделяется отдельно от хора (верить, если солист в другом регистре, чем хор).' if o['est_solist']
         else 'Солиста от хора отделяли, но отдельного солиста не нашли — поёт хор или один голос.' if o.get('razdelyali')
         else 'Солиста от хора в этом треке не отделяли (этот шаг сделан только для хоровых и любимых треков) — кто поёт, солист или хор, здесь не определено.'), '']
    for i, c in enumerate(o['chasti'], 1):
        L.append('## %d. %s–%s · %s' % (i, mmss(c['s']), mmss(c['e']), c['metka']))
        d = []
        gd = c['golos_dolya']
        d.append('голоса нет' if gd < 0.1 else 'голос звучит почти всё время' if gd > 0.8 else 'голос звучит %d %% времени' % round(100 * gd))
        if c.get('kto_uho'): d.append('поёт: ' + c['kto_uho'] + ' (по уху Laimis)')
        elif c.get('solist_dolya') is not None and gd >= 0.1 and o['est_solist']:
            sd, hd = c['solist_dolya'], c['hor_dolya']
            # ухо 21.11.2026: разделение солиста ненадёжно, когда солист и хор в одном регистре (Pie Jesu 2:50–3:07)
            d.append('по разделению — солист %d %%, хор %d %% (ненадёжно, если солист и хор в одном регистре)' % (round(100 * sd), round(100 * hd)))
        elif gd >= 0.1 and not o['est_solist'] and o.get('razdelyali'): d.append('поёт хор или один голос — отдельного солиста нет')
        if c['gromche_predydushchej_db'] is not None:
            x = c['gromche_predydushchej_db']
            d.append('громче предыдущей на %.0f дБ' % x if x >= 2 else 'тише предыдущей на %.0f дБ' % -x if x <= -2 else 'по громкости как предыдущая')
        L.append('- ' + '; '.join(d) + '.')
        if c.get('provaly') is not None:
            pv = c['provaly']
            if pv >= 0.42: L.append('- Поют отрывисто (короткие слоги, между ними провалы).')
            elif pv <= 0.36: L.append('- Поют плавно, тянуто.')
        if c.get('pauzy_golosa'): L.append('- Голос замолкает: ' + ', '.join('%s–%s' % (mmss(a), mmss(b)) for a, b in c['pauzy_golosa']) + '.')
        if c['dorozhki']: L.append('- Звучат: ' + ', '.join(c['dorozhki']) + '.')
        if c['vstupayut']: L.append('- Вступает: ' + ', '.join('%s в %s' % (n, mmss(t)) for t, n in c['vstupayut']) + '.')
        if c['dolgih_not'] >= 3 and c['golos_dolya'] >= 0.1:
            m = []
            if c['pryamyh_not'] / c['dolgih_not'] >= 0.4: m.append('долгие ноты ровные, без дрожания (%d из %d)' % (c['pryamyh_not'], c['dolgih_not']))
            if c['vibrato_slyshno']: m.append('слышимое вибрато около %s' % ', '.join(mmss(t) for t in c['vibrato_slyshno'][:4]))
            if m: L.append('- Голос: ' + '; '.join(m) + '.')
        for p in c['podchasti']:
            sl = (' — «' + ' / '.join(p['slova'][:6]) + '»' + (' (слова — ухо Laimis)' if p.get('slova_iz') == 'ухо' else '')) if p['slova'] else ''
            L.append('  - %s–%s %s%s' % (mmss(p['s']), mmss(p['e']), p['metka'], sl))
        if c['somnitelnye_granicy']:
            L.append('  - (старая разметка ставит ещё границу в %s — сомнительно)' % ', '.join(mmss(t) for t in c['somnitelnye_granicy']))
        L.append('')
    return '\n'.join(L)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('papki', nargs='+')
    a = ap.parse_args()
    for d in a.papki:
        o = opisat(d.rstrip('/'))
        json.dump(o, open(d.rstrip('/') + '/OPISANIE_PO_CHASTYAM.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        open(d.rstrip('/') + '/OPISANIE_PO_CHASTYAM.md', 'w', encoding='utf-8').write(tekst(o))
        print(os.path.basename(d.rstrip('/')), ': частей', len(o['chasti']), ', подчастей', sum(len(c['podchasti']) for c in o['chasti']))
