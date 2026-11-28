# -*- coding: utf-8 -*-
"""АРБИТРАЖ СВИДЕТЕЛЕЙ — ремонт конвейера 13.11.2026 (REMONT_KONVEYERA.md, шаг 0).

До ремонта каждое спорное свойство трека решал ОДИН прибор: голос — порог UVR 5 %, тональность — один
профиль из пяти, темп — сетка beat_this без уровня счёта, размер — отношение, а не категория. Здесь
решение выносит большинство названных свидетелей, а расхождение остаётся в сводке флагом спора.

Всё считается из уже лежащих в папке трека JSON/текстов — аудио и стемы не нужны.
    python3 arbitr.py 0048_era_divano     # показать арбитраж трека
Самотест: python3 test_arbitr.py

Закон №7: головам не верить вслепую. Flamingo (обе модели) считается ОДНИМ судьёй, пять профилей
тональности Essentia — ОДНИМ свидетелем (один алгоритм). Арбитраж — не правда о треке, а честный счёт
голосов; правду знает ухо Laimis (закон №1).
"""
import collections, glob, json, math, os, re, statistics

POROG_UVR = 5.0        # % энергии вокального стема UVR (прежний единственный порог)
POROG_ST6 = 8.0        # % энергии стема vocals у htdemucs_6s. Выбран по 260, НЕ ухом: у треков с голосом по UVR
                       # ниже 8 % — 7 из 208, у «безголосых» по UVR выше — 13 из 52 (при 5 %: 1 из 208 и 18 из 52;
                       # htdemucs_6s кладёт в vocals синты и лиды, поэтому порог выше, чем у UVR)
POROG_ESS = 0.5        # голова Essentia voice_instrumental → voice
DOPUSK = 0.04          # ±4 % — «тот же темп»
KRATNYE = (1, 2, 3, 4, 6, 8, 1.5)
PC = {'C': 0, 'B#': 0, 'C#': 1, 'Db': 1, 'D': 2, 'D#': 3, 'Eb': 3, 'E': 4, 'Fb': 4, 'E#': 5, 'F': 5, 'F#': 6,
      'Gb': 6, 'G': 7, 'G#': 8, 'Ab': 8, 'A': 9, 'A#': 10, 'Bb': 10, 'B': 11, 'Cb': 11}
IMENA = ['C', 'C#', 'D', 'Eb', 'E', 'F', 'F#', 'G', 'Ab', 'A', 'Bb', 'B']


# ───────────────────────── голос есть / нет ─────────────────────────
# Ревью 13.11.2026: без \b «no singing» находилось внутри «sopra-no singing» — сопрано читалось как отказ от голоса.
_NET_GOLOSA = re.compile(r'\bno (?:lead |human |sung )?(?:vocals?|voices?|singing|singers?)\b|\bno sung\b|'
                         r'\bthere (?:are|is) no vocal|\b(?:purely|entirely|completely|fully|wholly) instrumental\b|'
                         r'\bvocals? (?:are|is) absent|\bwithout (?:any )?(?:vocals?|voices?|singing)\b|'
                         r'\b(?:vocals?|voices?|singing)\s*[:\u2013\u2014-]\s*(?:none|absent|n/?a)\b', re.I)
_EST_GOLOS = re.compile(r'\bvocal|\bvoice|\bsing(?:s|er|ers|ing)?\b|\bsung\b|\bchoir|\bchoral|\blyric|\bsoprano|'
                        r'\bmezzo|\balto\b|\btenor\b|\bbaritone|\bchant', re.I)

def flamingo_slyshit_golos(tekst):
    """True — модель описывает голос; False — прямо говорит, что голоса нет; None — молчит о голосе.
    Решается по предложениям: предложение с отрицанием голоса не считается утверждением; любое предложение,
    где голос назван без отрицания («later a female voice enters»), перевешивает отрицание в другом месте."""
    if not tekst: return None
    est = net = False
    for fr in re.split(r'(?<=[.!?;])\s+|\n+', tekst):
        if _NET_GOLOSA.search(fr): net = True
        elif _EST_GOLOS.search(fr): est = True
    return True if est else False if net else None

def flamingo_sudya(teksty):
    """Две модели Flamingo — один судья: «да», если хоть одна слышит голос и ни одна не отрицает;
    «нет», если отрицают все высказавшиеся; спорят между собой — судья воздерживается."""
    m = [flamingo_slyshit_golos(t) for t in teksty]
    m = [x for x in m if x is not None]
    if not m: return None
    if all(m): return True
    if not any(m): return False
    return None

