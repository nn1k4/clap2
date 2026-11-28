#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ТОЧНАЯ ПАРТИТУРА ДЛЯ YuE2 / ACE MUSIC ПРЯМО ИЗ MusicXML — без расшифровки, растяжки и переквантования.

26.11.2026, Pie Jesu. Прежний путь (vedushchaya_liniya_mxl → секунды записи → sobrat_partituru) искажал партитуру:
весь трек загонялся в 4/4 (в оригинале 3/4 и 4/4 чередуются 12 раз), длительности растягивались под запись и заново
квантовались, аккорды обрезались до мажор/минор, а в строку пения попадали мужские ответы на октаву ниже — в YuE2
«партитура решает, кто поёт» (README yue2.cpp, SPEC_SECTIONS §1): строка ниже на октаву = мужской голос.

Здесь всё берётся из нот как есть:
  * строка пения: первая партия (солистка), где она поёт; в паузах — вторая (женщины). Третья (мужчины) в строку не
    идёт: их ответ — та же мелодия на октаву ниже, канон поверх женщин; его называет стиль, а не строка;
  * длительности — точно в 1/32, размер каждого такта — как в партитуре (inline [M:3/4], YuE2 это понимает);
  * темп — один Q: (основной темп партитуры); такты в медленном темпе (largamente) записаны вдвое длиннее, так что
    замедление сохраняется в самих нотах;
  * аккорды — из партий фортепиано (переложение оркестра), по долям, полными названиями из набора ACE;
  * слоги — из-под нот; нота-распев без слога = гласная предыдущего слога; лига = одна нота;
  * части: verse — поёт солистка, chorus — хор, intro/outro — без голоса.
Проверка: собранная партитура перечитывается (abc2midi) и сверяется нота-в-ноту со строкой из MusicXML.

    python3 mxl_v_abc.py partitura.mxl --vyhod DIR --partii Soprano,Women --akkordy "Piano Reduction" \
        --oktava 1 --tolko-pervaya-s-doli 167 --nazvanie "Pie Jesu"
