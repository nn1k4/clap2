#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Досчёт к baza/ANALIZ_130.json для предварительного отчёта по 130 трекам (06.11.2026).

    python3 tools/baza/analiz_130_dop.py              # → baza/ANALIZ_130_dop.json
    python3 tools/baza/analiz_130_dop.py --perestroit # сначала пересобрать ANALIZ_130.json по первым 130 SPISOK

Что досчитывает (в ANALIZ_130.json этого нет):
  1. мелодический словарь по полным мелодиям (MIDI из mel_istochnik): опевание −2 −1 +1 +2,
     частые 4- и 5-нотные ходы по числу треков, крайности;
  2. мелодические родственники: попарный Жаккар 4-нотных интервальных ходов + нуль-модель
     (интервалы трека перемешаны) + проверка «один артист / одна песня»;
  3. гармония: главный аккордовый круг трека (2–4 аккорда), натуральный минор, bVII, bVI, дорийская IV;
  4. форма/голос: вступление (sheetsage2/structure.lab), первая нота голоса (melody_vocal.lab, MuScriptor вокал);
  5. разбивка по ядрам из db/favorites_master.jsonl (поле core);
  6. надёжность: Essentia ↔ SheetSage2 по тональности, темп beat_this ↔ felt, согласие свидетелей мелодии;
  7. Flamingo (обе модели, все 130): частоты жанров, инструментов, вокала, продакшна, настроений по словарю
     с отсечкой отрицаний; сверка с приборами (тональность, темп, пол, голос, длительность);
  8. наметки островов: Ward по 23 признакам (Flamingo-понятия + приборы), устойчивость по подвыборкам;
  9. слова Gemini (gemini/out_t0.txt, out_t0.5.txt): тип, языки, рефренность, плотность, LEAD/BACK,
     образы по группам (lyrics_dna скилла), расхождение двух проходов. Строк песен в вывод не пишет.