def golos_golosovanie(uvr=None, st6=None, ess=None, flam=None):
    """Четыре судьи: UVR, vocals htdemucs_6s, голова Essentia voice, Flamingo. Голос есть, если «за» не
    меньше половины высказавшихся судей (при четырёх — двое), либо UVR выше прежнего порога: прежнее
    правило не ухудшается, лишний прогон дешевле пропущенного голоса (Laimis: «собрать как можно больше»)."""
    sudi = {'uvr': None if uvr is None else uvr >= POROG_UVR,
            'htdemucs_6s': None if st6 is None else st6 >= POROG_ST6,
            'essentia_voice': None if ess is None else ess > POROG_ESS,
            'flamingo': flam}
    vysk = {k: v for k, v in sudi.items() if v is not None}
    za = sum(1 for v in vysk.values() if v)
    est = bool(vysk) and (za >= 1 and 2 * za >= len(vysk) or bool(sudi['uvr']))
    if not vysk: est = True                       # ничего не измерено — не отсекать (как раньше)
    return {'est_golos': est, 'za': za, 'sudej': len(vysk), 'sudi': sudi,
            'sporno': len(set(vysk.values())) > 1,
            'chisla': {'uvr_proc': uvr, 'htdemucs_6s_vocals_proc': st6, 'essentia_voice': ess},
            'pravilo': 'за ≥ половины высказавшихся судей или UVR ≥ %.0f %%' % POROG_UVR}


# ───────────────────────── Flamingo: состав и пол — один свидетель ─────────────────────────
_INS = {'piano': r'\bpiano|rhodes|\bkeys\b', 'guitar': r'guitar', 'drums': r'\bdrum|percussion|\bkick|snare|hi-?hat',
        'bass': r'\bbass', 'synth': r'synth|\bpads?\b', 'strings': r'\bstrings?\b|violin|cello|orchestr',
        'brass': r'brass|trumpet|\bhorn|\bsax', 'choir': r'choir|choral|SATB', 'organ': r'\borgan',
        'harp': r'\bharp\b', 'harpsichord': r'harpsichord', 'flute': r'flute|woodwind|clarinet|oboe',
        'bells': r'\bbell|glockenspiel|chime|vibraphone|mallet'}

def _pol(t):
    low = t.lower()
    zh = bool(re.search(r'\bfemale|\bwoman|\bwomen|soprano|mezzo|\balto\b', low))
    m = bool(re.search(r'\bmale\b|\bman\b|\bmen\b|tenor|baritone|\bbass voice', low))
    d = bool(re.search(r'\bchild|\bboys?\b|treble|\bkids', low))
    v = 'женский' if zh and not m else 'мужской' if m and not zh else 'смешанный' if zh and m else ''
    return '+'.join(x for x in ('детский' if d else '', v) if x)

def flamingo_odin_svidetel(teksty):
    """Состав и пол со слов Flamingo. В сводку идёт только названное ОБЕИМИ моделями, и всё равно это
    один свидетель (закон №7): рояль при пустом стеме — в 56–61 % упоминаний, эхо брифа, шаблон жанра."""
    teksty = [t for t in teksty if t]
    if not teksty: return None
    ins = [{k for k, p in _INS.items() if re.search(p, t, re.I)} for t in teksty]
    obe = sorted(set.intersection(*ins)) if len(ins) > 1 else []
    poly = [_pol(t) for t in teksty]; nazv = [p for p in poly if p]
    pol = None if not nazv else nazv[0] if len(set(nazv)) == 1 else 'спорно'
    return {'instrumenty_obe_modeli': obe, 'instrumenty_odna_model': sorted(set.union(*ins) - set(obe)),
            'pol': pol, 'pol_po_modelyam': poly, 'modelej': len(teksty),
            'POMETKA': 'один свидетель (Flamingo); без второго источника в промпт не переносить'}


# ───────────────────────── темп: уровни счёта ─────────────────────────
def kratnost(a, b, dopusk=DOPUSK):
    """Во сколько раз a быстрее b, если отношение кратное (1, 2, 3, 4, 6, 8, 1.5 или обратные); иначе None."""
    if not a or not b: return None
    q = a / b
    for k in KRATNYE:
        if abs(q / k - 1) <= dopusk: return k
        if abs(q * k - 1) <= dopusk: return round(1 / k, 3)
    return None