--oktava 1: YuE2 поёт на октаву ниже записанного (docs/SCORE_RECIPES.md §3), поэтому для YuE2 строку пишем на октаву выше.
"""
import argparse, json, os, re, subprocess, sys
from fractions import Fraction as F

DLINY = [48, 32, 24, 16, 12, 8, 6, 4, 3, 2, 1]                       # разрешённые длины (единицы L:1/32)
KACHESTVA = {'': '', 'm': 'm', '7': '7', 'maj7': 'maj7', 'm7': 'm7', 'dim': 'dim', 'dim7': 'dim7', 'aug': 'aug',
             'm7b5': 'm7b5', 'sus2': 'sus2', 'sus4': 'sus4', '6': '6', 'm6': 'm6', '7sus4': '7sus4'}
HERE = os.path.dirname(os.path.abspath(__file__))
ABC2MIDI = 'abc2midi'


def razbit(n):
    """Длина в единицах → куски из разрешённых длин (для лиги)."""
    out = []
    for d in DLINY:
        while n >= d: out.append(d); n -= d
    return out


def nota_abc(midi, kluch_alt, takt=None):
    """MIDI → ABC с явным знаком у каждой ноты (у ACE знак действует на одну ноту; ключевые знаки — по K:).
    takt — состояние знаков в такте: по обычным правилам ABC (abc2midi, возможно YuE2) знак держится до конца такта,
    поэтому, если раньше в такте у этой буквы был другой знак, пишем явный — верно при обоих прочтениях."""
    imena = ['C', '^C', 'D', '_E', 'E', 'F', '^F', 'G', '^G', 'A', '_B', 'B']
    nm = imena[midi % 12]; step = nm[-1]; alt = {'^': 1, '_': -1}.get(nm[0], 0) if len(nm) > 1 else 0
    # предпочесть бемоли в бемольной тональности
    if kluch_alt < 0 and alt == 1:
        step = 'CDEFGAB'['CDEFGAB'.index(step) + 1]; alt = -1
    oct_ = midi // 12 - 1
    if step == 'C' and alt == -1: oct_ += 1                       # Cb принадлежит следующей октаве (в нашем наборе не бывает)
    po_kluchu = -1 if (kluch_alt < 0 and step in 'BEADGCF'[:-kluch_alt]) else (1 if kluch_alt > 0 and step in 'FCGDAEB'[:kluch_alt] else 0)
    klyuch_bukvy = (step, oct_)
    deystv = takt.get(klyuch_bukvy, po_kluchu) if takt is not None else po_kluchu
    # знак у КАЖДОЙ ноты, отличной от ключа (ACE и, вероятно, YuE2 читают знак на одну ноту), и бекар, если раньше
    # в такте у этой буквы был другой знак (обычное ABC держит знак до конца такта) — верно при обоих прочтениях
    if alt != po_kluchu: zn = {1: '^', -1: '_', 0: '='}[alt]
    elif deystv != alt: zn = '='
    else: zn = ''
    if takt is not None: takt[klyuch_bukvy] = alt
    if oct_ >= 5: s = step.lower() + "'" * (oct_ - 5)
    else: s = step + ',' * (4 - oct_)
    return zn + s


def akkord_imya(ch):
    import music21 as m
    try:
        fig = m.harmony.chordSymbolFigureFromChord(ch)
    except Exception:
        fig = ''
    mt = re.match(r'^([A-G][-#]?)(.*?)(/([A-G][-#]?))?$', fig or '')
    root = ch.root().name if ch.pitches else None
    if not root: return None
    kach = None
    if mt:
        q = mt.group(2).replace('M7', 'maj7').replace('o7', 'dim7').replace('o', 'dim').replace('ø7', 'm7b5').replace('+', 'aug')
        if q in KACHESTVA: kach = q; root = mt.group(1)
    if kach is None:
        kach = 'm' if ch.isMinorTriad() or (ch.third is not None and (ch.third.pitchClass - ch.root().pitchClass) % 12 == 3) else ''
    bas = ''
    if mt and mt.group(4) and kach in ('', 'm'):
        bas = '/' + mt.group(4).replace('-', 'b')
    return root.replace('-', 'b') + kach + bas


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('mxl'); ap.add_argument('--vyhod', required=True); ap.add_argument('--partii', required=True)
    ap.add_argument('--akkordy', default='Piano Reduction'); ap.add_argument('--oktava', type=int, default=1)
    ap.add_argument('--tolko-pervaya-s-doli', type=float, help='с этой доли (четверти партитуры) ведёт только первая партия')
    ap.add_argument('--porog', type=float, default=0.5, help='доли: нижняя партия со слогом перехватывает, если верхняя держит ноту дольше')
    ap.add_argument('--medlenno', type=float, default=45, help='такты с темпом ниже этого пишутся вдвое длиннее')
    ap.add_argument('--nazvanie', default='')
    ap.add_argument('--hvost', type=int, default=1, help='тактов тишины в конце (% outro): без них YuE2 не понимает, что песня кончилась, и поёт дальше своё')
    a = ap.parse_args()
    import music21 as m
    os.makedirs(a.vyhod, exist_ok=True)
    s = m.converter.parse(a.mxl)
    imena = [p.partName for p in s.parts]
    partii = a.partii.split(',')
    ks = s.parts[0].flatten().getElementsByClass('KeySignature')
    kluch_alt = ks[0].sharps if ks else 0
    kluch = m.key.KeySignature(kluch_alt).asKey('major').tonic.name.replace('-', 'b')
    mm = s.metronomeMarkBoundaries()
    osn_temp = max(mm, key=lambda x: x[1] - x[0])[2].getQuarterBPM()
    def temp_v(q):
        for b0, b1, mk in mm:
            if b0 <= q < b1: return mk.getQuarterBPM()
        return mm[-1][2].getQuarterBPM()
    # шкала τ: доли партитуры → доли при одном темпе (медленные куски вдвое длиннее)
    def tau(q):
        t = F(0); q = F(q).limit_denominator(96)
        for b0, b1, mk in mm:
            b0, b1 = F(b0).limit_denominator(96), F(b1).limit_denominator(96)
            k = 2 if mk.getQuarterBPM() < a.medlenno else 1
            if q >= b1: t += (b1 - b0) * k
            else: t += max(F(0), q - b0) * k; break
        return t
    # --- ноты партий (лиги склеены)
    noty = {}
    for p in partii:
        lst = []
        for n in s.parts[imena.index(p)].flatten().notes:
            if n.isChord: n = sorted(n.notes, key=lambda x: -x.pitch.midi)[0]
            o = F(n.getOffsetInHierarchy(s)).limit_denominator(96); d = F(n.quarterLength).limit_denominator(96)
            if n.tie is not None and n.tie.type in ('stop', 'continue') and lst and lst[-1][2] == n.pitch.midi:
                lst[-1][1] = o + d; continue
            lst.append([o, o + d, n.pitch.midi, (n.lyric or '').strip(), p])
        noty[p] = sorted(lst)
    # --- строка пения по приоритету партий
    vse = sorted([x for p in partii for x in noty[p]], key=lambda x: (x[0], partii.index(x[4])))
    lead = []
    for x in vse:
        o, e, h, sl, p = x
        if a.tolko_pervaya_s_doli is not None and o >= a.tolko_pervaya_s_doli and p != partii[0]: continue
        if lead and lead[-1][1] > o:
            pr = lead[-1]
            vyshe = partii.index(pr[4]) < partii.index(p)
            if pr[0] == o:
                if vyshe: continue                                # одновременно — верхняя партия
                lead.pop()
            elif vyshe and not (sl and o - pr[0] >= a.porog):     # верхняя держит недавно — нижняя ждёт
                if e - pr[1] >= F(1, 2) and not sl: x = [pr[1], e, h, sl, p]
                else: continue
            else:
                pr[1] = o                                         # перехват: верхняя держала долго, нижняя со слогом
        lead.append(list(x))
    lead = [x for x in lead if x[1] > x[0]]
    # слоги: распев — гласная предыдущего
    pred = None
    for x in lead:
        sl = re.sub(r"[^\w']", '', x[3])
        if sl: pred = sl; x.append(sl)
        else:
            g = [c for c in (pred or 'a').lower() if c in 'aeiouy']; x.append(g[-1] if g else 'a')
    # --- такты
    p0 = s.parts[0]
    takty = []
    for mr in p0.getElementsByClass('Measure'):
        o = F(mr.getOffsetInHierarchy(s)).limit_denominator(96); d = F(mr.barDuration.quarterLength).limit_denominator(96)
        if mr.paddingLeft: d -= F(mr.paddingLeft).limit_denominator(96)
        takty.append((o, o + d))
    # --- аккорды из фортепиано, по долям
    akk_doli = {}
    pr_ = [p for p in s.parts if p.partName == a.akkordy]
    if pr_:
        sc = m.stream.Score(); [sc.insert(0, p) for p in pr_]
        ch = sc.chordify().flatten().getElementsByClass('Chord')
        ves = {}
        for c in ch:
            o = F(c.offset).limit_denominator(96); d = F(c.quarterLength).limit_denominator(96)
            q = int(o)
            while q < o + d:
                ov = min(o + d, q + 1) - max(o, F(q))
                if ov > 0:
                    for pt in c.pitches: ves.setdefault(q, {})[pt.pitchClass] = ves.setdefault(q, {}).get(pt.pitchClass, 0) + float(ov)
                    bas = min(c.pitches, key=lambda x: x.midi)
                    ves[q].setdefault('bas', []).append((bas.midi, bas.name, float(ov)))
                q += 1
        for q, v in ves.items():
            pcs = [pc for pc, w in v.items() if pc != 'bas' and w >= 0.25]
            if not pcs: continue
            bas = min(v['bas'], key=lambda x: (x[0]))[1]
            c = m.chord.Chord([m.pitch.Pitch(pc) for pc in pcs])
            c.add(m.pitch.Pitch(bas + '2')) if bas else None
            akk_doli[q] = akkord_imya(c)
    # сглаживание: однодольный аккорд между двумя одинаковыми — убрать; повторы — склеить
    ks_ = sorted(akk_doli)
    for i in range(1, len(ks_) - 1):
        if akk_doli[ks_[i - 1]] == akk_doli[ks_[i + 1]] != akk_doli[ks_[i]]: akk_doli[ks_[i]] = akk_doli[ks_[i - 1]]
    smena = {}; pred_a = None
    for q in sorted(akk_doli):
        if akk_doli[q] and akk_doli[q] != pred_a: smena[q] = akk_doli[q]; pred_a = akk_doli[q]
    # --- сборка тактов в τ-единицах (1/32: четверть = 8)
    U = lambda q: tau(q) * 8
    vokal_takty = []; metki = []; tok_po_taktu = []; prov = []
    for (t0, t1) in takty:
        u0, u1 = U(t0), U(t1)
        dl = u1 - u0
        assert dl.denominator == 1, ('такт не в 1/32', t0)
        # точки разреза: начала/концы нот, смены аккордов, границы такта
        tochki = {u0, u1}
        sobyt = [x for x in lead if x[0] < t1 and x[1] > t0]
        for x in sobyt: tochki |= {max(u0, U(x[0])), min(u1, U(x[1]))}
        akk_v = {U(F(q)): nm for q, nm in smena.items() if t0 <= q < t1}
        tochki |= set(akk_v)
        tochki = sorted(tochki)
        kuski = []; toks = []; perv = None
        for i in range(len(tochki) - 1):
            ua, ub = tochki[i], tochki[i + 1]
            n = next((x for x in sobyt if U(x[0]) <= ua < U(x[1])), None)
            kuski.append([ua, ub, n])
        txt = ''; takt_zn = {}
        for i, (ua, ub, n) in enumerate(kuski):
            ln = ub - ua; assert ln.denominator == 1, ('длительность не в 1/32', t0, ua)
            ch_ = akk_v.get(ua)
            dal = i + 1 < len(kuski) and kuski[i + 1][2] is n and n is not None
            if n is None:
                body = ''.join('z%d' % d for d in razbit(int(ln)))
            else:
                nt = nota_abc(n[2] + 12 * a.oktava, kluch_alt, takt_zn)
                ch_parts = razbit(int(ln))
                body = '-'.join('%s%d' % (nt, d) for d in ch_parts) + ('-' if (dal or (ub == u1 and U(n[1]) > u1)) else '')
                nach = U(n[0]) == ua
                if nach:
                    toks.append(n[5]); prov.append((float(U(n[0])), n[2] + 12 * a.oktava))
                    if perv is None: perv = n[4]
            txt += ('"%s"' % ch_ if ch_ else '') + body
        num = int(dl) // 8 if int(dl) % 8 == 0 else int(dl) // 4
        den = 4 if int(dl) % 8 == 0 else 8
        vokal_takty.append(('[M:%d/%d]' % (num, den), txt)); tok_po_taktu.append(toks); metki.append(perv)
    # размер: inline только при смене
    pred_m = None
    for i, (mt_, txt) in enumerate(vokal_takty):
        vokal_takty[i] = (mt_ if mt_ != pred_m else '') + txt; pred_m = mt_
    pervyj_m = re.match(r'\[M:(\d+/\d+)\]', vokal_takty[0]).group(1)
    vokal_takty[0] = vokal_takty[0][len('[M:%s]' % pervyj_m):]
    # части
    imya_ch = lambda p: 'verse' if p == partii[0] else 'chorus'
    sek = []; tek = None; byl_golos = False
    for i, p in enumerate(metki):
        if p: tek = imya_ch(p); byl_golos = True
        lab = tek if byl_golos else 'intro'
        if i > 0 and not p and not tok_po_taktu[i] and all(not t for t in tok_po_taktu[i:]): lab = 'outro'
        if not sek or sek[-1][0] != lab: sek.append([lab, []])
        sek[-1][1].append(i)
    # хвост: такт(ы) тишины 4/4 на последнем аккорде — явный конец песни (26.11.2026: без них YuE2 допевал 35–160 с своего)
    if a.hvost > 0:
        posl_akk = smena[max(smena)] if smena else None
        for k_ in range(a.hvost):
            vokal_takty.append(('[M:4/4]' if k_ == 0 else '') + ('"%s"' % posl_akk if (k_ == 0 and posl_akk) else '') + 'z32')
            tok_po_taktu.append([]); metki.append(None)
        sek.append(['outro', list(range(len(vokal_takty) - a.hvost, len(vokal_takty)))])
    # ABC
    hdr = ['X:1', 'T:%s' % a.nazvanie, 'M:%s' % pervyj_m, 'L:1/32', 'Q:1/4=%d' % round(osn_temp),
           'V: Vocal clef=treble name="Vocal Melody" snm="Vocal"', 'V: Ins clef=treble name="Ins Melody" snm="Inst."', 'K:%s' % kluch]
    body = []; lyr = []
    for lab, idx in sek:
        body.append('% ' + lab)
        for j in range(0, len(idx), 4):
            grp = idx[j:j + 4]
            body += ['V: Vocal', '|'.join(vokal_takty[i] for i in grp) + '|', 'V: Ins', 'Z%d|' % len(grp)]
        lyr.append('[%s]' % lab.capitalize())
        toks = [t for i in idx for t in tok_po_taktu[i]]
        if toks: lyr.append(' '.join(toks))
        lyr.append('')
    abc = '\n'.join(hdr + body) + '\n'
    open(os.path.join(a.vyhod, 'score.abc'), 'w').write(abc)
    open(os.path.join(a.vyhod, 'lyrics.txt'), 'w').write('\n'.join(lyr))
    # проверка: перечитать и сверить нота-в-ноту
    mid = os.path.join(a.vyhod, 'score_proverka.mid'); bez = os.path.join(a.vyhod, 'score_proverka.abc')
    open(bez, 'w').write('\n'.join(l if re.match(r'^[A-Za-z]:', l) else re.sub(r'"[^"]*"', '', l) for l in abc.split('\n')))
    subprocess.run([ABC2MIDI, bez, '-o', mid], capture_output=True)
    import mido
    mf = mido.MidiFile(mid); on = []
    for tr in mf.tracks:
        t = 0
        for ev in tr:
            t += ev.time
            if ev.type == 'note_on' and ev.velocity > 0: on.append((t / mf.ticks_per_beat * 8, ev.note))
    on = sorted(set(on))
    if on and prov: sd = on[0][0] - prov[0][0]; on = [(x - sd, h) for x, h in on]     # abc2midi сдвигает начало на долю тика
    # у abc2midi голос Vocal — первая дорожка нот; сверяем только высоты и начала строки
    ok = len(on) == len(prov) and all(abs(x[0] - y[0]) < 0.01 and x[1] == y[1] for x, y in zip(on, prov))
    otch = {'not_v_stroke': len(prov), 'not_perechitano': len(on), 'sovpadenie': ok, 'temp': round(osn_temp),
            'taktov': len(takty), 'smen_akkorda': len(smena), 'chasti': [(l, len(i)) for l, i in sek],
            'po_partiyam': {p: sum(1 for x in lead if x[4] == p) for p in partii}}
    if not ok:
        rasx = [(x, y) for x, y in zip(on, prov) if not (abs(x[0] - y[0]) < 0.01 and x[1] == y[1])][:5]
        otch['pervye_rashozhdeniya'] = rasx
    # вторая сверка — по правилу ACE «знак действует на одну ноту» (свой разбор, без abc2midi)
    vys = []; tie = False
    base = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
    kl = {s_: (-1 if (kluch_alt < 0 and s_ in 'BEADGCF'[:-kluch_alt]) else (1 if kluch_alt > 0 and s_ in 'FCGDAEB'[:kluch_alt] else 0)) for s_ in base}
    vok = False
    for l in abc.split('\n'):
        if l.startswith('V: Vocal') and 'clef' not in l: vok = True; continue
        if l.startswith('V:') or l.startswith('%') or re.match(r'^[A-Za-z]:', l): vok = l.startswith('V: Vocal') and 'clef' not in l; continue
        if not vok: continue
        l = re.sub(r'"[^"]*"', '', re.sub(r'\[M:[^\]]*\]', '', l))
        for mt in re.finditer(r'([\^_=]*)([A-Ga-gz])([,\']*)(\d+)(-?)', l):
            zn, b, okt, _, tt = mt.groups()
            if b == 'z': tie = False; continue
            alt = {'^': 1, '_': -1, '=': 0}[zn] if zn else kl[b.upper()]
            o = 5 if b.islower() else 4
            o += okt.count("'") - okt.count(',')
            if not tie: vys.append(12 * (o + 1) + base[b.upper()] + alt)
            tie = tt == '-'
    otch['sovpadenie_po_pravilu_ace'] = vys == [h for _, h in prov]
    if not otch['sovpadenie_po_pravilu_ace']:
        otch['rashozhdeniya_ace'] = [(i, x, y) for i, (x, (_, y)) in enumerate(zip(vys, prov)) if x != y][:8]
    json.dump(otch, open(os.path.join(a.vyhod, 'PROVERKA.json'), 'w'), ensure_ascii=False, indent=1)
    print(json.dumps(otch, ensure_ascii=False))


if __name__ == '__main__':
    main()