Ничего в baza/ не меняет, кроме записи ANALIZ_130_dop.json. Закон №1: описание того, что уже нравится.
"""
import collections, json, os, random, re, statistics as S, sys

KOREN = 'clap2'
BAZA = os.path.join(KOREN, 'baza')
# 10.11.2026: число треков — первые N позиций SPISOK (--n 260). По умолчанию 130, как раньше.
NN = int(sys.argv[sys.argv.index('--n') + 1]) if '--n' in sys.argv else 130
sys.path.insert(0, os.path.join(KOREN, 'tools', 'baza'))
from izvlech import noty_midi, verhnij, melodiya, tonika_iz  # те же функции, что строили mel_* признаки

PC = {'C': 0, 'C#': 1, 'Db': 1, 'D': 2, 'D#': 3, 'Eb': 3, 'E': 4, 'F': 5, 'F#': 6, 'Gb': 6, 'G': 7,
      'G#': 8, 'Ab': 8, 'A': 9, 'A#': 10, 'Bb': 10, 'B': 11, 'Fb': 4, 'E#': 5, 'Cb': 11, 'B#': 0}


def j(p):
    try: return json.load(open(p, encoding='utf-8'))
    except Exception: return None

def med(x):
    x = [v for v in x if isinstance(v, (int, float))]
    return round(S.median(x), 3) if x else None

def kvart(x):
    x = sorted(v for v in x if isinstance(v, (int, float)))
    if len(x) < 4: return None
    q = S.quantiles(x, n=4)
    return [round(q[0], 2), round(S.median(x), 2), round(q[2], 2)]

def artist(n):
    s = (n or '').replace('_', ' ').lower()
    return re.split(r'\s*[-–]\s*', s)[0].split(',')[0].strip()


# ───── мелодии ─────
def melodiya_intervaly(p):
    d = os.path.join(BAZA, p['_papka']); src = p.get('mel_istochnik') or ''
    put = os.path.join(d, src)
    if not (src.endswith('.mid') and os.path.exists(put)):
        pd = (j(os.path.join(d, 'sverka_not.json')) or {}).get('partitura_dlya_melodii')
        put = os.path.join(d, 'partitura', pd) if pd else None
    if not put or not os.path.exists(put): return None
    n, _ = noty_midi(put)
    h = [x[2] for x in verhnij(n)]
    return [b - a for a, b in zip(h, h[1:])]

def grams(iv, k):
    return [tuple(iv[i:i + k]) for i in range(len(iv) - k + 1)]

OPEV = (-2, -1, 1, 2)
def povoroty(f):
    return {tuple(f[i:] + f[:i]) for i in range(len(f))}
OPEV_ROT = povoroty(list(OPEV))
OPEV_ZERK_ROT = povoroty([2, 1, -1, -2])

def opevanie(iv):
    g = grams(iv, 4); c = collections.Counter(g)
    tochno = c[OPEV]
    rot = sum(c[x] for x in OPEV_ROT)
    zerk = sum(c[x] for x in OPEV_ZERK_ROT)
    # широкая семья: 4 шага по 1–2 полутона, сумма 0 (вернулись на ту же ноту), одна смена направления
    sem = 0
    for x in g:
        if all(1 <= abs(v) <= 2 for v in x) and sum(x) == 0:
            sm = sum(1 for a, b in zip(x, x[1:]) if a * b < 0)
            if sm == 1: sem += 1
    return {'tochno': tochno, 'povoroty': rot, 'zerkalo_i_povoroty': zerk, 'semya_shagovyj_vozvrat': sem,
            'na_100_intervalov_semya': round(100 * sem / max(1, len(g)), 2)}


def zhakkar(a, b):
    return len(a & b) / len(a | b) if a and b else 0.0

def filtr(gs):
    """убрать ходы, где ≥2 повторов одной ноты (иначе родство даёт речитатив)."""
    return {g for g in gs if sum(1 for v in g if v == 0) < 2}


# ───── гармония ─────
def kach(st):
    """'bVII7' → ('bVII', мажорный?)"""
    s = st.replace('7', '')
    m = re.match(r'^(b|#)?([ivIV]+)$', s)
    if not m: return s, None
    return (m.group(1) or '') + m.group(2).upper(), m.group(2).isupper()

def glavnyj_krug(seq):
    """Самый покрывающий повторяющийся круг длиной 2–4 (P P подряд). Возврат: (круг, покрытие доли)."""
    best = None
    for L in (2, 3, 4):
        c = collections.Counter()
        for i in range(len(seq) - 2 * L + 1):
            P = tuple(seq[i:i + L])
            if len(set(P)) < L if L == 2 else len(set(P)) < 2: continue
            if P == tuple(seq[i + L:i + 2 * L]):
                # канон: поворот, начинающийся с тоники, иначе минимальный
                rots = [P[k:] + P[:k] for k in range(L)]
                ton = [r for r in rots if kach(r[0])[0] == 'I']
                c[min(ton) if ton else min(rots)] += 1
        if c:
            P, n = c.most_common(1)[0]
            pokr = n / max(1, len(seq) - 2 * L + 1)  # доля позиций, с которых круг повторён подряд
            # предпочитаем более короткий круг, если длинный — просто удвоение короткого
            if L == 4 and len(set(P)) == 2 and P[0] == P[2] and P[1] == P[3]: continue
            if best is None or pokr > best[1] * 1.15: best = (P, pokr, n)
    return best


# ───── 7. Flamingo: описания словами (обе модели, n = 130) ─────
FL_MODELI = {'music': 'standart_music_flamingo.json', 'next': 'standart_audio_flamingo_next.json'}
NEG = re.compile(r"\b(no|without|absence of|absent|lack of|lacks|devoid of|free of|not|nor|neither|instead of|rather than|avoid\w*|minimal|little|barely)\b[\w\s,/\-‑]{0,25}$", re.I)

def est(t, pat):
    """Есть ли понятие в тексте не под отрицанием."""
    for m in re.finditer(pat, t, re.I):
        if not NEG.search(t[max(0, m.start() - 40):m.start()]): return True
    return False

def pervoe(t, slovar):
    """Понятие словаря, упомянутое раньше всех (не под отрицанием)."""
    best = None
    for k, pat in slovar.items():
        for m in re.finditer(pat, t, re.I):
            if NEG.search(t[max(0, m.start() - 40):m.start()]): continue
            if best is None or m.start() < best[0]: best = (m.start(), k)
            break
    return best[1] if best else None

ZHANRY = {
    'synth-pop': r'synth[\s\-‑]?pop', 'new wave': r'new[\s\-‑]wave', 'disco/italo': r'\bdisco|italo',
    'electropop': r'electro[\s\-‑]?pop', 'dream pop': r'dream[\s\-‑]?pop', 'art pop': r'art[\s\-‑]pop',
    'indie': r'\bindie', 'french pop/chanson': r'french[\s\-‑]pop|chanson|yé-yé|ye-ye',
    'ambient': r'(?<!dark )ambient', 'dark ambient': r'dark[\s\-‑]ambient',
    'new age': r'new[\s\-‑]age', 'neoclassical': r'neo[\s\-‑]?classical', 'classical': r'(?<!neo)(?<!neo-)classical',
    'choral/sacred': r'choral|sacred|liturg|gregorian|chant', 'cinematic/soundtrack': r'cinematic|soundtrack|film score',
    'orchestral': r'orchestral', 'trip-hop/downtempo': r'trip[\s\-‑]?hop|downtempo', 'chillout/lounge': r'chill[\s\-‑]?out|lounge',
    'house': r'\bhouse\b', 'techno': r'techno', 'electronic/edm': r'\bedm\b|electronic dance|electronica',
    'darkwave/goth': r'dark[\s\-‑]?wave|goth', 'industrial/ebm': r'industrial|\bebm\b', 'post-punk': r'post[\s\-‑]punk',
    'experimental': r'experimental|avant', 'folk': r'\bfolk', 'world/celtic': r'celtic|world music|ethnic',
    'pop (без приставки)': r'(?<![\-‑\w])(?<!synth )(?<!dream )(?<!art )(?<!french )(?<!indie )(?<!electro )pop\b', 'rock': r'\brock\b', 'soul/funk/r&b': r'\bsoul\b|\bfunk|r&b|rhythm and blues',
    'jazz': r'\bjazz', 'reggae': r'reggae', 'baroque': r'baroque', 'minimal': r'minimal(?:ist| techno| wave)',
    'cabaret': r'cabaret', 'electro-funk/boogie': r'boogie|electro[\s\-‑]funk',
}
INSTR = {
    'синтезатор/пэд': r'synth|pad\b|pads\b', 'драм-машина/электронные ударные': r'drum[\s\-‑]machine|electronic drums|808|909|programmed drums|beat[\s\-‑]?box',
    'ударные (живые/неуточн.)': r'(?<!electronic )(?<!machine )\bdrums?\b|drum kit|percussion', 'бас': r'\bbass(?:line| line| guitar|\b)(?![\s\-‑]?(?:voice|vocal|singer|baritone))',
    'электрогитара': r'electric guitar', 'акустическая гитара': r'acoustic guitar|nylon', 'гитара (неуточн.)': r'(?<!electric )(?<!acoustic )guitar',
    'фортепиано': r'piano|keys\b|rhodes|electric piano', 'струнные': r'string|violin|viola', 'виолончель': r'cello',
    'орган': r'organ', 'оркестр': r'orchestra', 'арфа': r'harp\b|harps\b', 'клавесин': r'harpsichord',
    'флейта/духовые дерев.': r'flute|oboe|clarinet|woodwind', 'медные': r'brass|trumpet|horn|trombone', 'саксофон': r'sax',
    'колокола/челеста/маллеты': r'bell|celesta|glockenspiel|mallet|vibraphone|marimba', 'арпеджиатор/секвенсор': r'arpeggi|sequenc',
    'семплы/голосовые чопы': r'sample|vocal chop',
}
VOK = {
    'женский': r'female|woman|women|soprano|mezzo|\balto\b|girl', 'мужской': r'\bmale\b|\bman\b|\bmen\b|tenor|baritone|bass voice|bass singer|\bbass/baritone|baritone/bass',
    'детский': r'child|children|boy|boys|treble|kid', 'хор': r'choir|choral|satb|\bensemble of (?:voices|singers)|chorale',
    'слои/дабл/бэк': r'layer|double[\s\-‑]?track|doubled|stack|backing vocal|harmon(?:y|ies) vocal|vocal harmon|overdub',
    'соло': r'\bsolo\b|lead vocal|single (?:lead )?voice', 'прямой тон': r'straight[\s\-‑]?tone|non[\s\-‑]?vibrato|minimal vibrato|little vibrato|without vibrato|no vibrato|vibrato[\s\-‑]?free|pure tone',
    'вибрато': r'(?<!minimal )(?<!little )(?<!no )(?<!without )vibrato', 'шёпот/говор': r'whisper|spoken|speak|recitat|rap\b',
    'перекличка': r'call[\s\-‑]and[\s\-‑]response|antiphon|answering the lead|answered by|answers? (?:the|each)',
    'без голоса': r'instrumental (?:track|piece|composition|work)|no vocals|without vocals|purely instrumental|no vocal',
}
PROD = {
    'reverb': r'reverb', 'hall': r'\bhall\b', 'cathedral/church/chapel': r'cathedral|church|chapel|basilica|vaulted',
    'plate': r'\bplate\b', 'delay/echo': r'delay|echo', 'широкое стерео': r'wide stereo|stereo field|wide[\s\-‑]stereo|panning|stereo image',
    'сайдчейн': r'side[\s\-‑]?chain', 'компрессия': r'compress', 'аналог/винтаж/лоу-фай': r'analog|analogue|vintage|lo[\s\-‑]?fi|tape',
    'сухой/интимный': r'\bdry\b|intimate|close[\s\-‑]mic', 'автотюн': r'auto[\s\-‑]?tune|pitch correction', 'хорус-эффект': r'chorus effect|chorus/delay|chorus and delay|flanger|phaser',
}
NASTR = {
    'меланхолия/печаль': r'melanchol|sad|sorrow|mournful|wistful|bittersweet|somber|sombre|grief|longing|yearning',
    'мечтательность/эфирность': r'dream|ethereal|airy|floating', 'тьма/мрак': r'\bdark|brooding|ominous|sinister|menac',
    'медитативность/гипноз': r'meditat|hypnot|trance-like|mantra|contemplat', 'духовность/сакральность': r'spiritual|sacred|devotion|reveren|transcend',
    'величие/эпос': r'majestic|epic|grand\b|grandeur|triumph', 'ностальгия': r'nostalg|retro', 'радость/подъём': r'joy|uplift|euphor|cheer|happy|playful|bright mood|optimis',
    'чувственность/романтика': r'sensual|romantic|seduct|sultry|intimate', 'энергия/драйв': r'energetic|driving|danceable|propulsive',
    'таинственность/жуть': r'myster|haunting|eerie|enigmatic|uncanny', 'покой/безмятежность': r'calm|serene|peaceful|tranquil|soothing|relax',
    'напряжение/тревога': r'\btense\b|anxious|anxiety|unease|uneasy|urgent|restless',  # не 'tension': это слово структуры (building tension)
}

def fl_tonalnost(t):
    t2 = t.replace('♯', '#').replace('♭', 'b')
    m = re.search(r'\b([A-G][#b]?)[\s\-‑]*(major|minor)\b', t2)
    if m: return PC.get(m.group(1)), m.group(2)
    m = re.search(r'\b([A-G][#b]?)m\b(?![a-z])', t2)
    return (PC.get(m.group(1)), 'minor') if m else (None, None)

def fl_bpm(t):
    m = re.search(r'(\d{2,3}(?:\.\d+)?)\s*(?:–|-|to)?\s*(?:\d{2,3}\s*)?BPM', t, re.I)
    return float(m.group(1)) if m else None

def fl_dlit(t):
    m = re.search(r'duration of the (?:piece|track|song) is\s*([\d.]+)\s*seconds', t, re.I)
    return float(m.group(1).rstrip('.')) if m else None

def fl_pol(v):
    if v['без голоса'] and not (v['женский'] or v['мужской'] or v['детский']): return 'нет голоса'
    if v['женский'] and v['мужской']: return 'смешанный'
    if v['женский']: return 'женский'
    if v['мужской']: return 'мужской'
    if v['детский']: return 'детский'
    return 'не сказано'

def kategoriya_ton(a, la, b, lb):
    if a is None or b is None: return 'нет данных'
    if a == b and la == lb: return 'совпало'
    if a == b: return 'параллельные'
    if la != lb and ((la == 'minor' and (a + 3) % 12 == b) or (la == 'major' and (a - 3) % 12 == b)): return 'родственные'
    if (a - b) % 12 in (5, 7): return 'квинта/кварта'
    return 'другое'

def kategoriya_temp(f, b):
    if not f or not b: return 'нет данных'
    r_ = f / b
    if 0.95 <= r_ <= 1.05: return 'совпало ±5 %'
    if 1.9 <= r_ <= 2.1: return 'вдвое больше'
    if 0.475 <= r_ <= 0.525: return 'вдвое меньше'
    if 1.4 <= r_ <= 1.6 or 0.63 <= r_ <= 0.7: return 'в 3/2 или 2/3'
    return 'другое'

def flamingo_razbor(T, D, OP, H):
    R = {}
    for p in T:
        d = os.path.join(BAZA, p['_papka'], 'flamingo'); r = {}
        for m, f in FL_MODELI.items():
            x = j(os.path.join(d, f))
            if not x or not x.get('trek'): continue
            t = x['trek']
            nachalo = ' '.join(re.split(r'(?<=[.!?])\s', t)[:2])
            r[m] = {'zhanry': [k for k, pat in ZHANRY.items() if est(nachalo, pat)],
                    'instr': [k for k, pat in INSTR.items() if est(t, pat)], 'instr_pervyj': pervoe(t, INSTR),
                    'vok': {k: est(t, pat) for k, pat in VOK.items()},
                    'prod': [k for k, pat in PROD.items() if est(t, pat)],
                    'nastr': [k for k, pat in NASTR.items() if est(t, pat)],
                    'ton': fl_tonalnost(t), 'bpm': fl_bpm(t), 'dlit': fl_dlit(t),
                    'pishet_dano': bool(re.search(r'as given|provided|metadata|the only fixed', t, re.I)),
                    'slov': len(t.split())}
            r[m]['pol'] = fl_pol(r[m]['vok'])
        R[p['_papka']] = r
    nm = {p['_papka']: p['_nazvanie'] for p in T}
    n = sum(1 for r in R.values() if len(r) == 2)
    out = {'n_oba': n, 'n_music': sum(1 for r in R.values() if 'music' in r), 'n_next': sum(1 for r in R.values() if 'next' in r)}

    def chastoty(pole, primerov=4):
        c = {'music': collections.Counter(), 'next': collections.Counter(), 'oba': collections.Counter()}
        prim = collections.defaultdict(list)
        for k, r in R.items():
            a = set(r.get('music', {}).get(pole, [])); b = set(r.get('next', {}).get(pole, []))
            c['music'].update(a); c['next'].update(b); c['oba'].update(a & b)
            for x in a & b:
                if len(prim[x]) < primerov: prim[x].append(nm[k])
        klyuchi = sorted(set(c['music']) | set(c['next']), key=lambda x: -(c['oba'][x] * 3 + c['music'][x] + c['next'][x]))
        return [{'ponyatie': x, 'music': c['music'][x], 'next': c['next'][x], 'oba': c['oba'][x], 'primery_oba': prim[x]} for x in klyuchi]
    out['zhanry'] = chastoty('zhanry'); out['instrumenty'] = chastoty('instr')
    out['prodakshn'] = chastoty('prod'); out['nastroeniya'] = chastoty('nastr')
    # первый названный инструмент (≈ самый заметный)
    out['instr_pervyj'] = {m: dict(collections.Counter(r[m]['instr_pervyj'] for r in R.values() if m in r).most_common(8)) for m in FL_MODELI}
    out['instr_pervyj_sovpal'] = sum(1 for r in R.values() if len(r) == 2 and r['music']['instr_pervyj'] == r['next']['instr_pervyj'])
    # вокал
    vk = {}
    for k_ in VOK:
        a = [kk for kk, r in R.items() if r.get('music', {}).get('vok', {}).get(k_)]
        b = [kk for kk, r in R.items() if r.get('next', {}).get('vok', {}).get(k_)]
        o = sorted(set(a) & set(b))
        vk[k_] = {'music': len(a), 'next': len(b), 'oba': len(o), 'primery_oba': [nm[x] for x in o[:5]]}
    out['vokal'] = vk
    out['pol'] = {m: dict(collections.Counter(r[m]['pol'] for r in R.values() if m in r)) for m in FL_MODELI}
    out['pol_oba_odinakovo'] = dict(collections.Counter(r['music']['pol'] for r in R.values() if len(r) == 2 and r['music']['pol'] == r['next']['pol']))
    out['pishet_chto_dano'] = {m: sum(1 for r in R.values() if m in r and r[m]['pishet_dano']) for m in FL_MODELI}
    out['slov_mediana'] = {m: med([r[m]['slov'] for r in R.values() if m in r]) for m in FL_MODELI}

    # ── сверка с приборами
    P = {p['_papka']: p for p in T}
    sv = {}
    for m in FL_MODELI:
        ton_ss = collections.Counter(); ton_es = collections.Counter(); temp = collections.Counter()
        pol = collections.Counter(); golos = collections.Counter(); dl = []; prim = collections.defaultdict(list)
        for k, r in R.items():
            if m not in r: continue
            x = r[m]; p = P[k]
            ss = re.match(r'([A-G][#b]?):(\w+)', p.get('ss_tonalnost') or '')
            kss = kategoriya_ton(x['ton'][0], x['ton'][1], PC.get(ss.group(1)) if ss else None, ss.group(2) if ss else None)
            kes = kategoriya_ton(x['ton'][0], x['ton'][1], PC.get(p.get('fa_tonika') or ''), p.get('fa_lad'))
            ton_ss[kss] += 1; ton_es[kes] += 1
            kt = kategoriya_temp(x['bpm'], p.get('fa_bpm_setki')); temp[kt] += 1
            if kt == 'другое' and len(prim['temp']) < 6: prim['temp'].append('%s: %s против %s' % (nm[k], x['bpm'], p.get('fa_bpm_setki')))
            if p['est_golos']:
                eg = 'женский' if (p.get('ess_gender') or 0) >= 0.5 else 'мужской'
                fp = x['pol']
                if fp in ('женский', 'мужской'): pol['совпало' if fp == eg else 'против'] += 1
                else: pol[fp] += 1
                if fp in ('женский', 'мужской') and fp != eg and len(prim['pol']) < 8:
                    prim['pol'].append('%s: Flamingo %s, Essentia gender %.2f' % (nm[k], fp, p.get('ess_gender') or 0))
            fl_golos = x['pol'] != 'нет голоса'
            golos['%s / стемы: %s' % ('голос есть' if fl_golos else 'голоса нет', 'голос есть' if p['est_golos'] else 'голоса нет')] += 1
            if fl_golos and not p['est_golos'] and len(prim['golos_lishnij']) < 8:
                prim['golos_lishnij'].append('%s (вокальный стем %s %%)' % (nm[k], p.get('st6_vocals')))
            if x['dlit']: dl.append(x['dlit'] / p['dlitelnost_s'])
        sv[m] = {'ton_vs_ss2': dict(ton_ss), 'ton_vs_essentia': dict(ton_es), 'temp_vs_beat_this': dict(temp),
                 'pol_vs_essentia_golosovye': dict(pol), 'golos_vs_stemy': dict(golos),
                 'dlit_nazvana': len(dl), 'dlit_otnoshenie_kvartili': kvart(dl),
                 'dlit_v_10proc': sum(1 for v in dl if 0.9 <= v <= 1.1), 'dlit_menshe_poloviny': sum(1 for v in dl if v < 0.5),
                 'primery': dict(prim)}
    # модели между собой
    mm = collections.Counter(); oba_vs_ss = collections.Counter(); tt = collections.Counter(); oba_t = collections.Counter()
    for k, r in R.items():
        if len(r) < 2: continue
        a, b = r['music'], r['next']
        mm['тональность одинаковая' if a['ton'] == b['ton'] and a['ton'][0] is not None else 'тональность разная'] += 1
        if a['ton'] == b['ton'] and a['ton'][0] is not None:
            ss = re.match(r'([A-G][#b]?):(\w+)', P[k].get('ss_tonalnost') or '')
            oba_vs_ss[kategoriya_ton(a['ton'][0], a['ton'][1], PC.get(ss.group(1)) if ss else None, ss.group(2) if ss else None)] += 1
        if a['bpm'] and b['bpm']:
            same = abs(a['bpm'] - b['bpm']) <= 0.05 * a['bpm']; tt['темп одинаковый ±5 %' if same else 'темп разный'] += 1
            if same: oba_t[kategoriya_temp(a['bpm'], P[k].get('fa_bpm_setki'))] += 1
    sv['modeli_mezhdu_soboj'] = {'ton': dict(mm), 'kogda_soglasny_ton_vs_ss2': dict(oba_vs_ss),
                                 'temp': dict(tt), 'kogda_soglasny_temp_vs_beat_this': dict(oba_t)}
    # где Essentia и SheetSage2 спорят о тональности — на чьей стороне модели
    st = collections.Counter(); st_prim = collections.defaultdict(list)
    for k, r in R.items():
        p = P[k]; ss = re.match(r'([A-G][#b]?):(\w+)', p.get('ss_tonalnost') or '')
        if not ss: continue
        a = (PC.get(ss.group(1)), ss.group(2)); e = (PC.get(p.get('fa_tonika') or ''), p.get('fa_lad'))
        if a == e: continue
        for m in FL_MODELI:
            if m not in r: continue
            x = tuple(r[m]['ton']); side = 'SheetSage2' if x == a else ('Essentia' if x == e else 'ни то ни другое')
            st['%s: %s' % (m, side)] += 1
            if len(st_prim['%s: %s' % (m, side)]) < 6: st_prim['%s: %s' % (m, side)].append(nm[k])
    sv['spor_essentia_ss2_storona'] = {'n_sporov': sum(1 for k in R if True) and sum(v for kk, v in st.items() if kk.startswith('music')),
                                       'schet': dict(st), 'primery': dict(st_prim)}
    # треки, где стемы сказали «голоса нет», а обе модели слышат голос
    sv['golos_stemy_net_modeli_da'] = [{'trek': nm[k], 'st6_vocals': P[k].get('st6_vocals'), 'ess_voice': P[k].get('ess_voice_instrumental'),
                                        'music': r['music']['pol'], 'next': r['next']['pol']}
                                       for k, r in R.items() if not P[k]['est_golos'] and len(r) == 2
                                       and r['music']['pol'] != 'нет голоса' and r['next']['pol'] != 'нет голоса']
    out['sverka'] = sv
    return out, R


# ───── 8. наметки островов: Flamingo-понятия + признаки ─────
def ostrova(T, D, OP, H, R, bez_fl=False, DV=None, k_ot=3, k_do=6):
    """bez_fl=True (10.11.2026, n = 260): Flamingo есть не у всех — понятия Flamingo не берём,
    вместо них добавляем четыре прибора: грусть и акустичность Essentia, доли стемов бас и прочее."""
    import numpy as np
    from sklearn.cluster import AgglomerativeClustering, KMeans
    from sklearn.metrics import adjusted_rand_score, silhouette_score
    dubli = {'0071_enya_libera_fiona_pears_the_city_of_prague_philharmonic_orch', '1037_vanessa_mae_widescreen',
             '2682_blondie_once_i_had_a_love_1975_version_remastered_2001', '2193_fpu_crockett_s_theme'}
    flag = lambda r, pole, x: float(x in r.get('music', {}).get(pole, [])) + float(x in r.get('next', {}).get(pole, []))
    vflag = lambda r, x: float(r.get('music', {}).get('vok', {}).get(x, False)) + float(r.get('next', {}).get('vok', {}).get(x, False))
    imena = []; X = []; ks = []
    for p in T:
        k = p['_papka']
        if k in dubli or k not in R or k not in D: continue
        r = R[k]; h = H.get(k, {})
        v = {} if bez_fl else {
            # звук словами (0..2 — сколько моделей сказали)
            'fl_синти-поп/нью-вейв/диско': max(flag(r, 'zhanry', 'synth-pop'), flag(r, 'zhanry', 'new wave'), flag(r, 'zhanry', 'disco/italo')),
            'fl_хор/сакральное': flag(r, 'zhanry', 'choral/sacred'), 'fl_эмбиент': max(flag(r, 'zhanry', 'ambient'), flag(r, 'zhanry', 'dark ambient')),
            'fl_неокласс/классика/кино': max(flag(r, 'zhanry', 'neoclassical'), flag(r, 'zhanry', 'classical'), flag(r, 'zhanry', 'cinematic/soundtrack')),
            'fl_трип-хоп/даунтемпо': flag(r, 'zhanry', 'trip-hop/downtempo'), 'fl_хаус/техно/edm': max(flag(r, 'zhanry', 'house'), flag(r, 'zhanry', 'techno'), flag(r, 'zhanry', 'electronic/edm')),
            'fl_хор_голоса': vflag(r, 'хор'), 'fl_собор/церковь': flag(r, 'prod', 'cathedral/church/chapel'),
            'fl_драм-машина': flag(r, 'instr', 'драм-машина/электронные ударные'), 'fl_струнные/оркестр': max(flag(r, 'instr', 'струнные'), flag(r, 'instr', 'оркестр')),
            'fl_тьма': flag(r, 'nastr', 'тьма/мрак'), 'fl_радость': flag(r, 'nastr', 'радость/подъём')}
        v.update({
            # приборы
            'минор': float(h.get('lad') == 'minor'), 'bVII': h.get('bVII', 0), 'круг': h.get('krug_pokrytie') or 0,
            'темп': (p.get('fa_bpm_setki') or 115) / 120, 'голос': float(p['est_golos']), 'вокал_стем': (p.get('st6_vocals') or 0) / 50,
            'ударные_стем': (p.get('st6_drums') or 0) / 30, 'повторы_нот': D[k]['povtor'], 'шаги': D[k]['shag_1_2'],
            'танцевальность': p.get('ess_danceability') or 0, 'электронность': p.get('ess_mood_electronic') or 0})
        if DV is not None:
            dv = DV.get(k)
            if not dv: continue
            # движение (11.11.2026, dvizhenie.py по смеси): гарм. атаки, размах громкости, пик, оживление, ударная доля
            v.update({'атаки_гарм': dv['ataki_garm'] / 5, 'размах_дБ': dv['razmah'] / 10, 'пик_громкости': dv['pik'],
                      'оживление': dv['ozhivlenie'], 'ударная_доля': dv['udarnaya'] * 3})
        if bez_fl:
            v.update({'грусть': p.get('ess_mood_sad') or 0, 'акустичность': p.get('ess_mood_acoustic') or 0,
                      'бас_стем': (p.get('st6_bass') or 0) / 30, 'прочее_стем': (p.get('st6_other') or 0) / 40})
        imena = list(v); X.append(list(v.values())); ks.append(k)
    X = np.array(X, dtype=float); Z = (X - X.mean(0)) / (X.std(0) + 1e-9)
    nm = {p['_papka']: p['_nazvanie'] for p in T}
    rez = {'n': len(ks), 'priznaki': imena, 'isklyucheny_dubli': sorted(dubli), 'k': {}}
    rng = np.random.default_rng(5)
    for k_ in range(k_ot, k_do + 1):
        lab = AgglomerativeClustering(n_clusters=k_, linkage='ward').fit_predict(Z)
        sil = float(silhouette_score(Z, lab))
        # устойчивость: 50 подвыборок 80 %, ARI с полной разметкой на общих треках
        ari = []
        for _ in range(50):
            idx = rng.choice(len(ks), int(0.8 * len(ks)), replace=False)
            l2 = AgglomerativeClustering(n_clusters=k_, linkage='ward').fit_predict(Z[idx])
            ari.append(adjusted_rand_score(lab[idx], l2))
        km = KMeans(n_clusters=k_, n_init=20, random_state=0).fit_predict(Z)
        rez['k'][k_] = {'silhouette': round(sil, 3), 'ari_podvyborki_mediana': round(float(np.median(ari)), 3),
                        'ari_podvyborki_p10': round(float(np.percentile(ari, 10)), 3),
                        'ari_ward_vs_kmeans': round(float(adjusted_rand_score(lab, km)), 3), 'razmery': sorted(collections.Counter(lab).values(), reverse=True)}
    # подробный состав для лучшего по устойчивости k
    # группы из 1–4 треков — это выбросы редкого признака, не остров: берём k, где все группы ≥ 5
    годные = [q for q in rez['k'] if min(rez['k'][q]['razmery']) >= 5] or list(rez['k'])
    best = max(годные, key=lambda q: rez['k'][q]['ari_podvyborki_mediana'])
    rez['vybran_k'] = best
    lab = AgglomerativeClustering(n_clusters=best, linkage='ward').fit_predict(Z)
    gr = []
    for g in sorted(set(lab), key=lambda g: -sum(lab == g)):
        m = lab == g
        prof = {imena[i]: round(float(Z[m, i].mean()), 2) for i in range(len(imena))}
        top = sorted(prof.items(), key=lambda x: -abs(x[1]))[:7]
        sr = {imena[i]: round(float(X[m, i].mean()), 2) for i in range(len(imena))}
        yad = collections.Counter(next(p['_yadro'] for p in T if p['_papka'] == ks[i]) for i in np.where(m)[0])
        gr.append({'n': int(m.sum()), 'otlichiya_z': top, 'srednie': sr, 'yadra': yad.most_common(4),
                   'treki': [nm[ks[i]] for i in np.where(m)[0]]})
    rez['gruppy'] = gr
    rez['metki'] = {nm[k]: int(l) for k, l in zip(ks, lab)}
    rez['papki'] = {nm[k]: k for k in ks}
    rez['bez_flamingo'] = bez_fl
    return rez


# ───── 9. Gemini: слова как текст (два прохода t0 / t0.5) ─────
STROKA = re.compile(r'^\[(\d+):(\d+(?:\.\d+)?)\](?:\s*-\s*\[\d+:\d+(?:\.\d+)?\])?\s*(LEAD|BACK)\s*:\s*(.*)$')
GLASN = re.compile(r'[aeiouyàâäéèêëîïôöùûüÿæœāēīūåáíóúýěůąęøаеёиоуыэюя]+', re.I)

def gem_chitat(put):
    try: txt = open(put, encoding='utf-8').read()
    except Exception: return None
    tip = re.search(r'ТИП:\s*(.+)', txt); yaz = re.search(r'ЯЗЫК:\s*(.+)', txt)
    st = []; proza = 0
    for l in txt.splitlines()[2:]:
        m = STROKA.match(l.strip())
        if m: st.append((int(m.group(1)) * 60 + float(m.group(2)), m.group(3), m.group(4).strip()))
        elif l.strip(): proza += 1
    return {'tip': tip.group(1).strip() if tip else None, 'yazyk': yaz.group(1).strip() if yaz else None,
            'stroki': st, 'proza': proza}

def norm(s):
    return re.sub(r'\s+', ' ', re.sub(r'[^\w\s]', ' ', s.lower())).strip()

def yazyk_gruppa(y):
    y = (y or '').lower()
    if not y or y in ('нет', 'неизвестен'): return 'нет/неизвестен'
    for k, pat in (('латынь/псевдолатынь', r'латин|латын|псевдолат'), ('английский', r'англ'), ('французский', r'франц'),
                   ('латышский', r'латыш'), ('итальянский', r'итал'), ('чешский', r'чеш'), ('древнегреческий', r'греч'),
                   ('немецкий', r'немец'), ('русский', r'русск'), ('бамбара', r'бамбар')):
        if re.search(pat, y): return k
    return 'другой'

OBRAZY = {  # группы по lyrics_dna.md скилла (сваи ядра «Сакральное сердце») + обиходные
    'вода/море/плыть': r'water|sea|seas|ocean|river|rain|raining|wave|waves|shore|sail|sailing|tide|flow|flowing|drift|ship|island|mer|eau|pluie|vague|jūra|ūdens|upe|lietus|mare|aqua|acqua|moře|voda|déšť',
    'свет/солнце/огонь': r'light|lights|shine|shining|sun|sunshine|bright|glow|fire|flame|burning|burn|lumière|soleil|feu|gaisma|saule|lux|luce|sole|světlo|slunce',
    'ночь/тьма/тень': r'night|nights|midnight|dark|darkness|shadow|shadows|twilight|nuit|noir|noire|ombre|nakts|tumsa|notte|buio|noc|tma',
    'луна/звёзды/небо': r'moon|moonlight|moonlit|star|stars|sky|skies|lune|étoile|étoiles|ciel|zvaigzne|zvaigznes|mēness|debesis|stella|stelle|cielo|hvězd\w*|nebe',
    'серебро': r'silver|argent|argenté|sudrab\w*|argento|stříbr\w*',
    'полёт/воздух/ветер': r'fly|flying|flight|wing|wings|soar|float|floating|bird|birds|air|wind|voler|vole|aile|ailes|vent|lidot|putns|vējš|volare|vento',  # не 'let' (чеш. «полёт») — ловит англ. let
    'любовь/сердце': r'love|lover|loving|heart|hearts|kiss|amour|aime|cœur|coeur|mīl\w*|sirds|amore|cuore|lásk\w*|srdce',
    'сакральное': r'god|lord|holy|heaven|angel|angels|pray|prayer|soul|deus|dominus|domine|sanctus|amen|gloria|kyrie|dieu|dievs|eņģel\w*|jesu|miserere|ave|maria|spiritu',
    'нести/держать/вести': r'carry|hold|holding|take me|lead me|raise|lift|lifting|bring me|porte',
    'сон/мечта': r'dream|dreams|dreaming|sleep|rêve|rêves|sogno|sapņ\w*|sen',
    'дом/возвращение': r'home|return|come back|maison|mājas',
    'уход/прощание': r'goodbye|farewell|go away|leave|leaving|adieu|au revoir|ardievu',
    'время/вечность': r'time|forever|eternity|toujours|temps|tempo|laiks|mūžīg\w*',
    'танец/ночная жизнь': r'dance|dancing|disco|boogie|party|club|danse|danser|dejo\w*',
}

def gemini_razbor(T, ostr):
    nm = {p['_papka']: p['_nazvanie'] for p in T}; P = {p['_papka']: p for p in T}
    kontur = {}
    for i, g in enumerate(ostr.get('gruppy', [])):
        for t in g['treki']: kontur[t] = 'kontur_%d_n%d' % (i, g['n'])
    G = {}
    for p in T:
        d = os.path.join(BAZA, p['_papka'], 'gemini')
        a = gem_chitat(os.path.join(d, 'out_t0.txt')); b = gem_chitat(os.path.join(d, 'out_t0.5.txt'))
        if a: G[p['_papka']] = {'t0': a, 't05': b, 'model': j(os.path.join(d, 'MODEL.json')) or {}}
    out = {'n_gemini': len(G), 'n_golos': sum(1 for p in T if p['est_golos']),
           'gemini_bez_golosa': [nm[k] for k in G if not P[k]['est_golos']],
           'golos_bez_gemini': [nm[k] for k in P if P[k]['est_golos'] and k not in G]}
    out['modeli'] = dict(collections.Counter('%s / %s' % (g['model'].get('t0'), g['model'].get('t0.5')) for g in G.values()))
    out['proshody_odnoj_modelyu'] = sum(1 for g in G.values() if g['model'].get('t0') and g['model'].get('t0') == g['model'].get('t0.5'))
    out['bez_MODEL_json'] = sum(1 for g in G.values() if not g['model'])
    # 1. тип
    out['tip_t0'] = dict(collections.Counter(g['t0']['tip'] for g in G.values()))
    out['tip_t0_i_t05_sovpal'] = sum(1 for g in G.values() if g['t05'] and g['t0']['tip'] == g['t05']['tip'])
    # 2. языки
    out['yazyk_gruppa_t0'] = dict(collections.Counter(yazyk_gruppa(g['t0']['yazyk']) for g in G.values()))
    out['yazyk_mnogo'] = [{'trek': nm[k], 'yazyk': g['t0']['yazyk']} for k, g in G.items() if ',' in (g['t0']['yazyk'] or '')]
    out['yazyk_t0_i_t05_sovpal'] = sum(1 for g in G.values() if g['t05'] and yazyk_gruppa(g['t0']['yazyk']) == yazyk_gruppa(g['t05']['yazyk']))
    # 3–5. по трекам
    rows = []
    for k, g in G.items():
        st = g['t0']['stroki']; p = P[k]
        if not st:
            rows.append({'k': k, 'trek': nm[k], 'strok': 0}); continue
        ns = [norm(s[2]) for s in st if norm(s[2])]
        c = collections.Counter(ns)
        povt = 1 - len(c) / len(ns) if ns else None
        mantry = [x for x, n in c.items() if n >= 4 and len(x.split()) <= 4]
        t0_, t1_ = st[0][0], st[-1][0]
        dl = p['dlitelnost_s']
        slogi = [len(GLASN.findall(x)) for x in ns]
        pauzy = [b[0] - a[0] for a, b in zip(st, st[1:])]
        back = sum(1 for s in st if s[1] == 'BACK')
        # сравнение слогов с нотами мелодии SheetSage2 в окне строки (только если мелодия из SheetSage2 — с временем записи)
        noty_na_slog = None
        src = p.get('mel_istochnik') or ''
        if src.startswith('sheetsage2') and os.path.exists(os.path.join(BAZA, k, src)):
            n_, _ = noty_midi(os.path.join(BAZA, k, src)); on = [x[0] for x in verhnij(n_)]
            rr = []
            for (ta, _, tx), nxt in zip(st, st[1:] + [(min(dl, st[-1][0] + 6), None, None)]):
                tb = min(nxt[0], ta + 12)
                sl = len(GLASN.findall(norm(tx)))
                if sl >= 3 and tb > ta:
                    nn = sum(1 for t in on if ta <= t < tb)
                    rr.append(nn / sl)
            noty_na_slog = med(rr)
        # два прохода
        b = g['t05']; sov = None; strok_otn = None
        if b and b['stroki']:
            wa = set(' '.join(ns).split()); wb = set(' '.join(norm(s[2]) for s in b['stroki']).split())
            sov = len(wa & wb) / len(wa | wb) if wa | wb else None
            strok_otn = len(b['stroki']) / len(st)
        rows.append({'k': k, 'trek': nm[k], 'strok': len(st), 'unik_strok': len(c), 'dolya_povtornyh': round(povt, 3) if povt is not None else None,
                     'max_povtor': max(c.values()) if c else 0, 'mantr': len(mantry),
                     'mantra_slov': [len(x.split()) for x in mantry][:3],
                     'strok_v_min_golosa': round(len(st) / max(1, (t1_ - t0_) / 60), 1) if t1_ > t0_ else None,
                     'strok_v_min_treka': round(len(st) / (dl / 60), 1),
                     'slogov_v_stroke': med(slogi), 'pervaya_stroka_s': round(t0_, 1),
                     'golos_ss2_s': None, 'posle_poslednej_s': round(dl - t1_, 1),
                     'pauza_max_s': round(max(pauzy), 1) if pauzy else None, 'pauz_20s': sum(1 for x in pauzy if x >= 20),
                     'back_strok': back, 'back_dolya': round(back / len(st), 3), 'noty_na_slog': noty_na_slog,
                     'za_koncom_treka': sum(1 for s in st if s[0] > dl + 2),
                     'slova_t0_t05_zhakkar': round(sov, 3) if sov is not None else None,
                     'strok_t05_k_t0': round(strok_otn, 2) if strok_otn else None,
                     'proza_t0': g['t0']['proza'], 'tip': g['t0']['tip'], 'yazyk': yazyk_gruppa(g['t0']['yazyk']),
                     'yadro': p['_yadro'], 'kontur': kontur.get(nm[k])})
        # вход голоса по SheetSage2 vocal.lab
        vl = os.path.join(BAZA, k, 'sheetsage2', 'melody_vocal.lab')
        if os.path.exists(vl):
            s_ = [l.split('\t') for l in open(vl).read().split('\n') if l.count('\t') >= 2]
            if s_: rows[-1]['golos_ss2_s'] = float(s_[0][0])
    R = [r for r in rows if r.get('strok')]
    out['n_so_strokami'] = len(R)
    out['povtory'] = {'dolya_povtornyh_strok_kvartili': kvart([r['dolya_povtornyh'] for r in R]),
                      'max_povtor_kvartili': kvart([r['max_povtor'] for r in R]),
                      'treki_s_mantroj_4plus_le4slov': sum(1 for r in R if r['mantr']),
                      'samye_refrennye': sorted([{'trek': r['trek'], 'dolya': r['dolya_povtornyh'], 'max': r['max_povtor']} for r in R], key=lambda x: -x['dolya'])[:8],
                      'naimenee_refrennye': sorted([{'trek': r['trek'], 'dolya': r['dolya_povtornyh'], 'strok': r['strok']} for r in R], key=lambda x: x['dolya'])[:6],
                      'max_povtor_top': sorted([{'trek': r['trek'], 'max': r['max_povtor']} for r in R], key=lambda x: -x['max'])[:6]}
    out['plotnost'] = {'strok_kvartili': kvart([r['strok'] for r in R]),
                       'strok_v_min_golosa_kvartili': kvart([r['strok_v_min_golosa'] for r in R]),
                       'slogov_v_stroke_kvartili': kvart([r['slogov_v_stroke'] for r in R]),
                       'noty_na_slog_kvartili': kvart([r['noty_na_slog'] for r in R]),
                       'noty_na_slog_n': sum(1 for r in R if r['noty_na_slog'] is not None),
                       'noty_na_slog_mensh_0_8': sum(1 for r in R if r['noty_na_slog'] is not None and r['noty_na_slog'] < 0.8),
                       'noty_na_slog_bolshe_1_5': sum(1 for r in R if r['noty_na_slog'] is not None and r['noty_na_slog'] > 1.5),
                       'pervaya_stroka_s_kvartili': kvart([r['pervaya_stroka_s'] for r in R]),
                       'pervaya_stroka_vs_ss2_v_5s': sum(1 for r in R if r['golos_ss2_s'] is not None and abs(r['pervaya_stroka_s'] - r['golos_ss2_s']) <= 5),
                       'pervaya_stroka_vs_ss2_n': sum(1 for r in R if r['golos_ss2_s'] is not None),
                       'posle_poslednej_s_kvartili': kvart([r['posle_poslednej_s'] for r in R]),
                       'pauza_max_kvartili': kvart([r['pauza_max_s'] for r in R]),
                       'treki_s_pauzoj_20s': sum(1 for r in R if r['pauz_20s']),
                       'dlinnye_pauzy_top': sorted([{'trek': r['trek'], 'pauza': r['pauza_max_s']} for r in R], key=lambda x: -(x['pauza'] or 0))[:6]}
    out['back'] = {'treki_s_back': sum(1 for r in R if r['back_strok']), 'back_dolya_kvartili_u_kogo_est': kvart([r['back_dolya'] for r in R if r['back_strok']]),
                   'back_20plus_proc': sum(1 for r in R if r['back_dolya'] >= 0.2),
                   'top': sorted([{'trek': r['trek'], 'dolya': r['back_dolya']} for r in R], key=lambda x: -x['dolya'])[:8]}
    # по ядрам и контурам
    def svod(kl):
        g_ = collections.defaultdict(list)
        for r in R: g_[r[kl]].append(r)
        return {str(x): {'n': len(v), 'slova': sum(1 for r in v if r['tip'] == 'слова'), 'smeshano': sum(1 for r in v if r['tip'] == 'смешано'),
                         'ne_angl': sum(1 for r in v if r['yazyk'] != 'английский'),
                         'povtornyh_med': med([r['dolya_povtornyh'] for r in v]), 'mantra': sum(1 for r in v if r['mantr']),
                         'back': sum(1 for r in v if r['back_strok']), 'strok_v_min_med': med([r['strok_v_min_golosa'] for r in v])}
                for x, v in sorted(g_.items(), key=lambda x: -len(x[1]))}
    out['po_yadram'] = svod('yadro'); out['po_konturam'] = svod('kontur')
    out['kontury_nazvaniya'] = {('kontur_%d_n%d' % (i, g['n'])): g['yadra'][:2] for i, g in enumerate(ostr.get('gruppy', []))}
    # 6. образы
    ob = {}
    for gr, pat in OBRAZY.items():
        rx = re.compile(r'\b(?:%s)\b' % pat, re.I); tr = 0; slova = collections.Counter(); prim = []
        for k, g in G.items():
            txt = ' '.join(s[2] for s in g['t0']['stroki']).lower()
            hits = [m.group(0) for m in rx.finditer(txt)]
            if hits:
                tr += 1; slova.update(set(hits))
                if len(prim) < 5: prim.append(nm[k])
        ob[gr] = {'trekov': tr, 'slova_top': slova.most_common(8), 'primery': prim}
    out['obrazy'] = dict(sorted(ob.items(), key=lambda x: -x[1]['trekov']))
    # «свет сквозь тьму»: свет и ночь в одном треке
    rs, rn = re.compile(r'\b(?:%s)\b' % OBRAZY['свет/солнце/огонь'], re.I), re.compile(r'\b(?:%s)\b' % OBRAZY['ночь/тьма/тень'], re.I)
    oba_ = [nm[k] for k, g in G.items() if rs.search(' '.join(s[2] for s in g['t0']['stroki'])) and rn.search(' '.join(s[2] for s in g['t0']['stroki']))]
    out['svet_i_noch_vmeste'] = {'n': len(oba_), 'treki': oba_}
    out['obrazy_n'] = sum(1 for g in G.values() if g['t0']['stroki'])
    # частые слова вообще (без служебных), по числу треков
    stop = set('the a an and or to of in on at for with is are be it i you me my your we he she they this that so not no oh ooh ah yeah la na da do don t s m ll re ve just all can will what when like but up down out now there here go get got let come one know la le les de du des et je tu il elle un une est pas que qui en au ne se sa son mon ma il y on and'.split())
    wc = collections.Counter()
    for g in G.values():
        wc.update({w for s in g['t0']['stroki'] for w in norm(s[2]).split() if len(w) > 2 and w not in stop})
    out['slova_top30_po_trekam'] = wc.most_common(30)
    # 7. надёжность
    out['nadezhnost'] = {'strok_t05_k_t0_kvartili': kvart([r['strok_t05_k_t0'] for r in R]),
                         'strok_rashozhdenie_v_1_5_raza_plus': sum(1 for r in R if r['strok_t05_k_t0'] and (r['strok_t05_k_t0'] >= 1.5 or r['strok_t05_k_t0'] <= 1 / 1.5)),
                         'slova_zhakkar_kvartili': kvart([r['slova_t0_t05_zhakkar'] for r in R]),
                         'slova_zhakkar_menee_0_3': sorted([{'trek': r['trek'], 'zh': r['slova_t0_t05_zhakkar'], 'yazyk': r['yazyk'], 'tip': r['tip']} for r in R if (r['slova_t0_t05_zhakkar'] or 0) < 0.3], key=lambda x: x['zh']),
                         'stroki_za_koncom_treka_trekov': sum(1 for r in R if r['za_koncom_treka']),
                         'proza_vmesto_formata': [r['trek'] for r in R if r['proza_t0']],
                         'zhakkar_po_tipu': {t: med([r['slova_t0_t05_zhakkar'] for r in R if r['tip'] == t]) for t in {r['tip'] for r in R}},
                         'zhakkar_po_yazyku': {t: [med([r['slova_t0_t05_zhakkar'] for r in R if r['yazyk'] == t]), sum(1 for r in R if r['yazyk'] == t)] for t in {r['yazyk'] for r in R}}}
    out['po_trekam'] = [{k_: v for k_, v in r.items() if k_ != 'k'} for r in rows]
    return out


def kalibrovannaya_melodiya(T, otchet):
    """Мелодия для анализа по итогам калибровки (baza/KALIBROVKA_130.json, 09.11.2026).
    Партитура вместо SheetSage2 — только если: эталон подтверждён мерой БЕЗ ПОВТОРОВ (нуль-модель 0 %),
    это тот же файл, что взят в SVODKA, в нём ≥ половины нот SheetSage2 (не фрагмент) и < 95 % повторов.
    Иначе мелодия и mel_* пересчитываются из SheetSage2 (melody_vocal.mid, иначе melody.mid), как в izvlech."""
    if NN != 130: return melodiya_po_sverke(T, otchet)
    K = j(os.path.join(BAZA, 'KALIBROVKA_130.json'))
    if not K: return
    strog = set(((K.get('svod') or {}).get('bez_povtorov') or {}).get('podtv_treki', {}))
    etal = {t['papka']: t['naive_etalon'] for t in K['treki']}
    zamena = []; ostavleno = []
    for p in T:
        src = p.get('mel_istochnik') or ''
        if not src.startswith('partitura'): continue
        d = os.path.join(BAZA, p['_papka'])
        ss = None
        for f in ('melody_vocal.mid', 'melody.mid'):
            q = os.path.join(d, 'sheetsage2', f)
            if os.path.exists(q) and len(noty_midi(q)[0]) >= 8: ss = ('sheetsage2/' + f, q); break
        n_ss = len(verhnij(noty_midi(ss[1])[0])) if ss else 0
        fajl = os.path.basename(src)
        prichiny = []
        if p['_nazvanie'] not in strog: prichiny.append('не подтверждена мерой без повторов')
        if fajl != etal.get(p['_papka']) and fajl.endswith('.mid'): prichiny.append('не тот кандидат, что в калибровке')
        if n_ss and (p.get('mel_not') or 0) < 0.5 * n_ss: prichiny.append('фрагмент: нот %s при %d у SheetSage2' % (p.get('mel_not'), n_ss))
        if (p.get('mel_dolya_povtorov') or 0) >= 0.95: prichiny.append('повторов %.0f %%' % (100 * p['mel_dolya_povtorov']))
        if src == 'partitura' and not fajl.endswith('.mid'): prichiny = [x for x in prichiny if 'кандидат' not in x]
        if prichiny and ss:
            ton = tonika_iz(p.get('ss_tonalnost')) if p.get('ss_tonalnost') else None
            for k_ in [k_ for k_ in p if k_.startswith('mel_')]: p.pop(k_)
            p.update(melodiya(verhnij(noty_midi(ss[1])[0]), ton)); p['mel_istochnik'] = ss[0]
            zamena.append({'trek': p['_nazvanie'], 'bylo': src, 'prichiny': prichiny})
        else:
            ostavleno.append({'trek': p['_nazvanie'], 'partitura': src})
    otchet['melodiya_kalibrovka'] = {'pravilo': kalibrovannaya_melodiya.__doc__.strip(), 'zameneno_na_ss2': zamena,
                                     'ostavlena_partitura': ostavleno}


def melodiya_po_sverke(T, otchet):
    """N ≠ 130 (10.11.2026): sverka_not уже считается по правилам калибровки (progon.py: схлоп повторов,
    MuScriptor не подтверждает один, фрагменты не берутся). Мелодия = partitura_dlya_melodii из sverka_not,
    если она есть; иначе SheetSage2. SVODKA могла устареть — mel_* пересчитываются, где источник другой."""
    zam = []; part = 0
    for p in T:
        d = os.path.join(BAZA, p['_papka'])
        pdm = (j(os.path.join(d, 'sverka_not.json')) or {}).get('partitura_dlya_melodii')
        cel = None
        if pdm and os.path.exists(os.path.join(d, 'partitura', pdm)):
            cel = ('partitura/' + pdm, os.path.join(d, 'partitura', pdm)); part += 1
        else:
            for f in ('melody_vocal.mid', 'melody.mid'):
                q = os.path.join(d, 'sheetsage2', f)
                if os.path.exists(q) and len(noty_midi(q)[0]) >= 8: cel = ('sheetsage2/' + f, q); break
        if not cel or p.get('mel_istochnik') == cel[0]: continue
        ton = tonika_iz(p.get('ss_tonalnost')) if p.get('ss_tonalnost') else None
        bylo = p.get('mel_istochnik')
        for k_ in [k_ for k_ in p if k_.startswith('mel_')]: p.pop(k_)
        p.update(melodiya(verhnij(noty_midi(cel[1])[0]), ton)); p['mel_istochnik'] = cel[0]
        zam.append({'trek': p['_nazvanie'], 'bylo': bylo, 'stalo': cel[0]})
    otchet['melodiya_kalibrovka'] = {'pravilo': melodiya_po_sverke.__doc__.strip(), 'partitura_trekov': part, 'zameneno': zam}


def perestroit_analiz_130():
    """ANALIZ_130.json заново — тем же analiz_bazy.py, но только по первым 130 позициям SPISOK
    (в baza/ уже больше 130 папок, а analiz_bazy берёт все)."""
    import analiz_bazy as AB
    perv = {z['papka'] for z in (j(os.path.join(BAZA, 'SPISOK.json')) or [])[:NN]}
    treki = [p for p in AB.glubokij_sloj() if p['_papka'] in perv]
    rez = {'lyogkij_sloj_vsya_biblioteka': AB.lyogkij_sloj(), 'treki': treki, 'slovar': AB.slovar(treki),
           'nadezhnost_priborov': AB.nadezhnost(treki), 'ZAKON_1': 'описание того, что уже нравится; не предсказание',
           'otbor': 'первые %d позиций baza/SPISOK.json' % NN}
    json.dump(rez, open(os.path.join(BAZA, 'ANALIZ_%d.json' % NN), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
    print('ANALIZ_%d.json пересобран:' % NN, len(treki), 'треков')


def main():
    if '--perestroit' in sys.argv: perestroit_analiz_130()
    A = json.load(open(os.path.join(BAZA, 'ANALIZ_%d.json' % NN), encoding='utf-8'))
    T = A['treki']
    lib = {}
    for l in open(os.path.join(KOREN, 'db', 'favorites_master.jsonl'), encoding='utf-8'):
        d = json.loads(l)
        if d.get('type') == 'library_track': lib.setdefault(str(d['rank']), d)
    for p in T:
        z = lib.get(str(p['rank']), {})
        p['_yadro'] = z.get('core'); p['_klaster'] = z.get('cluster_label')
    out = {'n': len(T), 'ZAKON_1': 'описание того, что уже нравится; не предсказание'}
    kalibrovannaya_melodiya(T, out)

    # ── 1. мелодии
    IV = {}
    for p in T:
        iv = melodiya_intervaly(p)
        if iv and len(iv) >= 20: IV[p['_papka']] = iv
    nm = {p['_papka']: p['_nazvanie'] for p in T}
    out['melodii_vosstanovleno'] = len(IV)
    # сверка: совпадает ли число нот с mel_not
    rash = [k for k in IV if abs(len(IV[k]) + 1 - next(p['mel_not'] for p in T if p['_papka'] == k)) > 1]
    out['melodii_rashozhdenie_s_mel_not'] = rash

    # интервалы: по трекам (медианы) и общая сумма
    def doli(iv):
        n = len(iv); a = [abs(x) for x in iv]
        return {'povtor': sum(1 for x in a if x == 0) / n, 'shag_1_2': sum(1 for x in a if 1 <= x <= 2) / n,
                'terciya_3_4': sum(1 for x in a if 3 <= x <= 4) / n, 'skachok_5plus': sum(1 for x in a if x >= 5) / n,
                'vniz_2': sum(1 for x in iv if x == -2) / n, 'vverh_2': sum(1 for x in iv if x == 2) / n,
                'vniz_vse': sum(1 for x in iv if x < 0) / n, 'vverh_vse': sum(1 for x in iv if x > 0) / n}
    D = {k: doli(v) for k, v in IV.items()}
    out['intervaly_mediana_po_trekam_proc'] = {f: round(100 * med([d[f] for d in D.values()]), 1) for f in next(iter(D.values()))}
    vse = [x for v in IV.values() for x in v]
    out['intervaly_vse_noty_proc'] = {f: round(100 * v, 1) for f, v in doli(vse).items()}
    out['vniz_2_bolshe_vverh_2_trekov'] = sum(1 for d in D.values() if d['vniz_2'] > d['vverh_2'])

    # опевание
    OP = {k: opevanie(v) for k, v in IV.items()}
    def dolya(f, porog=1):
        return sum(1 for o in OP.values() if o[f] >= porog)
    out['opevanie'] = {
        'n_trekov': len(OP),
        'tochno_-2-1+1+2_hotya_by_raz': dolya('tochno'), 'tochno_2plus_raz': dolya('tochno', 2),
        'povoroty_hotya_by_raz': dolya('povoroty'), 'povoroty_2plus': dolya('povoroty', 2),
        'zerkalo_+2+1-1-2_i_povoroty_hotya_by_raz': dolya('zerkalo_i_povoroty'),
        'povoroty_ili_zerkalo_hotya_by_raz': sum(1 for o in OP.values() if o['povoroty'] + o['zerkalo_i_povoroty'] >= 1),
        'semya_shagovyj_vozvrat_hotya_by_raz': dolya('semya_shagovyj_vozvrat'),
        'semya_3plus_raz': dolya('semya_shagovyj_vozvrat', 3),
        'semya_na_100_mediana': med([o['na_100_intervalov_semya'] for o in OP.values()]),
    }
    # нуль-модель: те же интервалы трека, перемешанные (20 раз)
    random.seed(7); nul = collections.Counter(); nul_sem = []
    for _ in range(20):
        n1 = n2 = 0; s = []
        for v in IV.values():
            w = v[:]; random.shuffle(w); o = opevanie(w)
            n1 += o['povoroty'] + o['zerkalo_i_povoroty'] >= 1; n2 += o['semya_shagovyj_vozvrat'] >= 3
            s.append(o['na_100_intervalov_semya'])
        nul['povoroty_ili_zerkalo'] += n1 / 20; nul['semya_3plus'] += n2 / 20; nul_sem.append(med(s))
    out['opevanie']['nul_model_perem_intervaly'] = {k: round(v, 1) for k, v in nul.items()}
    out['opevanie']['nul_model_semya_na_100_mediana'] = med(nul_sem)
    out['opevanie']['bez_figury_povoroty_ili_zerkalo'] = sorted(nm[k] for k, o in OP.items()
                                                             if o['povoroty'] + o['zerkalo_i_povoroty'] == 0)
    out['opevanie']['po_trekam'] = {nm[k]: o for k, o in OP.items()}

    # частые ходы: число треков, где ход встречается ≥2 раз
    for k_iv, imya in ((3, 'hody_4_noty'), (4, 'hody_5_not')):
        df = collections.Counter(); df_nz = collections.Counter(); tot = collections.Counter()
        for v in IV.values():
            c = collections.Counter(grams(v, k_iv)); tot.update(c)
            for g, n in c.items():
                if n >= 2:
                    df[g] += 1
                    if sum(1 for x in g if x == 0) <= 1: df_nz[g] += 1
        out[imya] = {'vse_top12_treki': [[list(g), n] for g, n in df.most_common(12)],
                     'ne_bolee_1_povtora_top15_treki': [[list(g), n] for g, n in df_nz.most_common(15)],
                     'vsego_hodov_razlichnyh': len(tot)}

    # крайности
    kr = []
    for p in T:
        if p['_papka'] not in IV: continue
        kr.append({'trek': p['_nazvanie'], 'povtorov': p['mel_dolya_povtorov'], 'unik4': p['mel_unikalnost_4gramm'],
                   'not_v_s': p['mel_not_v_sek'], 'diapazon': p['mel_diapazon_polutonov'], 'not': p['mel_not'],
                   'shag_1_2': round(D[p['_papka']]['shag_1_2'], 3), 'skachok5': p['mel_dolya_skachkov_5plus'],
                   'doverie': p['doverie_melodii'].split(':')[0], 'istochnik': p['mel_istochnik']})
    out['krajnosti'] = {
        'bolshe_vsego_povtorov': sorted(kr, key=lambda r: -r['povtorov'])[:8],
        'samye_nepovtoryayushchiesya_unik4': sorted(kr, key=lambda r: -r['unik4'])[:8],
        'samye_povtoryayushchiesya_unik4': sorted(kr, key=lambda r: r['unik4'])[:8],
        'bolshe_vsego_shagov': sorted(kr, key=lambda r: -r['shag_1_2'])[:6],
        'bystrye_not_v_s': sorted(kr, key=lambda r: -r['not_v_s'])[:6],
        'mediany': {'povtorov': med([r['povtorov'] for r in kr]), 'unik4': med([r['unik4'] for r in kr]),
                    'not_v_s': med([r['not_v_s'] for r in kr]), 'diapazon': med([r['diapazon'] for r in kr])},
        'povtorov_50plus_trekov': sum(1 for r in kr if r['povtorov'] >= 0.5),
        'unik4_80plus_trekov': sum(1 for r in kr if r['unik4'] >= 0.8),
    }

    # ── 2. родственники
    keys = sorted(IV)
    G = {k: filtr(set(grams(IV[k], 3))) for k in keys}
    Graw = {k: set(grams(IV[k], 3)) for k in keys}
    G5 = {k: filtr(set(grams(IV[k], 4))) for k in keys}
    pary = []
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            pary.append((zhakkar(G[a], G[b]), a, b))
    pary.sort(reverse=True)
    # нуль-модель для топ-пар и общее распределение по случайной выборке пар
    random.seed(11)
    def perem(k):
        w = IV[k][:]; random.shuffle(w); return w
    def nul_para(a, b, raz=10):
        return S.mean(zhakkar(filtr(set(grams(perem(a), 3))), filtr(set(grams(perem(b), 3)))) for _ in range(raz))
    vse_j = [x[0] for x in pary]
    top = []
    for jv, a, b in pary[:25]:
        top.append({'a': nm[a], 'b': nm[b], 'zhakkar_4noty_proc': round(100 * jv, 1),
                    'zhakkar_bez_filtra_proc': round(100 * zhakkar(Graw[a], Graw[b]), 1),
                    'zhakkar_5not_proc': round(100 * zhakkar(G5[a], G5[b]), 1),
                    'nul_model_proc': round(100 * nul_para(a, b), 1),
                    'odin_artist': artist(nm[a]) == artist(nm[b]),
                    'not_a_b': [len(IV[a]) + 1, len(IV[b]) + 1],
                    'povtorov_a_b': [round(D[a]['povtor'], 2), round(D[b]['povtor'], 2)]})
    out['rodstvenniki'] = {
        'metod': 'Жаккар множеств 4-нотных интервальных ходов (3 интервала), ходы с ≥2 повторами одной ноты выброшены; '
                 'нуль-модель — интервалы каждого трека перемешаны (10 раз)',
        'n_par': len(pary), 'mediana_proc': round(100 * S.median(vse_j), 1),
        'p95_proc': round(100 * sorted(vse_j)[int(0.95 * len(vse_j))], 1),
        'p99_proc': round(100 * sorted(vse_j)[int(0.99 * len(vse_j))], 1), 'top25': top}
    # отношение к нуль-модели: какие пары выше случайного сильнее всего (по выборке топ-300)
    izb = []
    for jv, a, b in pary[:300]:
        nn = nul_para(a, b, 6)
        izb.append({'a': nm[a], 'b': nm[b], 'proc': round(100 * jv, 1), 'nul': round(100 * nn, 1),
                    'izbytok': round(100 * (jv - nn), 1), 'odin_artist': artist(nm[a]) == artist(nm[b])})
    izb.sort(key=lambda r: -r['izbytok'])
    # фон: избыток над нуль-моделью у 300 случайных пар
    random.seed(13); sl = random.sample(pary, 300)
    fon = sorted(jv - nul_para(a, b, 6) for jv, a, b in sl)
    out['rodstvenniki']['fon_izbytok_sluchajnyh_300_par_proc'] = {
        'mediana': round(100 * S.median(fon), 1), 'p95': round(100 * fon[int(0.95 * len(fon))], 1),
        'max': round(100 * fon[-1], 1)}
    out['rodstvenniki']['top15_po_izbytku_nad_nul'] = izb[:15]
    # проверка метода: одна и та же песня в разных версиях (Orinoco Flow, Crockett's Theme, Widescreen)
    def iskat(sub): return [k for k in keys if sub in nm[k].lower()]
    kontrol = {}
    rang = {(a, b): r for r, (_, a, b) in enumerate(pary)}
    for sub in ('orinoco', 'crockett', 'widescreen'):
        ks = iskat(sub)
        for i, a in enumerate(ks):
            for b in ks[i + 1:]:
                x, y = sorted([a, b])
                kontrol['%s <путь> %s' % (nm[x], nm[y])] = {'proc': round(100 * zhakkar(G[x], G[y]), 1),
                                                       'rang_iz': [rang.get((x, y)), len(pary)]}
    out['rodstvenniki']['kontrol_odna_pesnya'] = kontrol
    # одинаковые артисты: средний Жаккар внутри артиста против остального
    vnutri = [jv for jv, a, b in pary if artist(nm[a]) == artist(nm[b])]
    out['rodstvenniki']['odin_artist_mediana_proc'] = round(100 * S.median(vnutri), 1) if vnutri else None
    out['rodstvenniki']['odin_artist_par'] = len(vnutri)

    # ── 3. гармония
    H = {}
    for p in T:
        st = p.get('_stupeni') or []
        if len(st) < 8: continue
        mode = 'minor' if 'minor' in (p.get('ss_tonalnost') or '') else 'major'
        c = collections.Counter(); tot = len(st)
        for s in st:
            r, maj = kach(s); c[(r, maj)] += 1
        dl = lambda r, maj: c[(r, maj)] / tot
        kr_ = glavnyj_krug(st)
        H[p['_papka']] = {'trek': p['_nazvanie'], 'lad': mode, 'yadro': p['_yadro'], 'akkordov': tot,
                          'raznyh': len(set(st)),
                          'bVII': dl('bVII', True), 'bVI': dl('bVI', True), 'bIII': dl('bIII', True),
                          'V_maj': dl('V', True), 'v_min': dl('V', False), 'IV_maj': dl('IV', True), 'iv_min': dl('IV', False),
                          'krug': list(kr_[0]) if kr_ else None, 'krug_pokrytie': round(kr_[1], 2) if kr_ else None,
                          'krug_povtorov': kr_[2] if kr_ else None}
    POR = 0.05
    mi = [h for h in H.values() if h['lad'] == 'minor']; ma = [h for h in H.values() if h['lad'] == 'major']
    out['garmoniya'] = {
        'n': len(H), 'minor': len(mi), 'major': len(ma), 'porog_ispolzuet': '≥5 % аккордовых событий',
        'minor_bVII': sum(1 for h in mi if h['bVII'] >= POR), 'minor_bVI': sum(1 for h in mi if h['bVI'] >= POR),
        'minor_bIII': sum(1 for h in mi if h['bIII'] >= POR),
        'minor_V_maj': sum(1 for h in mi if h['V_maj'] >= POR), 'minor_v_min': sum(1 for h in mi if h['v_min'] >= POR),
        'minor_IV_maj_dorijskij': sum(1 for h in mi if h['IV_maj'] >= POR),
        'minor_naturalnyj_bez_V_s_bVII_ili_bVI': sum(1 for h in mi if h['V_maj'] < POR and (h['bVII'] >= POR or h['bVI'] >= POR)),
        'minor_bez_V_vovse': sum(1 for h in mi if h['V_maj'] < POR),
        'major_bVII_miksolidijskij': sum(1 for h in ma if h['bVII'] >= POR),
        'major_iv_min': sum(1 for h in ma if h['iv_min'] >= POR),
        'major_bVI': sum(1 for h in ma if h['bVI'] >= POR),
        'major_V': sum(1 for h in ma if h['V_maj'] >= POR),
        'raznyh_akkordov_mediana': med([h['raznyh'] for h in H.values()]),
        'krug_est_pokrytie_25plus': sum(1 for h in H.values() if (h['krug_pokrytie'] or 0) >= 0.25),
        'krug_est_pokrytie_50plus': sum(1 for h in H.values() if (h['krug_pokrytie'] or 0) >= 0.5),
    }
    kc = collections.defaultdict(list)
    for h in H.values():
        if h['krug'] and (h['krug_pokrytie'] or 0) >= 0.15:
            kc[tuple(x.replace('7', '') for x in h['krug'])].append(h['trek'])
    out['garmoniya']['slovar_glavnyh_krugov'] = [{'krug': list(k), 'n': len(v), 'treki': v[:8]}
                                                for k, v in sorted(kc.items(), key=lambda x: -len(x[1]))[:20]]
    # частота пар и троек (без 7) по числу треков, где встречается ≥3 раз
    for L, imya in ((2, 'pary_akkordov'), (3, 'trojki_akkordov')):
        df = collections.Counter()
        for p in T:
            st = [x.replace('7', '') for x in (p.get('_stupeni') or [])]
            c = collections.Counter(tuple(st[i:i + L]) for i in range(len(st) - L + 1))
            for g, n in c.items():
                if n >= 3 and len(set(g)) == L: df[g] += 1
        out['garmoniya'][imya + '_top15'] = [['–'.join(g), n] for g, n in df.most_common(15)]
    out['garmoniya']['po_trekam'] = list(H.values())

    # ── 4. форма, темп, голос
    F = []
    for p in T:
        d = os.path.join(BAZA, p['_papka'])
        sl = os.path.join(d, 'sheetsage2', 'structure.lab'); intro = None; konec_pripev = None
        if os.path.exists(sl):
            seg = [l.split('\t') for l in open(sl).read().split('\n') if l.count('\t') >= 2]
            if seg:
                intro = float(seg[0][1]) if seg[0][2].strip() == 'intro' else 0.0
                k = 0
                for s in reversed(seg):
                    if s[2].strip() == 'chorus': k += 1
                    else: break
                konec_pripev = k
        vl = os.path.join(d, 'sheetsage2', 'melody_vocal.lab'); golos_ss = None
        if os.path.exists(vl):
            st = [l.split('\t') for l in open(vl).read().split('\n') if l.count('\t') >= 2]
            if st: golos_ss = float(st[0][0])
        mv = os.path.join(d, 'muscriptor', 'vokal_large.mid'); golos_mus = None
        if os.path.exists(mv):
            try:
                n, _ = noty_midi(mv)
                if n: golos_mus = n[0][0]
            except Exception: pass
        F.append({'trek': p['_nazvanie'], 'golos': p['est_golos'], 'dl': p['dlitelnost_s'], 'intro_s': intro,
                  'pripevov_v_konce': konec_pripev, 'golos_ss2_s': golos_ss, 'golos_mus_s': golos_mus,
                  'bpm': p['fa_bpm_setki'], 'felt': p['fa_bpm_felt'], 'kulm': p['fa_kulminaciya_dolya'],
                  'yadro': p['_yadro']})
    G_ = [f for f in F if f['golos']]
    def bins(x, gr):
        c = collections.Counter()
        for v in x:
            for lo, hi in gr:
                if lo <= v < hi: c['%d–%d' % (lo, hi)] += 1
        return dict(c)
    out['forma'] = {
        'bpm_beat_this_kvartili': kvart([f['bpm'] for f in F]),
        'bpm_felt_kvartili': kvart([f['felt'] for f in F]),
        'bpm_korziny': bins([f['bpm'] for f in F if f['bpm']], [(0, 80), (80, 100), (100, 115), (115, 125), (125, 140), (140, 250)]),
        'dlitelnost_kvartili': kvart([f['dl'] for f in F]),
        'intro_s_kvartili': kvart([f['intro_s'] for f in F if f['intro_s'] is not None]),
        'intro_net': sum(1 for f in F if f['intro_s'] == 0),
        'intro_n': sum(1 for f in F if f['intro_s'] is not None),
        'golos_vhod_ss2_s_kvartili_golosovye': kvart([f['golos_ss2_s'] for f in G_ if f['golos_ss2_s'] is not None]),
        'golos_vhod_ss2_n': sum(1 for f in G_ if f['golos_ss2_s'] is not None),
        'golos_vhod_mus_s_kvartili_golosovye': kvart([f['golos_mus_s'] for f in G_ if f['golos_mus_s'] is not None]),
        'golos_vhod_mus_n': sum(1 for f in G_ if f['golos_mus_s'] is not None),
        'golos_vhod_ss2_i_mus_v_5s': sum(1 for f in G_ if f['golos_ss2_s'] is not None and f['golos_mus_s'] is not None
                                         and abs(f['golos_ss2_s'] - f['golos_mus_s']) <= 5),
        'golos_vhod_oba_n': sum(1 for f in G_ if f['golos_ss2_s'] is not None and f['golos_mus_s'] is not None),
        'golos_vhod_dolya_treka_kvartili': kvart([f['golos_ss2_s'] / f['dl'] for f in G_ if f['golos_ss2_s'] is not None]),
        'golos_pozdnee_30s': [f['trek'] for f in G_ if (f['golos_ss2_s'] or 0) > 30 and (f['golos_mus_s'] or 0) > 30],
        'kulminaciya_kvartili': kvart([f['kulm'] for f in F]),
        'kulminaciya_vo_2j_polovine': sum(1 for f in F if (f['kulm'] or 0) >= 0.5),
        'pripev_3plus_v_konce': sum(1 for f in F if (f['pripevov_v_konce'] or 0) >= 3),
    }
    # голос
    V = [p for p in T if p['est_golos']]
    out['golos'] = {
        'est_golos': len(V), 'net_golosa': len(T) - len(V),
        'registr': dict(collections.Counter(p.get('voc_registr') for p in V)),
        'nota_mediany_midi_kvartili': kvart([round(12 * __import__('math').log2(p['voc_f0_mediana_Gc'] / 440) + 69, 1)
                                             for p in V if p.get('voc_f0_mediana_Gc')]),
        'ambitus_kvartili': kvart([p.get('voc_ambitus') for p in V]),
        'polifoniya_kvartili': kvart([p.get('voc_polifoniya') for p in V]),
        'vibrato_Gc_kvartili': kvart([p.get('voc_vibrato_Gc') for p in V]),
        'vibrato_Gc_razbros': [min(p['voc_vibrato_Gc'] for p in V if p.get('voc_vibrato_Gc')),
                               max(p['voc_vibrato_Gc'] for p in V if p.get('voc_vibrato_Gc'))],
        'st6_vocals_kvartili': kvart([p.get('st6_vocals') for p in V]),
        'ess_gender_kvartili': kvart([p.get('ess_gender') for p in V]),
        'pk_n': sum(1 for p in V if p.get('pk_разделимость') is not None),
        'pk_razdelimost_kvartili': kvart([p.get('pk_разделимость') for p in V]),
        'pk_pereklyuchenij_v_min_kvartili': kvart([p.get('pk_переключений_в_мин') for p in V]),
        'pk_P_smeny_kvartili': kvart([p.get('pk_P_смены') for p in V]),
        'pk_dlina_hoda_kvartili': kvart([p.get('pk_длина_хода_с') for p in V]),
        'pk_u_bezgolosyh': sum(1 for p in T if not p['est_golos'] and p.get('pk_разделимость') is not None),
        'odna_nota_povtorov_kvartili_golosovye': kvart([p['mel_dolya_povtorov'] for p in V]),
        'odna_nota_40plus_golosovye': sum(1 for p in V if p['mel_dolya_povtorov'] >= 0.4),
        'odna_nota_50plus_golosovye': sum(1 for p in V if p['mel_dolya_povtorov'] >= 0.5),
        'ps_dolya_2plus_kvartili': kvart([p.get('ps_доля_2плюс_%') for p in V]),
        'ps_dolya_3plus_kvartili': kvart([p.get('ps_доля_3плюс_%') for p in V]),
        'ps_dolya_3plus_nol': sum(1 for p in V if p.get('ps_доля_3плюс_%') == 0),
    }
    # слова (Gemini) — только где есть
    W = [p for p in T if p.get('gem_t0')]
    out['slova'] = {'n': len(W), 'po_trekam': [{'trek': p['_nazvanie'], 'yazyk': p['gem_t0'].get('yazyk'),
                                               'unik_t0': p['gem_t0'].get('dolya_unikalnyh'),
                                               'unik_t05': (p.get('gem_t0.5') or {}).get('dolya_unikalnyh'),
                                               'fraz': [p['gem_t0'].get('fraz'), (p.get('gem_t0.5') or {}).get('fraz')]}
                                              for p in W],
                    'unik_t0_kvartili': kvart([p['gem_t0'].get('dolya_unikalnyh') for p in W]),
                    'yazyki': dict(collections.Counter(p['gem_t0'].get('yazyk') for p in W))}

    # приборы, которые в пилоте были сломаны
    out['pribory_pilota'] = {
        'lg_povtor_bukvalnyj_kvartili': kvart([p.get('lg_повтор_буквальный') for p in T]),
        'lg_povtor_bukvalnyj_raznyh_znachenij': len({p.get('lg_повтор_буквальный') for p in T}),
        'lg_povtor_formy_kvartili': kvart([p.get('lg_повтор_формы') for p in T]),
    }

    # ── 5. по ядрам
    Y = collections.defaultdict(list)
    for p in T: Y[p['_yadro']].append(p)
    tab = []
    for y, ps in sorted(Y.items(), key=lambda x: -len(x[1])):
        ks = [p['_papka'] for p in ps]
        hh = [H[k] for k in ks if k in H]; mm = [h for h in hh if h['lad'] == 'minor']
        tab.append({'yadro': y, 'n': len(ps), 'golos': sum(1 for p in ps if p['est_golos']),
                    'minor': len(mm), 'minor_bVII': sum(1 for h in mm if h['bVII'] >= POR),
                    'minor_bVI': sum(1 for h in mm if h['bVI'] >= POR),
                    'minor_V_maj': sum(1 for h in mm if h['V_maj'] >= POR),
                    'krug_50plus': sum(1 for h in hh if (h['krug_pokrytie'] or 0) >= 0.5),
                    'bpm_med': med([p['fa_bpm_setki'] for p in ps]),
                    'povtorov_med': med([p['mel_dolya_povtorov'] for p in ps]),
                    'unik4_med': med([p['mel_unikalnost_4gramm'] for p in ps]),
                    'shag_med': med([D[k]['shag_1_2'] for k in ks if k in D]),
                    'opevanie_semya_3plus': sum(1 for k in ks if k in OP and OP[k]['semya_shagovyj_vozvrat'] >= 3),
                    'vocals_st6_med': med([p['st6_vocals'] for p in ps]),
                    'raznyh_akk_med': med([h['raznyh'] for h in hh]),
                    'treki': [p['_nazvanie'] for p in ps][:6]})
    out['po_yadram'] = tab
    out['po_klasteram_lyogkogo_sloya'] = dict(collections.Counter(p['_klaster'] for p in T))

    # ── 6. надёжность
    def ton_ess(p): return PC.get(p.get('fa_tonika') or ''), p.get('fa_lad')
    def ton_ss(p):
        s = p.get('ss_tonalnost') or ''; m = re.match(r'([A-G][#b]?):(\w+)', s)
        return (PC.get(m.group(1)), m.group(2)) if m else (None, None)
    kat = collections.Counter(); prim = collections.defaultdict(list)
    for p in T:
        (a, la), (b, lb) = ton_ess(p), ton_ss(p)
        if a is None or b is None: kat['нет данных'] += 1; continue
        if a == b and la == lb: k = 'совпало'
        elif a == b: k = 'параллельные (тот же тоник, другой лад)'
        elif la != lb and ((la == 'minor' and (a + 3) % 12 == b) or (la == 'major' and (a - 3) % 12 == b)): k = 'родственные (A minor ↔ C major)'
        elif (a - b) % 12 in (5, 7): k = 'квинта/кварта'
        else: k = 'другое'
        kat[k] += 1
        if k != 'совпало': prim[k].append('%s: Essentia %s %s / SS2 %s' % (p['_nazvanie'], p['fa_tonika'], p['fa_lad'], p['ss_tonalnost']))
    prof_soglas = 0; prof_n = 0
    for p in T:
        b, lb = ton_ss(p); pr = p.get('fa_profili_tonalnosti') or {}
        if b is None or not pr: continue
        prof_n += 1
        prof_soglas += sum(1 for v in pr.values() if isinstance(v, list) and PC.get(v[0]) == b and v[1] == lb) >= 3
    temp = collections.Counter()
    for p in T:
        a, f = p.get('fa_bpm_setki'), p.get('fa_bpm_felt')
        if not a or not f: temp['нет'] += 1; continue
        r_ = a / f
        if 0.93 <= r_ <= 1.07: temp['совпали ±7 %'] += 1
        elif 1.85 <= r_ <= 2.15 or 0.47 <= r_ <= 0.54: temp['вдвое'] += 1
        else: temp['другое'] += 1
    sv = []
    for p in T:
        d = j(os.path.join(BAZA, p['_papka'], 'sverka_not.json')) or {}
        pr = d.get('pary') or {}
        ss_mus = next((v['proc'] for k, v in pr.items() if k.startswith('sheetsage2 <путь> muscriptor')), None)
        ss_cr = next((v['proc'] for k, v in pr.items() if k.startswith('sheetsage2 <путь> crepe')), None)
        svid = d.get('svideteli') or {}
        sm = (svid.get('sheetsage2') or {}).get('mediana_midi')
        mm_ = next((v.get('mediana_midi') for k, v in svid.items() if k.startswith('muscriptor')), None)
        sv.append({'trek': p['_nazvanie'], 'ss_mus': ss_mus, 'ss_crepe': ss_cr, 'golos': p['est_golos'],
                   'mus_vid': next((k for k in svid if k.startswith('muscriptor')), None),
                   'mediana_ss_minus_mus': (sm - mm_) if sm is not None and mm_ is not None else None,
                   'yadro': p['_yadro'], 'klaster': p['_klaster']})
    out['nadezhnost'] = {
        'tonalnost_essentia_vs_ss2': dict(kat), 'tonalnost_primery': {k: v[:8] for k, v in prim.items()},
        'profili_3iz5_soglasny_s_ss2': [prof_soglas, prof_n],
        'temp_beat_this_vs_felt': dict(temp),
        'doverie_melodii': dict(collections.Counter(p['doverie_melodii'].split(':')[0] for p in T)),
        'soglasie_svidetelej_kvartili': kvart([p['soglasie_svidetelej_max_proc'] for p in T]),
        'ss2_vs_muscriptor_kvartili': kvart([s['ss_mus'] for s in sv]),
        'ss2_vs_muscriptor_golos_kvartili': kvart([s['ss_mus'] for s in sv if s['golos']]),
        'ss2_vs_muscriptor_bezgolos_kvartili': kvart([s['ss_mus'] for s in sv if not s['golos']]),
        'ss2_vs_crepe_kvartili': kvart([s['ss_crepe'] for s in sv]),
        'mediana_ss_minus_mus_polutonov_kvartili': kvart([s['mediana_ss_minus_mus'] for s in sv]),
        'oktavnyj_sdvig_ss_mus_10plus': sum(1 for s in sv if s['mediana_ss_minus_mus'] is not None and abs(s['mediana_ss_minus_mus']) >= 10),
        'ss_mus_po_klasteram_mediana': {k: [med([s['ss_mus'] for s in sv if s['klaster'] == k]), sum(1 for s in sv if s['klaster'] == k)]
                                        for k in {s['klaster'] for s in sv}},
        'hudshie_ss_mus': sorted([s for s in sv if s['ss_mus'] is not None], key=lambda s: s['ss_mus'])[:8],
        'luchshie_ss_mus': sorted([s for s in sv if s['ss_mus'] is not None], key=lambda s: -s['ss_mus'])[:8],
        'sheetsage2_status_oshibka': [p['_nazvanie'] for p in T
                                      if ((j(os.path.join(BAZA, p['_papka'], 'SVODKA.json')) or {}).get('shagi') or {}).get('sheetsage2') == 'oshibka'],
    }
    # ── 7–8. Flamingo по всем трекам и наметки островов
    out['flamingo'], R = flamingo_razbor(T, D, OP, H)
    fl_vse = all(len(R.get(p['_papka']) or {}) == 2 for p in T)
    DV = dvizhenie_treki(T)
    if NN != 130 and fl_vse and len(DV) >= 0.95 * len(T):
        # 11.11.2026: полные данные — каркас + Flamingo + движение; для сравнения — без движения
        out['ostrova_namyotki'] = ostrova(T, D, OP, H, R, DV=DV, k_ot=2, k_do=8)
        out['ostrova_bez_dvizheniya'] = ostrova(T, D, OP, H, R, k_ot=2, k_do=8)
        out['ostrova_k4'] = ostrova(T, D, OP, H, R, DV=DV, k_ot=4, k_do=4)   # подробный состав при k = 4
    else:
        out['ostrova_namyotki'] = ostrova(T, D, OP, H, R, bez_fl=not fl_vse)
    out['flamingo']['n_trekov_s_flamingo'] = sum(1 for p in T if len(R.get(p['_papka']) or {}) == 2)
    # ── 9. слова Gemini по всем трекам с голосом
    out['gemini'] = gemini_razbor(T, out['ostrova_namyotki'])
    # связь рефренности слов с мелодией (Спирмен)
    from scipy.stats import spearmanr
    Tn = {p['_nazvanie']: p for p in T}
    xs = [(r['dolya_povtornyh'], Tn[r['trek']]['mel_dolya_povtorov'], Tn[r['trek']]['mel_unikalnost_4gramm'])
          for r in out['gemini']['po_trekam'] if r.get('dolya_povtornyh') is not None and Tn[r['trek']].get('mel_dolya_povtorov') is not None]
    r1 = spearmanr([a for a, b, c in xs], [b for a, b, c in xs]); r2 = spearmanr([a for a, b, c in xs], [c for a, b, c in xs])
    out['gemini']['svyaz_s_melodiej'] = {'n': len(xs),
        'refren_slov_vs_povtory_not': [round(float(r1.statistic), 3), float(r1.pvalue)],
        'refren_slov_vs_unikalnost_hodov': [round(float(r2.statistic), 3), float(r2.pvalue)]}
    if NN != 130:
        out['sravnenie'] = sravnenie(T, D, OP, H, F, out, R)
    if DV:
        out['dvizhenie'] = dvizhenie_razbor(T, DV, out)
    if out.get('ostrova_bez_dvizheniya'):
        from sklearn.metrics import adjusted_rand_score
        star = j(os.path.join(BAZA, 'ANALIZ_130_dop.json')) or {}
        bukva = {48: 'Г', 42: 'Б', 22: 'В', 13: 'А'}
        stm = {t: bukva.get(g['n'], str(g['n'])) for g in (star.get('ostrova_namyotki') or {}).get('gruppy', []) for t in g['treki']}
        a_, b_ = out['ostrova_namyotki']['metki'], out['ostrova_bez_dvizheniya']['metki']
        ob = [t for t in a_ if t in b_]; o2 = [t for t in stm if t in b_]; o3 = [t for t in stm if t in a_]
        tab = collections.defaultdict(collections.Counter)
        for t in o3: tab[stm[t]][a_[t]] += 1
        out['ostrova_sravnenie'] = {'ari_s_dvizheniem_vs_bez': round(float(adjusted_rand_score([a_[t] for t in ob], [b_[t] for t in ob])), 3),
                                    'ari_bez_dvizheniya_vs_kontury130': round(float(adjusted_rand_score([stm[t] for t in o2], [b_[t] for t in o2])), 3),
                                    'ari_s_dvizheniem_vs_kontury130': round(float(adjusted_rand_score([stm[t] for t in o3], [a_[t] for t in o3])), 3),
                                    'n_obshchih_s_130': len(o3),
                                    'tablica_kontur130_x_ostrov': {k: dict(v) for k, v in sorted(tab.items())}}
        if out.get('ostrova_k4'):
            k4 = out['ostrova_k4']; m4 = k4['metki']
            nomer = {}
            for i, g in enumerate(k4['gruppy']):
                for t in g['treki']: nomer[t] = 'O%d' % (i + 1)
            o4 = [t for t in stm if t in nomer]
            tab4 = collections.defaultdict(collections.Counter)
            for t in o4: tab4[stm[t]][nomer[t]] += 1
            out['ostrova_sravnenie']['k4_ari_vs_kontury130'] = round(float(adjusted_rand_score([stm[t] for t in o4], [nomer[t] for t in o4])), 3)
            out['ostrova_sravnenie']['k4_tablica_kontur130_x_ostrov'] = {k: dict(v) for k, v in sorted(tab4.items())}
            ob4 = [t for t in nomer if t in a_]
            out['ostrova_sravnenie']['k4_vs_k2_tablica'] = {o_: dict(collections.Counter(a_[t] for t in ob4 if nomer[t] == o_)) for o_ in sorted(set(nomer.values()))}
    json.dump(out, open(os.path.join(BAZA, 'ANALIZ_%d_dop.json' % NN), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1, default=str)
    print('готово → baza/ANALIZ_%d_dop.json; мелодий:' % NN, len(IV), 'гармоний:', len(H))


# ───── 11. движение и арка: dvizhenie.py (11.11.2026), по смеси, окна 10 с ─────
TREBLO = {'ataki_garm': 4.27, 'pik': 0.76}      # понравившийся вариант эксперимента 08.11 (по сообщению координатора)
ACE = {'ataki_garm': 3.45, 'razmah': 2.9}       # скучный вариант

def dvizhenie_treki(T):
    import numpy as np
    out = {}
    for p in T:
        d = j(os.path.join(BAZA, p['_papka'], 'dvizhenie.json'))
        if not d or not d.get('smes'): continue
        sm = d['smes']; ar = sm.get('arka') or {}
        h = sm.get('ataki_garmonich_okna') or []; g = sm.get('gromkost_db_okna') or []
        if len(h) < 6 or len(g) < 6: continue
        hv = np.array(h[1:-1], dtype=float)   # без первого и последнего окна (вход и хвост)
        tri = np.array_split(hv, 3)
        sgl = np.convolve(np.pad(hv, 1, mode='edge'), np.ones(3) / 3, mode='valid')
        prof_a = [float(np.mean(c)) for c in np.array_split(np.array(h, dtype=float), 10)]
        ma = np.mean(prof_a) or 1
        gg = np.array(g, dtype=float); prof_g = [float(np.median(c)) for c in np.array_split(gg, 10)]
        out[p['_papka']] = {
            'ataki_garm': sm.get('ataki_v_s_garmonich'), 'ataki_vse': sm.get('ataki_v_s_vsego'),
            'razmah': ar.get('razmah_db_p90_p10'), 'start': ar.get('start_minus_seredina_db'), 'konec': ar.get('konec_minus_seredina_db'),
            'pik': ar.get('pik_dolya_dliny'), 'volny': ar.get('voln_vyshe_3db'),
            'udarnaya': sm.get('udarnaya_dolya'), 'niz': sm.get('niz_lt150_dolya'),
            'ozhivlenie': round(float(np.mean(np.concatenate(tri[1:])) - np.mean(tri[0])), 3),
            'ozhivlenie_t3_t1': round(float(np.mean(tri[2]) - np.mean(tri[0])), 3),
            'pik_atak': round((int(np.argmax(sgl)) + 1.5) / (len(hv) + 2), 2),
            'razbros_atak': round(float(np.std(hv)), 3),
            'profil_atak_10': [round(x / ma, 3) for x in prof_a],
            'profil_gromk_10': [round(x - max(prof_g), 2) for x in prof_g]}
    return out

def dvizhenie_razbor(T, DV, out):
    import numpy as np
    from scipy.stats import mannwhitneyu, spearmanr
    P = {p['_papka']: p for p in T}; nm = {k: P[k]['_nazvanie'] for k in P}
    pol = ('ataki_garm', 'ataki_vse', 'razmah', 'start', 'konec', 'pik', 'volny', 'udarnaya', 'niz', 'ozhivlenie',
           'ozhivlenie_t3_t1', 'pik_atak', 'razbros_atak')
    r = {'n': len(DV), 'raspredeleniya': {k: kvart([v[k] for v in DV.values()]) for k in pol}}
    A = np.array([v['profil_atak_10'] for v in DV.values()]); G = np.array([v['profil_gromk_10'] for v in DV.values()])
    r['profil_atak_10'] = {'mediana': [round(float(x), 3) for x in np.median(A, 0)],
                           'q1': [round(float(x), 3) for x in np.percentile(A, 25, 0)], 'q3': [round(float(x), 3) for x in np.percentile(A, 75, 0)]}
    r['profil_gromk_10'] = {'mediana': [round(float(x), 2) for x in np.median(G, 0)],
                            'q1': [round(float(x), 2) for x in np.percentile(G, 25, 0)], 'q3': [round(float(x), 2) for x in np.percentile(G, 75, 0)]}
    # «оживает к 2/3»: атак во второй и третьей трети больше, чем в первой, и пик атак во второй половине
    r['ozhivaet'] = {'ozhivlenie_bolshe_0_3': sum(1 for v in DV.values() if v['ozhivlenie'] > 0.3),
                     'pik_atak_vo_2j_polovine': sum(1 for v in DV.values() if v['pik_atak'] >= 0.5),
                     'oba': sum(1 for v in DV.values() if v['ozhivlenie'] > 0.3 and v['pik_atak'] >= 0.5),
                     'zatihaet_ozhivlenie_menshe_minus_0_3': sum(1 for v in DV.values() if v['ozhivlenie'] < -0.3),
                     'pik_gromk_0_6_0_85': sum(1 for v in DV.values() if 0.6 <= (v['pik'] or 0) <= 0.85), 'n': len(DV)}
    # ориентиры эксперимента: какой процентиль
    def perc(k, x): xs = [v[k] for v in DV.values() if v[k] is not None]; return round(100 * sum(1 for y in xs if y < x) / len(xs), 1)
    r['orientiry'] = {'treblo_ataki_garm_4_27_procentil': perc('ataki_garm', 4.27), 'treblo_pik_0_76_procentil': perc('pik', 0.76),
                      'ace_ataki_garm_3_45_procentil': perc('ataki_garm', 3.45), 'ace_razmah_2_9_procentil': perc('razmah', 2.9),
                      'ataki_garm_4_27_plus': sum(1 for v in DV.values() if (v['ataki_garm'] or 0) >= 4.27),
                      'ataki_garm_3_45_minus': sum(1 for v in DV.values() if (v['ataki_garm'] or 0) <= 3.45),
                      'razmah_2_9_minus': sum(1 for v in DV.values() if (v['razmah'] or 0) <= 2.9)}
    # примеры
    def top(k, rev=True, n=6): return [[nm[x], DV[x][k]] for x in sorted(DV, key=lambda x: (DV[x][k] if DV[x][k] is not None else -99), reverse=rev)[:n]]
    r['primery'] = {k: {'bolshe': top(k), 'menshe': top(k, False)} for k in ('ataki_garm', 'razmah', 'ozhivlenie', 'pik', 'udarnaya')}
    # половины SPISOK
    sp = [z['papka'] for z in (j(os.path.join(BAZA, 'SPISOK.json')) or [])]
    a_, b_ = [k for k in DV if k in sp[:130]], [k for k in DV if k in sp[130:NN]]
    r['poloviny'] = {}
    for k in pol + ('udarnaya',):
        xa = [DV[x][k] for x in a_ if DV[x][k] is not None]; xb = [DV[x][k] for x in b_ if DV[x][k] is not None]
        if xa and xb:
            r['poloviny'][k] = {'perv_130': [round(S.median(xa), 3), len(xa)], 'novye': [round(S.median(xb), 3), len(xb)],
                                'p': round(float(mannwhitneyu(xa, xb).pvalue), 4)}
    for nm_, ks_ in (('perv_130', a_), ('novye', b_)):
        r['poloviny']['profil_gromk_' + nm_] = [round(float(x), 2) for x in np.median(np.array([DV[x]['profil_gromk_10'] for x in ks_]), 0)]
        r['poloviny']['profil_atak_' + nm_] = [round(float(x), 3) for x in np.median(np.array([DV[x]['profil_atak_10'] for x in ks_]), 0)]
    # балл любимости (ball_pleylistov) и движение — Спирмен, только описание (закон №1)
    r['ball_spirmen'] = {}
    for k in ('ataki_garm', 'razmah', 'pik', 'ozhivlenie', 'volny'):
        xs = [(P[x]['_ball'], DV[x][k]) for x in DV if P[x].get('_ball') is not None and DV[x][k] is not None]
        rr = spearmanr([a for a, b in xs], [b for a, b in xs]); r['ball_spirmen'][k] = [round(float(rr.statistic), 3), round(float(rr.pvalue), 4), len(xs)]
    # по ядрам
    Y = collections.defaultdict(list)
    for k in DV: Y[P[k].get('_yadro')].append(k)
    r['po_yadram'] = {str(y): {'n': len(ks), **{f: med([DV[x][f] for x in ks]) for f in ('ataki_garm', 'razmah', 'pik', 'ozhivlenie', 'udarnaya')}}
                      for y, ks in sorted(Y.items(), key=lambda x: -len(x[1])) if len(ks) >= 7}
    # по островам
    for klyuch in ('ostrova_namyotki', 'ostrova_k4'):
        o = out.get(klyuch) or {}
        r['po_' + klyuch] = {}
        for i, g in enumerate(o.get('gruppy', [])):
            ks = [o['papki'][t] for t in g['treki'] if t in o.get('papki', {})]
            r['po_' + klyuch]['O%d_n%d' % (i + 1, g['n'])] = {f: med([DV[x][f] for x in ks if x in DV]) for f in ('ataki_garm', 'razmah', 'pik', 'ozhivlenie', 'udarnaya', 'volny', 'start', 'konec')}
            r['po_' + klyuch]['O%d_n%d' % (i + 1, g['n'])]['ball_med'] = med([P[x].get('_ball') for x in ks])
            r['po_' + klyuch]['O%d_n%d' % (i + 1, g['n'])]['perv_130'] = sum(1 for x in ks if x in sp[:130])
    # связь с каркасом
    GR = {x['trek']: x for x in (out.get('gemini') or {}).get('po_trekam', [])}
    sv = {}
    def mw(f, maska):
        xa = [DV[x][f] for x in DV if maska(x) is True and DV[x][f] is not None]
        xb = [DV[x][f] for x in DV if maska(x) is False and DV[x][f] is not None]
        if len(xa) >= 5 and len(xb) >= 5:
            return {'da': [round(S.median(xa), 3), len(xa)], 'net': [round(S.median(xb), 3), len(xb)], 'p': round(float(mannwhitneyu(xa, xb).pvalue), 4)}
    for f in ('ataki_garm', 'razmah', 'ozhivlenie', 'pik'):
        sv[f] = {'mantra': mw(f, lambda x: (GR[nm[x]]['mantr'] > 0) if nm[x] in GR and GR[nm[x]].get('strok') else None),
                 'minor_ss2': mw(f, lambda x: ('minor' in (P[x].get('ss_tonalnost') or ''))),
                 'golos': mw(f, lambda x: bool(P[x]['est_golos']))}
        xs = [(P[x].get('mel_dolya_povtorov'), DV[x][f]) for x in DV if P[x].get('mel_dolya_povtorov') is not None and DV[x][f] is not None]
        rr = spearmanr([a for a, b in xs], [b for a, b in xs]); sv[f]['povtory_not_spirmen'] = [round(float(rr.statistic), 3), round(float(rr.pvalue), 4), len(xs)]
        xs = [(GR[nm[x]]['dolya_povtornyh'], DV[x][f]) for x in DV if nm[x] in GR and GR[nm[x]].get('dolya_povtornyh') is not None and DV[x][f] is not None]
        rr = spearmanr([a for a, b in xs], [b for a, b in xs]); sv[f]['refren_slov_spirmen'] = [round(float(rr.statistic), 3), round(float(rr.pvalue), 4), len(xs)]
    r['svyaz_s_karkasom'] = sv
    # согласие с прежней аркой (arka_n.py, RMS 10 частей) — проверка прибора
    AR = (j(os.path.join(BAZA, 'ANALIZ_%d_arka.json' % NN)) or {}).get('treki', {})
    xs = [(AR[x]['pik_dolya'], DV[x]['pik']) for x in DV if x in AR and AR[x].get('pik_dolya') is not None and DV[x]['pik'] is not None]
    if xs:
        rr = spearmanr([a for a, b in xs], [b for a, b in xs]); r['soglasie_s_arka_n_pik'] = [round(float(rr.statistic), 3), len(xs)]
    xs = [(AR[x]['ataki_other_v_min'], DV[x]['ataki_garm']) for x in DV if x in AR and AR[x].get('ataki_other_v_min') and DV[x]['ataki_garm']]
    if xs:
        rr = spearmanr([a for a, b in xs], [b for a, b in xs]); r['soglasie_ataki_other_vs_garm'] = [round(float(rr.statistic), 3), len(xs)]
    return r


# ───── 10. сравнение «первые 130 / новые / все N» (10.11.2026) ─────
def panel(T, keys, D, OP, H, F, GR, ARKA):
    """Сводка ключевых паттернов по подмножеству треков (keys — папки). Значения с n."""
    P = [p for p in T if p['_papka'] in keys]; nm = {p['_papka']: p['_nazvanie'] for p in P}
    def dl(xs): xs = [x for x in xs if x is not None]; return [round(100 * sum(xs) / len(xs), 1), len(xs)] if xs else None
    def md(xs): xs = [x for x in xs if isinstance(x, (int, float))]; return [round(S.median(xs), 3), len(xs)] if xs else None
    d = [D[k] for k in keys if k in D]; op = [OP[k] for k in keys if k in OP]
    h = [H[k] for k in keys if k in H]; mi = [x for x in h if x['lad'] == 'minor']; ma = [x for x in h if x['lad'] == 'major']
    f = [x for x in F if x['trek'] in nm.values()]; fg = [x for x in f if x['golos']]
    V = [p for p in P if p['est_golos']]
    g = [GR[nm[k]] for k in keys if nm.get(k) in GR and GR[nm[k]].get('strok')]
    a = [ARKA[k] for k in keys if k in ARKA]
    out = {'n': len(P),
           'povtor_med': md([x['povtor'] for x in d]), 'shag_1_2_med': md([x['shag_1_2'] for x in d]),
           'skachok5_med': md([x['skachok_5plus'] for x in d]), 'vniz2_bolshe_vverh2': dl([x['vniz_2'] > x['vverh_2'] for x in d]),
           'opevanie_povoroty_ili_zerkalo': dl([o['povoroty'] + o['zerkalo_i_povoroty'] >= 1 for o in op]),
           'opevanie_semya_3plus': dl([o['semya_shagovyj_vozvrat'] >= 3 for o in op]),
           'minor': dl([x['lad'] == 'minor' for x in h]),
           'minor_essentia': dl([p.get('fa_lad') == 'minor' for p in P]),
           'minor_essentia_i_ss2': dl([p.get('fa_lad') == 'minor' and 'minor' in (p.get('ss_tonalnost') or '') for p in P]),
           'minor_bVII': dl([x['bVII'] >= 0.05 for x in mi]), 'minor_bVI': dl([x['bVI'] >= 0.05 for x in mi]),
           'minor_V_maj': dl([x['V_maj'] >= 0.05 for x in mi]),
           'minor_naturalnyj': dl([x['V_maj'] < 0.05 and (x['bVII'] >= 0.05 or x['bVI'] >= 0.05) for x in mi]),
           'minor_dorijskij_IV': dl([x['IV_maj'] >= 0.05 for x in mi]),
           'major_bVII': dl([x['bVII'] >= 0.05 for x in ma]), 'major_V': dl([x['V_maj'] >= 0.05 for x in ma]),
           'krug_25plus': dl([(x['krug_pokrytie'] or 0) >= 0.25 for x in h]),
           'raznyh_akkordov_med': md([x['raznyh'] for x in h]),
           'golos': dl([p['est_golos'] for p in P]),
           'soprano_sredi_golosa': dl([p.get('voc_registr') == 'сопрано/дискант' for p in V]),
           'vokal_stem_med': md([p.get('st6_vocals') for p in V]),
           'odna_nota_50plus_golos': dl([(p.get('mel_dolya_povtorov') or 0) >= 0.5 for p in V]),
           'bpm_med': md([x['bpm'] for x in f]), 'golos_vhod_ss2_med': md([x['golos_ss2_s'] for x in fg]),
           'kulm_med': md([x['kulm'] for x in f]), 'kulm_2ja_polovina': dl([(x['kulm'] or 0) >= 0.5 for x in f]),
           'dlitelnost_med': md([x['dl'] for x in f]),
           'gemini_n': len(g),
           'slova_tip_slova': dl([x['tip'] == 'слова' for x in g]), 'angl': dl([x['yazyk'] == 'английский' for x in g]),
           'mantra': dl([x['mantr'] > 0 for x in g]), 'back': dl([x['back_strok'] > 0 for x in g]),
           'refren_med': md([x['dolya_povtornyh'] for x in g]), 'strok_v_min_med': md([x['strok_v_min_golosa'] for x in g]),
           'noty_na_slog_med': md([x['noty_na_slog'] for x in g])}
    for ob in ('вода/море/плыть', 'свет/солнце/огонь', 'ночь/тьма/тень', 'любовь/сердце', 'время/вечность', 'полёт/воздух/ветер', 'сакральное'):
        out['obraz_' + ob] = dl([ob in (x.get('obrazy') or []) for x in g])
    for k_ in ('dinamika_dB', 'rost_dB', 'pik_dolya', 'kontrast_dB', 'tihij_start_dB', 'ataki_other_v_min', 'ataki_drums_v_min',
               'dynamic_complexity_dB', 'intro_allin1_s', 'segmentov_allin1', 'razdelov_raznyh_allin1'):
        out['arka_' + k_] = md([x.get(k_) for x in a])
    out['arka_rost_3dB_plus'] = dl([(x.get('rost_dB') or 0) >= 3 for x in a if x.get('rost_dB') is not None])
    return out

def sravnenie(T, D, OP, H, F, out, R):
    from scipy.stats import fisher_exact, mannwhitneyu
    from sklearn.metrics import adjusted_rand_score
    sp = [z['papka'] for z in (j(os.path.join(BAZA, 'SPISOK.json')) or [])]
    perv = set(sp[:130]); vse = {p['_papka'] for p in T}; nov = vse - perv
    # образы по строкам Gemini t0 (как в gemini_razbor) — на трек
    GR = {r['trek']: r for r in out['gemini']['po_trekam']}
    for p in T:
        r = GR.get(p['_nazvanie'])
        if not r: continue
        g = gem_chitat(os.path.join(BAZA, p['_papka'], 'gemini', 'out_t0.txt'))
        txt = ' '.join(x[2] for x in (g or {}).get('stroki', []))
        r['obrazy'] = [gr for gr, pat in OBRAZY.items() if re.search(r'\b(?:%s)\b' % pat, txt, re.I)]
    ARKA = (j(os.path.join(BAZA, 'ANALIZ_%d_arka.json' % NN)) or {}).get('treki', {})
    res = {'perv_130': panel(T, perv & vse, D, OP, H, F, GR, ARKA), 'novye': panel(T, nov, D, OP, H, F, GR, ARKA),
           'vse': panel(T, vse, D, OP, H, F, GR, ARKA)}
    # значимость разницы «первые 130» против «новые»: доли — Фишер, медианы — Манн–Уитни по трекам
    def ryad(keys, pole):
        nm = {p['_papka']: p for p in T}
        return pole(keys, nm)
    pv = {}
    a, b = res['perv_130'], res['novye']
    for k in a:
        x, y = a[k], b[k]
        if not (isinstance(x, list) and isinstance(y, list)) or x[1] < 5 or y[1] < 5: continue
        if k.endswith('_med') or k.startswith('arka_') and not k.endswith('plus'):
            continue  # медианы проверяем ниже по сырым рядам
        k1 = round(x[0] * x[1] / 100); k2 = round(y[0] * y[1] / 100)
        pv[k] = round(float(fisher_exact([[k1, x[1] - k1], [k2, y[1] - k2]])[1]), 4)
    # медианы: сырые ряды
    def ryady(keys):
        P = [p for p in T if p['_papka'] in keys]; nmk = {p['_nazvanie'] for p in P}
        A_ = (j(os.path.join(BAZA, 'ANALIZ_%d_arka.json' % NN)) or {}).get('treki', {})
        return {'povtor_med': [D[k]['povtor'] for k in keys if k in D], 'shag_1_2_med': [D[k]['shag_1_2'] for k in keys if k in D],
                'skachok5_med': [D[k]['skachok_5plus'] for k in keys if k in D],
                'raznyh_akkordov_med': [H[k]['raznyh'] for k in keys if k in H],
                'vokal_stem_med': [p.get('st6_vocals') for p in P if p['est_golos'] and p.get('st6_vocals') is not None],
                'bpm_med': [x['bpm'] for x in F if x['trek'] in nmk and x['bpm']],
                'golos_vhod_ss2_med': [x['golos_ss2_s'] for x in F if x['trek'] in nmk and x['golos'] and x['golos_ss2_s'] is not None],
                'kulm_med': [x['kulm'] for x in F if x['trek'] in nmk and x['kulm'] is not None],
                'dlitelnost_med': [x['dl'] for x in F if x['trek'] in nmk],
                'refren_med': [GR[n]['dolya_povtornyh'] for n in nmk if n in GR and GR[n].get('dolya_povtornyh') is not None],
                'strok_v_min_med': [GR[n]['strok_v_min_golosa'] for n in nmk if n in GR and GR[n].get('strok_v_min_golosa') is not None],
                **{'arka_' + k_: [A_[k][k_] for k in keys if k in A_ and A_[k].get(k_) is not None]
                   for k_ in ('dinamika_dB', 'rost_dB', 'pik_dolya', 'kontrast_dB', 'tihij_start_dB', 'ataki_other_v_min',
                              'ataki_drums_v_min', 'dynamic_complexity_dB', 'intro_allin1_s')}}
    ra, rb = ryady(perv & vse), ryady(nov)
    for k in ra:
        if len(ra[k]) >= 5 and len(rb[k]) >= 5:
            pv[k] = round(float(mannwhitneyu(ra[k], rb[k]).pvalue), 4)
    res['p_perv_vs_novye'] = pv
    # контуры: старые (130, с Flamingo) против новой кластеризации без Flamingo
    star = j(os.path.join(BAZA, 'ANALIZ_130_dop.json')) or {}
    bukva = {48: 'Г', 42: 'Б', 22: 'В', 13: 'А'}
    st_metki = {}
    for g in (star.get('ostrova_namyotki') or {}).get('gruppy', []):
        for t in g['treki']: st_metki[t] = bukva.get(g['n'], str(g['n']))
    nov_metki = out['ostrova_namyotki'].get('metki', {})
    obsh = [t for t in st_metki if t in nov_metki]
    ko = {}
    if obsh:
        ko['ari_260_na_obshchih_130'] = round(float(adjusted_rand_score([st_metki[t] for t in obsh], [nov_metki[t] for t in obsh])), 3)
        ko['n_obshchih'] = len(obsh)
        tab = collections.defaultdict(collections.Counter)
        for t in obsh: tab[st_metki[t]][nov_metki[t]] += 1
        ko['tablica_staryj_kontur_x_novaya_gruppa'] = {k: dict(v) for k, v in sorted(tab.items())}
        # та же кластеризация без Flamingo только на первых 130 — насколько контуры держались на Flamingo
        T130 = [p for p in T if p['_papka'] in perv]
        o130 = ostrova(T130, D, OP, H, R, bez_fl=True)
        m130 = o130.get('metki', {})
        ob2 = [t for t in st_metki if t in m130]
        ko['ari_bez_flamingo_na_130_vs_kontury'] = round(float(adjusted_rand_score([st_metki[t] for t in ob2], [m130[t] for t in ob2])), 3)
        ko['bez_flamingo_130_k'] = o130.get('vybran_k'); ko['bez_flamingo_130_razmery'] = [g['n'] for g in o130.get('gruppy', [])]
    res['kontury'] = ko
    return res


if __name__ == '__main__':
    main()