def urovni_tempa(setka=None, oshch=None, puls=None):
    """Три НАЗВАННЫХ уровня одного темпа: сетка (доли beat_this), ощущаемый (felt: самая медленная
    сильная октава сетки), пульс (период автокорреляции огибающей, puls_i_roli). Кратность — к сетке."""
    r = {'setka_bpm': setka, 'oshchushchaemyj_bpm': oshch, 'puls_v_minutu': puls,
         'kratnost_setka_k_oshch': kratnost(setka, oshch), 'kratnost_setka_k_pulsu': kratnost(setka, puls)}
    zn = [x for x in (setka, oshch, puls) if x]
    gr = []
    for x in zn:
        if not any(abs(x / g - 1) <= DOPUSK for g in gr): gr.append(x)
    r['urovnej_raznyh'] = len(gr)
    r['nekratno'] = any(a and b and kratnost(a, b) is None for a, b in ((setka, oshch), (setka, puls)))
    return r

def razbor_pulsa(tekst):
    """Числа из puls_i_roli.txt: период в минуту и периоды по кускам."""
    if not tekst: return {}
    m = re.search(r'= ([\d.]+) в минуту', tekst)
    k = re.search(r'по кускам[^:]*:\s*([\d. ]+)', tekst)
    rz = re.search(r'разброс периода ([\d.]+)%', tekst)
    return {'v_minutu': float(m.group(1)) if m else None,
            'kuski': [float(x) for x in k.group(1).split()] if k else [],
            'razbros_pribora_proc': float(rz.group(1)) if rz else None,
            'roli_ne_opredelyayutsya': 'НЕ определяются' in tekst}

def puls_po_kuskam(kuski, porog_rovno=5.0, porog_plyvet=12.0):
    """«Темп плывёт» — только если период меняется НЕ кратно. Кусок, чей период отличается от медианы в
    2 / 0.5 / 1.5 / 3… раза, — перескок прибора на другой уровень счёта, а не рубато: он приводится к
    общему уровню, и разброс считается после приведения (пороги те же, что в puls_i_roli: <5 % ровный,
    5–12 % почти ровный, ≥12 % плывёт)."""
    if len(kuski) < 2: return {'temp_plyvet': None, 'rovnost': None, 'pereskokov_urovnya': 0, 'razbros_posle_privedeniya_proc': None}
    # Ревью 13.11.2026: опора — не медиана (при [1,1,2,2] она 1.5, между уровнями), а САМЫЙ НАСЕЛЁННЫЙ уровень:
    # кусок, у которого больше всего соседей в пределах ±6 %; опора — медиана этой группы. Перескоком считается
    # только кусок, который после деления на кратное ложится на опору точно (±3 %), — иначе рубато «выпрямлялось».
    gruppy = [[y for y in kuski if abs(y / x - 1) <= 0.06] for x in kuski]
    naib = max(len(g) for g in gruppy)
    opora = min((statistics.median(g) for g in gruppy if len(g) == naib), key=lambda m: abs(m - statistics.median(kuski)))
    priv = []; per = 0
    for x in kuski:
        k = kratnost(x, opora, dopusk=0.03)
        if k and k != 1: per += 1; priv.append(x / k)
        else: priv.append(x)
    sr = sum(priv) / len(priv)
    razbros = 100 * statistics.pstdev(priv) / sr if sr else 0.0
    rovnost = 'ровный' if razbros < porog_rovno else 'почти ровный' if razbros < porog_plyvet else 'плывёт'
    return {'temp_plyvet': razbros >= porog_plyvet, 'rovnost': rovnost, 'pereskokov_urovnya': per,
            'razbros_posle_privedeniya_proc': round(razbros, 1), 'kuskov': len(kuski)}

def temp_iz_dolej(vremena):
    """Темп по временам долей без квантования: сетка beat_this считалась через медиану интервала при шаге
    кадра 20 мс и принимала всего 34 значения на 260 треков (3000/k). Среднее по интервалам, близким к
    медианному (±20 %, без пропусков и вставок), даёт разрешение лучше 0.1 в минуту."""
    iv = [b - a for a, b in zip(vremena, vremena[1:]) if b > a]
    if len(iv) < 4: return None
    med = statistics.median(iv)
    horoshie = [x for x in iv if abs(x / med - 1) <= 0.2]
    return round(60 / (sum(horoshie) / len(horoshie)), 2) if horoshie else None


# ───────────────────────── тональность и лад ─────────────────────────
def norm_ton(t):
    """('Db','Major') / 'C:minor' / 'C# major' → (1, 'major'); нераспознанное → None."""
    if not t: return None
    if isinstance(t, str):
        m = re.match(r'\s*([A-G][#b]?)\s*[:\s]\s*(\w+)', t.replace('♯', '#').replace('♭', 'b'))
        if not m: return None
        t = (m.group(1), m.group(2))
    ton, lad = t[0], (t[1] or '').lower()
    if ton not in PC: return None
    lad = 'minor' if lad in ('minor', 'min', 'dorian', 'aeolian', 'phrygian') else 'major'
    return (PC[ton], lad)

def imya_ton(k): return '%s %s' % (IMENA[k[0]], k[1]) if k else None

def otnoshenie(a, b):
    if a == b: return 'то же'
    if a[1] != b[1]:
        if a[0] == b[0]: return 'одноимённые'
        mj, mn = (a, b) if a[1] == 'major' else (b, a)
        if (mj[0] - mn[0]) % 12 == 3: return 'параллельные'
    if (a[0] - b[0]) % 12 in (5, 7): return 'квинта'
    return 'другое'

def bolshinstvo_profilej(profili):
    c = collections.Counter(k for k in map(norm_ton, profili) if k)
    return c.most_common(1)[0] if c else (None, 0)

def tonalnost_bolshinstvo(svid):
    """svid: {'profili': [5 пар], 'sheetsage2': пара, 'librosa': пара}. Три свидетеля: большинство пяти
    профилей Essentia (один алгоритм — один голос), SheetSage2, librosa-Krumhansl. При равенстве — первым
    идёт SheetSage2 (калибровка 260: ключ от SheetSage2 и флаг «СПОРНО», KALIBROVKA_260.md §3)."""
    pb, pn = bolshinstvo_profilej(svid.get('profili') or [])
    gol = collections.OrderedDict()
    gol['sheetsage2'] = norm_ton(svid.get('sheetsage2'))
    gol['essentia_profili'] = pb
    gol['librosa'] = norm_ton(svid.get('librosa'))
    vysk = {k: v for k, v in gol.items() if v}
    if not vysk: return {'tonalnost': None, 'spor': None, 'za': 0, 'sudej': 0}
    c = collections.Counter(vysk.values()); mx = max(c.values())
    pobed = next(v for v in vysk.values() if c[v] == mx)       # при равенстве — порядок gol
    raznye = [v for v in set(vysk.values()) if v != pobed]
    vidy = sorted({otnoshenie(pobed, v) for v in raznye})
    return {'tonalnost': imya_ton(pobed), 'tonika': IMENA[pobed[0]], 'lad': pobed[1],
            'za': mx, 'sudej': len(vysk), 'spor': bool(raznye),
            'net_bolshinstva': mx == 1 and len(vysk) > 1,
            'vid_spora': '+'.join(vidy) if vidy else None,
            'lad_sporen': len({v[1] for v in vysk.values()}) > 1,
            'profilej_za_svoyo_bolshinstvo': pn,
            'golosa': {k: imya_ton(v) for k, v in gol.items()}}


# ───────────────────────── размер ─────────────────────────
def razmer_bolshinstvo(bt=None, allin1=None, ss2=None):
    """Размер как КАТЕГОРИЯ. Судьи: beat_this (долей в такте — отношение, округляется; вне 2…7 — мусор),
    allin1 (наибольший номер доли в такте), SheetSage2 (размер в beat.lab). Голосуют за «трёхдольный или
    нет»; знаменатель (3/4 против 6/8) берётся у SheetSage2 — другие его не различают."""
    gol = {}
    if bt and 1.7 <= bt <= 7.3 and abs(bt - round(bt)) <= 0.25: gol['beat_this'] = int(round(bt))
    if allin1 and 2 <= int(allin1) <= 12: gol['allin1'] = int(allin1)
    ss_ch = None
    if ss2 and re.match(r'^\d+/\d+$', str(ss2)):
        ss_ch = int(ss2.split('/')[0]); gol['sheetsage2'] = ss_ch
    if not gol: return {'razmer': None, 'spor': None, 'sudej': 0, 'tryohdolnyj': None}
    tri = {k: v % 3 == 0 for k, v in gol.items()}
    za_tri = sum(tri.values()); tryoh = 2 * za_tri > len(tri) or (2 * za_tri == len(tri) and tri.get('sheetsage2', False))
    svoi = [v for k, v in gol.items() if tri[k] == tryoh]
    if tryoh and tri.get('sheetsage2'): razmer = ss2            # 3/4 против 6/8 различает только SheetSage2
    else:
        c = collections.Counter(svoi); mx = max(c.values())
        ch = ss_ch if ss_ch in c and c[ss_ch] == mx else next(v for v in svoi if c[v] == mx)
        razmer = '%d/%d' % (ch, 8 if ch in (6, 9, 12) else 4)
    return {'razmer': razmer, 'tryohdolnyj': tryoh, 'sudej': len(gol), 'za': za_tri if tryoh else len(tri) - za_tri,
            'spor': len(set(tri.values())) > 1, 'spor_chislitelya': len(set(gol.values())) > 1, 'golosa': gol}


# ───────────────────────── согласие нот ─────────────────────────
def soglasie_not(pary):
    """Прежний `soglasie_svidetelej_max_proc` брал максимум по ВСЕМ парам и получал 100.0 у 61 трека:
    дорожки-кандидаты одного найденного MIDI совпадали сами с собой. Здесь три разных числа."""
    zz, zp, pp = [], [], []
    for imya, v in (pary or {}).items():
        a, b = imya.split(' <путь> ', 1); n = a.startswith('partitura:') + b.startswith('partitura:')
        # ревью 13.11.2026: пара из одного интервала давала 100 % — короткие пары не считаются (та же логика,
        # что зачёт партитуры в s_sverka_not: короче 30 интервалов или без куска подряд ≥ 12 — не довод)
        if ('iz' in v and v['iz'] < 30) or ('dlinnejshij_kusok' in v and v['dlinnejshij_kusok'] < 12): continue
        if n == 2 and odin_istochnik(a, b): continue
        (zz, zp, pp)[n].append(v.get('proc', 0))
    mx = lambda x: max(x) if x else None
    return {'zvuk_max_proc': mx(zz), 'zvuk_s_partituroj_max_proc': mx(zp), 'partitury_mezhdu_soboj_max_proc': mx(pp)}

def odin_istochnik(a, b):
    """Два кандидата-партитуры из одного MIDI (midi_v_kandidaty.py режет его на ПРЕФИКС_d01, _d02 …).
    Их согласие между собой — самосовпадение, а не вторая партитура (ревью 13.11.2026: так 69 треков)."""
    osn = lambda x: re.sub(r'_d\d+$', '', os.path.splitext(x.split(':', 1)[-1])[0])
    return osn(a) == osn(b)

def popravka_oktavy(med_ss2, med_golosa):
    """SheetSage2 пишет мелодию на октаву выше спетой (+12.1 полутона к f0, n = 56, KALIBROVKA_260 §4).
    Поправка — целое число октав до медианы свидетелей по голосу (crepe, MuScriptor по вокалу)."""
    med_golosa = [m for m in med_golosa if m is not None]
    if med_ss2 is None or not med_golosa: return None
    return -12 * int(round((med_ss2 - statistics.median(med_golosa)) / 12.0))


# ───────────────────────── чтение папки трека ─────────────────────────
def _j(p):
    try: return json.load(open(p, encoding='utf-8'))
    except Exception: return None

def _txt(p):
    try: return open(p, encoding='utf-8', errors='replace').read()
    except Exception: return None

def _fa(d):
    fa = _j(os.path.join(d, 'full_analysis.json'))
    return next(iter(fa.values())) if isinstance(fa, dict) and fa else {}

def _g(o, *put):
    for k in put:
        if isinstance(o, dict) and k in o: o = o[k]
        else: return None
    return o

def flamingo_teksty(d):
    out = []
    for m in ('music_flamingo', 'audio_flamingo_next'):
        o = _j(os.path.join(d, 'flamingo', 'standart_%s.json' % m))
        if isinstance(o, dict) and isinstance(o.get('trek'), str): out.append(o['trek'])
    return out

def golos(d, fa=None):
    st = _j(os.path.join(d, 'stemy.json')) or {}
    fa = fa if fa is not None else _fa(d)
    uvr = _g(st, '_golos', 'dolya_vokala_uvr_proc')
    st6 = _g(st, 'htdemucs_6s', 'vocals.wav', 'dolya_energii_proc')
    ess = _g(fa, 'головы_essentia', 'voice_instrumental', 'voice')
    return golos_golosovanie(uvr, st6, ess, flamingo_sudya(flamingo_teksty(d)))

def _ss2_doli(d):
    stroki = [l.split('\t') for l in (_txt(os.path.join(d, 'sheetsage2', 'beat.lab')) or '').split('\n') if l.strip()]
    vrem = []; razm = collections.Counter()
    for s in stroki:
        try: vrem.append(float(s[0]))
        except ValueError: continue
        if len(s) >= 4: razm[s[2] + '/' + s[3]] += 1
    return vrem, razm

def temp(d, fa=None):
    fa = fa if fa is not None else _fa(d)
    pl = razbor_pulsa(_txt(os.path.join(d, 'puls_i_roli.txt')))
    setka = _g(fa, 'метр_beat_this', 'bpm_сетки')
    r = urovni_tempa(setka, _g(fa, 'темп_и_krumhansl', 'темп', 'felt'), pl.get('v_minutu'))
    r.update(puls_po_kuskam(pl.get('kuski') or []))
    r['razbros_pribora_proc'] = pl.get('razbros_pribora_proc')
    vrem, _ = _ss2_doli(d)
    t_ss2 = temp_iz_dolej(vrem)
    r['sheetsage2_bpm'] = t_ss2
    # уточнение квантованной сетки: только если SheetSage2 считает на том же уровне (±4 %)
    r['setka_utochnyonnaya_bpm'] = _g(fa, 'метр_beat_this', 'bpm_сетки_точный') or (
        t_ss2 if t_ss2 and setka and abs(t_ss2 / setka - 1) <= DOPUSK else None)
    drugie = {'allin1': _g(fa, 'структура_allin1', 'bpm'),
              'essentia_rhythm2013': _g(fa, 'тональность_5_профилей', 'dsp_essentia', 'rhythm2013', 'bpm'),
              'sheetsage2': t_ss2}
    r['mashinnye_k_setke'] = {k: (v, kratnost(v, setka)) for k, v in drugie.items() if v}
    r['spor_mashinnyh'] = any(k != 1 for _, k in r['mashinnye_k_setke'].values()) if setka else None
    return r

def tonalnost(d, fa=None):
    fa = fa if fa is not None else _fa(d)
    pr = _g(fa, 'тональность_5_профилей', 'профили') or {}
    profili = [(v.get('тоника'), v.get('лад')) for v in pr.values() if isinstance(v, dict)]
    lk = (_g(fa, 'темп_и_krumhansl', 'librosa_krumhansl') or [None])[0]
    dl = collections.Counter()
    for l in (_txt(os.path.join(d, 'sheetsage2', 'key.lab')) or '').split('\n'):
        s = l.split('\t')
        if len(s) >= 3:
            try: dl[s[2].strip()] += float(s[1]) - float(s[0])
            except ValueError: pass
    r = tonalnost_bolshinstvo({'profili': profili, 'sheetsage2': dl.most_common(1)[0][0] if dl else None,
                               'librosa': (lk.get('тоника'), lk.get('лад')) if isinstance(lk, dict) else None})
    r['sheetsage2_smen_tonalnosti'] = max(0, len(dl) - 1) if dl else None
    return r

def razmer(d, fa=None):
    fa = fa if fa is not None else _fa(d)
    poz = _g(fa, 'структура_allin1', 'beat_positions') or []
    _, razm = _ss2_doli(d)
    r = razmer_bolshinstvo(_g(fa, 'метр_beat_this', 'долей_в_такте'), max(poz) if poz else None,
                           razm.most_common(1)[0][0] if razm else None)
    if razm: r['sheetsage2_dolya_glavnogo_razmera'] = round(razm.most_common(1)[0][1] / sum(razm.values()), 2)
    return r

def vsyo(d):
    fa = _fa(d)
    return {'golos': golos(d, fa), 'flamingo': flamingo_odin_svidetel(flamingo_teksty(d)), 'temp': temp(d, fa), 'tonalnost': tonalnost(d, fa), 'razmer': razmer(d, fa),
            'soglasie_not': soglasie_not((_j(os.path.join(d, 'sverka_not.json')) or {}).get('pary'))}


if __name__ == '__main__':
    import sys
    for d in sys.argv[1:]:
        print(json.dumps({d: vsyo(d)}, ensure_ascii=False, indent=1))
