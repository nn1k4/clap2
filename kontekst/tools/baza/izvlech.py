# -*- coding: utf-8 -*-
"""Плоские признаки трека из всего, что намерил массовый проход, — для анализа базы.

Каждый признак несёт источник в имени (fa_ — full_analysis, ess_ — головы Essentia, mel_ — мелодия
по нотам, mus_ — MuScriptor, gem_ — Gemini, st_ — стемы, lg_ — melodicheskaya_logika, pk_ — перекличка,
ps_ — pianino_i_sloi, ss_ — SheetSage2). Отсутствие измерения — None, не ноль: ноль — это число.
"""
import collections, glob, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arbitr          # ремонт 13.11.2026: решения выносит большинство свидетелей, спор остаётся флагом

PC = {'C': 0, 'C#': 1, 'Db': 1, 'D': 2, 'D#': 3, 'Eb': 3, 'E': 4, 'F': 5, 'F#': 6, 'Gb': 6, 'G': 7,
      'G#': 8, 'Ab': 8, 'A': 9, 'A#': 10, 'Bb': 10, 'B': 11}


def j(p):
    try: return json.load(open(p, encoding='utf-8'))
    except Exception: return None

def g(o, *put):
    for k in put:
        if isinstance(o, dict) and k in o: o = o[k]
        elif isinstance(o, list) and isinstance(k, int) and -len(o) <= k < len(o): o = o[k]
        else: return None
    return o

def r(x, n=3):
    return round(x, n) if isinstance(x, (int, float)) else None


def noty_midi(p, bez_udarnyh=True):
    import mido
    m = mido.MidiFile(p); tempo = 500000; t = 0.0; on = {}; out = []; progs = collections.Counter()
    for msg in mido.merge_tracks(m.tracks):
        t += mido.tick2second(msg.time, m.ticks_per_beat, tempo)
        if msg.type == 'set_tempo': tempo = msg.tempo
        ch = getattr(msg, 'channel', None)
        if msg.type == 'program_change': progs[(ch, msg.program)] += 1
        if bez_udarnyh and ch == 9: continue
        if msg.type == 'note_on' and msg.velocity > 0: on[(ch, msg.note)] = t
        elif msg.type in ('note_off', 'note_on') and (ch, msg.note) in on:
            t0 = on.pop((ch, msg.note)); out.append((t0, t - t0, msg.note, ch))
    out.sort()
    return out, progs

def verhnij(noty, okno=0.05):
    out = []
    for t, d, n, ch in noty:
        if out and t - out[-1][0] < okno:
            if n > out[-1][2]: out[-1] = (out[-1][0], d, n)
        else: out.append((t, d, n))
    return out


def melodiya(noty, tonika=None):
    """Мелодический портрет одной линии (список (t, dur, midi))."""
    if len(noty) < 8: return {}
    h = [n for _, _, n in noty]; iv = [b - a for a, b in zip(h, h[1:])]
    dl = noty[-1][0] - noty[0][0] or 1
    abs_iv = [abs(x) for x in iv]
    smeny = sum(1 for a, b in zip(iv, iv[1:]) if a * b < 0)
    # повторяемость: доля уникальных 4-грамм интервалов (1.0 — ничего не повторяется)
    gr = [tuple(iv[i:i + 4]) for i in range(len(iv) - 3)]
    uniq4 = len(set(gr)) / len(gr) if gr else None
    gist = collections.Counter(max(-12, min(12, x)) for x in iv)
    p = {
        'mel_not': len(h), 'mel_not_v_sek': r(len(h) / dl, 2),
        'mel_diapazon_polutonov': max(h) - min(h), 'mel_mediana_midi': sorted(h)[len(h) // 2],
        'mel_dolya_povtorov': r(sum(1 for x in iv if x == 0) / len(iv)),
        'mel_dolya_shagov': r(sum(1 for x in abs_iv if 1 <= x <= 2) / len(iv)),
        'mel_dolya_skachkov_5plus': r(sum(1 for x in abs_iv if x >= 5) / len(iv)),
        'mel_srednij_interval': r(sum(abs_iv) / len(iv), 2),
        'mel_vverh_dolya': r(sum(1 for x in iv if x > 0) / max(1, sum(1 for x in iv if x != 0))),
        'mel_smen_napravleniya_na_notu': r(smeny / len(iv)),
        'mel_unikalnost_4gramm': r(uniq4),
        'mel_gist_intervalov': {str(k): v for k, v in sorted(gist.items())},
        'mel_chastye_hody_4': [list(k) for k, _ in collections.Counter(gr).most_common(5)],
    }
    if tonika is not None:
        st = collections.Counter((n - tonika) % 12 for n in h)
        p['mel_stupeni_ot_toniki'] = {str(k): r(v / len(h)) for k, v in sorted(st.items())}
        p['mel_konec_na_stupeni'] = (h[-1] - tonika) % 12
    return p


def iz_sheetsage(d):
    ss = os.path.join(d, 'sheetsage2'); out = {}
    kl = os.path.join(ss, 'key.lab')
    if os.path.exists(kl):
        stroki = [l.split('\t') for l in open(kl).read().split('\n') if l.strip()]
        if stroki:
            dl = collections.Counter()
            for a, b, k in stroki: dl[k.strip()] += float(b) - float(a)
            out['ss_tonalnost'] = dl.most_common(1)[0][0]
            out['ss_smen_tonalnosti'] = len(stroki) - 1
    cl = os.path.join(ss, 'chord.lab')
    if os.path.exists(cl):
        ak = [l.split('\t')[2].strip() for l in open(cl).read().split('\n') if l.count('\t') >= 2]
        ak = [a for a in ak if a and a != 'N']
        szh = [a for i, a in enumerate(ak) if i == 0 or a != ak[i - 1]]
        out['ss_akkordov'] = len(szh); out['ss_akkordov_raznyh'] = len(set(szh))
        out['ss_oboroty_3'] = [list(k) for k, _ in collections.Counter(
            tuple(szh[i:i + 3]) for i in range(len(szh) - 2)).most_common(5)]
        out['ss_posledovatelnost'] = szh[:200]
    return out


def tonika_iz(s):
    if not s: return None
    m = re.match(r'([A-G][#b]?)', s)
    return PC.get(m.group(1)) if m else None


def iz_gemini(d):
    fs = sorted(glob.glob(os.path.join(d, 'gemini', 'out_t*.txt')))
    if not fs: return {}
    out = {}
    for f in fs[:1] + fs[1:]:
        tag = os.path.basename(f)[4:-4]
        txt = open(f, encoding='utf-8').read()
        tip = re.search(r'ТИП:\s*(.+)', txt); yaz = re.search(r'ЯЗЫК:\s*(.+)', txt)
        lead = [re.sub(r'^\[[^\]]*\]\s*LEAD:\s*', '', l).strip() for l in txt.splitlines() if 'LEAD' in l.upper()]
        norm = [re.sub(r'[^\w\s]', '', l.lower()).strip() for l in lead if l]
        slogi = sum(len(re.findall(r'[aeiouyаеёиоуыэюяāēīū]+', l)) for l in norm)
        out['gem_%s' % tag] = {'tip': tip.group(1).strip() if tip else None,
                               'yazyk': yaz.group(1).strip() if yaz else None,
                               'fraz': len(norm), 'fraz_unikalnyh': len(set(norm)),
                               'dolya_unikalnyh': r(len(set(norm)) / len(norm)) if norm else None,
                               'slogov_primerno': slogi}
    return out


def ploskie(o, pref, isklyuchit=('файл',)):
    out = {}
    if isinstance(o, list): o = o[0] if o else {}
    if isinstance(o, dict) and len(o) == 1 and isinstance(next(iter(o.values())), dict):
        o = next(iter(o.values()))
    for k, v in (o or {}).items():
        if k in isklyuchit: continue
        if isinstance(v, (int, float)) and not isinstance(v, bool): out[pref + k] = r(v)
    return out


def priznaki(d):
    P = {}
    ist = j(os.path.join(d, 'istochnik.json')) or {}
    P['rank'] = ist.get('rank'); P['dlitelnost_s'] = ist.get('dlitelnost_s')

    fa = j(os.path.join(d, 'full_analysis.json'))
    if fa:
        a = next(iter(fa.values()))
        sl = g(a, 'librosa_слух_живость_брак_математика', 'слух') or {}
        zh = g(a, 'librosa_слух_живость_брак_математика', 'живость_весь_трек') or {}
        mt = g(a, 'librosa_слух_живость_брак_математика', 'математика') or {}
        e = g(a, 'головы_essentia') or {}
        tk = g(a, 'темп_и_krumhansl') or {}
        t5 = g(a, 'тональность_5_профилей') or {}
        vs = next(iter((g(a, 'вокал_стем') or {}).values()), {}) if isinstance(g(a, 'вокал_стем'), dict) else {}
        al = g(a, 'структура_allin1') or {}
        P.update({
            'fa_bpm_setki': g(a, 'метр_beat_this', 'bpm_сетки'), 'fa_dolej_v_takte': g(a, 'метр_beat_this', 'долей_в_такте'),
            'fa_bpm_felt': g(tk, 'темп', 'felt'),
            'fa_tonika': g(e, 'лад', 'тоника'), 'fa_lad': g(e, 'лад', 'лад'), 'fa_lad_uverennost': g(e, 'лад', 'уверенность'),
            'fa_profili_tonalnosti': {k: (g(v, 'тоника'), g(v, 'лад')) if isinstance(v, dict) else v
                                      for k, v in (g(t5, 'профили') or {}).items()},
            'fa_akkordov_raznyh': g(t5, 'аккорды_разных'), 'fa_akkordy_uverennost': g(t5, 'аккорды_уверенность'),
            'fa_akkordy_top': list((g(t5, 'аккорды_по_времени_с') or {}).items())[:6],
            'fa_dissonans': g(t5, 'dsp_essentia', 'диссонанс_медиана'),
            'fa_dinamika_dB': g(t5, 'dsp_essentia', 'dynamic_complexity_dB'),
            'fa_gromkost_dB': g(t5, 'dsp_essentia', 'громкость_dB'),
            'fa_stroj_Gc': g(tk, 'строй', 'A_Гц'),
            'fa_garm_temp': sl.get('harm_rate'), 'fa_tema': sl.get('theme'), 'fa_ambitus': sl.get('amb'),
            'fa_skachok': sl.get('leap'),     # fa_vibrato_* (по смеси, пусто у всех) убраны 13.11.2026
            'fa_golos_dolya': sl.get('voiced'), 'fa_kulminaciya_dolya': sl.get('peak_at'), 'fa_plotnost': sl.get('dense'),
            'fa_crest_dB': zh.get('crest_dB'), 'fa_dyn_dB': zh.get('dyn_dB'), 'fa_HF_proc': zh.get('HF_проц'),
            'fa_dzhitter_proc': zh.get('джиттер_проц'),
            'fa_koncentraciya_vysot': mt.get('pitch_concentration_12'), 'fa_metr_neodnorodnost': mt.get('metric_discrepancy'),
            'fa_zvuchit_proc': g(tk, 'ось1_звучание', 'звучит_проц'),
            'fa_segmentov': len(al.get('segments') or []) or None,
            'fa_forma': [s.get('label') for s in (al.get('segments') or [])],
            'fa_maest_top': list((g(a, 'жанр_maest') or {}).items())[:3],
            'voc_f0_mediana_Gc': vs.get('f0_медиана_Гц'), 'voc_nota_mediany': vs.get('нота_медианы'),
            'voc_ambitus': vs.get('амбитус_полутонов'), 'voc_registr': vs.get('регистр'),
            # вибрато — только v2 (по выдержанным нотам); старое число (3.0-3.4 Гц у всех) не берём
            'voc_vibrato_Gc': vs.get('вибрато_Гц') if vs.get('вибрато_метод') == 'v2_ноты' else None,
            'voc_vibrato_glubina': vs.get('вибрато_глубина_полутонов') if vs.get('вибрато_метод') == 'v2_ноты' else None,
            'voc_vibrato_dolya_not': vs.get('вибрато_доля_нот'),
            'voc_polifoniya': vs.get('полифония_голосов'),
        })
        for k in ('voice_instrumental', 'gender', 'danceability', 'mood_happy', 'mood_sad', 'mood_relaxed',
                  'mood_aggressive', 'mood_electronic', 'mood_party', 'mood_acoustic'):
            v = e.get(k)
            if isinstance(v, dict):
                poz = {'voice_instrumental': 'voice', 'gender': 'female', 'danceability': 'danceable'}.get(k, k.split('_')[-1])
                P['ess_' + k] = v.get(poz)
        P['ess_approachability'] = e.get('approachability'); P['ess_engagement'] = e.get('engagement')
        P['ess_zhanr_top'] = list((e.get('genre_discogs400') or {}).items())[:3]
        P['ess_instrumenty'] = list((e.get('mtg_jamendo_instrument') or {}).items())[:4]

    st = j(os.path.join(d, 'stemy.json'))
    if st:
        for k, v in (st.get('htdemucs_6s') or {}).items():
            P['st6_' + k.replace('.wav', '')] = v.get('dolya_energii_proc')
        P['st_vokal_uvr'] = g(st, '_golos', 'dolya_vokala_uvr_proc')
        # 13.11.2026: голос есть/нет — голосование четырёх судей (arbitr.golos), а не порог UVR 5 %.
        # Прежний ответ одного UVR сохранён рядом: est_golos_uvr_staroe.
        gl = arbitr.golos(d, next(iter(fa.values())) if fa else {})
        P['est_golos_uvr_staroe'] = g(st, '_golos', 'est_golos'); P['est_golos'] = gl['est_golos']
        P['golos_za'] = gl['za']; P['golos_sudej'] = gl['sudej']; P['golos_sporno'] = gl['sporno']
        P['golos_sudi'] = gl['sudi']

    P.update(ploskie(j(os.path.join(d, 'melodicheskaya_logika.json')), 'lg_'))
    P.update(ploskie(j(os.path.join(d, 'pereklichka.json')), 'pk_'))
    P.update(ploskie(j(os.path.join(d, 'pianino_i_sloi.json')), 'ps_'))
    # 13.11.2026: две энтропии хромы упёрты в потолок log2(12) = 3.585 (p10–p90 3.50…3.58) — не несут ничего
    P.pop('lg_энтропия_хромы', None); P.pop('ps_энтропия_хромы_вокала', None)

    # 04.11.2026: слоёность — только basic-pitch (pianino_i_sloi, метод_слоёв). Старое Klapuri (всегда ≈2) не берём.
    _ps = j(os.path.join(d, 'pianino_i_sloi.json'))
    _ps = (_ps[0] if isinstance(_ps, list) and _ps else _ps) or {}
    if isinstance(_ps, dict) and len(_ps) == 1 and isinstance(next(iter(_ps.values())), dict): _ps = next(iter(_ps.values()))
    if _ps.get('метод_слоёв') != 'basic-pitch':
        P['ps_многоголосие'] = None; P['ps_доля_3плюс_%'] = None

    # 04.11.2026: без голоса (stemy.json → est_golos=false) признаки голоса — мусор с просочившегося
    # инструмента (Alla Figaro: «вокала 100 %», «сопрано B4», gender 0.35). Не измерено = None.
    # Ревью 13.11.2026: драйверу лишний прогон дешевле пропущенного голоса, а признакам — нет. Чистка признаков
    # голоса — по строгому правилу: хотя бы один стем-судья (UVR ≥ 5 % или vocals htdemucs_6s ≥ 8 %) «за».
    # Голос только по Essentia и Flamingo (0456 Digitalism: UVR 0.78 %) признаков голоса не даёт.
    _sd = P.get('golos_sudi') or {}
    P['golos_po_stemam'] = bool(_sd.get('uvr') or _sd.get('htdemucs_6s')) if _sd else P.get('est_golos')
    if P.get('golos_po_stemam') is False:
        for k in list(P):
            if k.startswith(('voc_', 'pk_')) or k in ('ess_gender', 'ps_piano_к_вокалу_дБ',
                                                      'ps_многоголосие', 'ps_доля_2плюс_%', 'ps_доля_3плюс_%'):
                P[k] = None
        P['golos_priznaki'] = 'нет голоса — признаки голоса не считаются'

    ss = iz_sheetsage(d); P.update({k: v for k, v in ss.items() if k != 'ss_posledovatelnost'})
    # ── арбитраж 13.11.2026: темп по уровням счёта, тональность/лад и размер большинством свидетелей ──
    A = fa and next(iter(fa.values())) or {}
    tp = arbitr.temp(d, A); tn = arbitr.tonalnost(d, A); rz = arbitr.razmer(d, A)
    P.update({'temp_setka_bpm': tp['setka_bpm'], 'temp_setka_utochn_bpm': tp['setka_utochnyonnaya_bpm'],
              'temp_oshch_bpm': tp['oshchushchaemyj_bpm'], 'temp_puls_v_min': tp['puls_v_minutu'],
              'temp_kratnost_setka_oshch': tp['kratnost_setka_k_oshch'], 'temp_kratnost_setka_puls': tp['kratnost_setka_k_pulsu'],
              'temp_urovnej': tp['urovnej_raznyh'], 'temp_nekratno': tp['nekratno'],
              'temp_rovnost': tp.get('rovnost'), 'temp_plyvet': tp.get('temp_plyvet'),
              'temp_pereskokov_urovnya': tp.get('pereskokov_urovnya'),
              'temp_razbros_posle_privedeniya_proc': tp.get('razbros_posle_privedeniya_proc'),
              'temp_spor_mashinnyh': tp['spor_mashinnyh'],
              'ton_bolshinstvo': tn.get('tonalnost'), 'ton_tonika': tn.get('tonika'), 'ton_lad': tn.get('lad'),
              'ton_za': tn.get('za'), 'ton_sudej': tn.get('sudej'), 'ton_spor': tn.get('spor'),
              'ton_net_bolshinstva': tn.get('net_bolshinstva'), 'ton_vid_spora': tn.get('vid_spora'),
              'ton_lad_sporen': tn.get('lad_sporen'), 'ton_golosa': tn.get('golosa'),
              'razmer': rz.get('razmer'), 'razmer_tryohdolnyj': rz.get('tryohdolnyj'), 'razmer_spor': rz.get('spor'),
              'razmer_spor_chislitelya': rz.get('spor_chislitelya'), 'razmer_golosa': rz.get('golosa')})
    P['flam_odin_svidetel'] = arbitr.flamingo_odin_svidetel(arbitr.flamingo_teksty(d))
    if P['flam_odin_svidetel'] and P.get('golos_po_stemam') is False: P['flam_odin_svidetel']['pol'] = None
    # Ревью 13.11.2026: ступени мелодии — от тоники SheetSage2, как ступени аккордов в analiz_bazy.py и ключ
    # chernovik_abc (KALIBROVKA_260); тоника большинства — отдельным полем ton_*, смысл mel_stupeni не меняется.
    ton = tonika_iz(ss.get('ss_tonalnost')) if ss.get('ss_tonalnost') else PC.get(P.get('fa_tonika') or '')

    # мелодия: найденная партитура > SheetSage2 > crepe
    # мелодия из партитуры — только если запись её подтвердила (sverka_not); иначе это другая версия
    istoch = None
    pd = (j(os.path.join(d, 'sverka_not.json')) or {}).get('partitura_dlya_melodii')
    if pd and os.path.exists(os.path.join(d, 'partitura', pd)):
        istoch = ('partitura/' + pd, os.path.join(d, 'partitura', pd))
    if not istoch:
        for f in ('melody_vocal.mid', 'melody.mid'):
            p = os.path.join(d, 'sheetsage2', f)
            if os.path.exists(p):
                n, _ = noty_midi(p)
                if len(n) >= 8: istoch = ('sheetsage2/' + f, p); break
    if not istoch and os.path.exists(os.path.join(d, 'crepe', 'melodiya.mid')):
        istoch = ('crepe', os.path.join(d, 'crepe', 'melodiya.mid'))
    if istoch:
        n, _ = noty_midi(istoch[1])
        P['mel_istochnik'] = istoch[0]; P.update(melodiya(verhnij(n), ton))
        # 13.11.2026: столбцы mel_* смешивали найденные партитуры (55) и расшифровки (205), а SheetSage2
        # стоит на октаву выше голоса. Тип источника — отдельным полем; высота SheetSage2 приводится к
        # медиане свидетелей по голосу (crepe, MuScriptor по вокалу), сырое значение сохраняется.
        P['mel_tip_istochnika'] = 'partitura' if istoch[0].startswith('partitura/') else \
            'rasshifrovka_sheetsage2' if istoch[0].startswith('sheetsage2/') else 'rasshifrovka_crepe'
        # ревью 13.11.2026: калибровка +12 сделана для ВОКАЛЬНОЙ мелодии SheetSage2; инструментальную (melody.mid)
        # к голосу не тянуть. Сдвиг больше октавы — не поправлять, а помечать (P['mel_oktava_somnitelno']).
        if istoch[0] == 'sheetsage2/melody_vocal.mid' and P.get('mel_mediana_midi') is not None:
            _sv = (j(os.path.join(d, 'sverka_not.json')) or {}).get('svideteli') or {}
            _pop = arbitr.popravka_oktavy(P['mel_mediana_midi'], [(_sv.get(k) or {}).get('mediana_midi')
                                                                 for k in ('crepe', 'muscriptor_vokal_verh')])
            P['mel_mediana_midi_syraya'] = P['mel_mediana_midi']; P['mel_oktava_popravka'] = _pop
            if _pop and abs(_pop) > 12: P['mel_oktava_somnitelno'] = _pop; P['mel_oktava_popravka'] = None
            elif _pop: P['mel_mediana_midi'] += _pop

    ms = os.path.join(d, 'muscriptor', 'smes_large.mid')
    if os.path.exists(ms):
        n, progs = noty_midi(ms, bez_udarnyh=False)
        hh = [x[2] for x in n if x[3] != 9]
        P['mus_not'] = len(n); P['mus_udarnyh'] = sum(1 for x in n if x[3] == 9)
        P['mus_kanalov'] = len({x[3] for x in n})
        P['mus_programmy'] = sorted({p for (_, p) in progs})
        if hh: P['mus_diapazon'] = [min(hh), max(hh)]
        if n:
            import numpy as np
            t = np.array([x[0] for x in n]); dd = np.array([x[1] for x in n])
            setka = np.arange(0, t.max() + dd.max(), 0.1)
            zvuchit = [int(((t <= s) & (t + dd > s)).sum()) for s in setka[::5]]
            P['mus_mnogogolosie_srednee'] = r(float(np.mean([z for z in zvuchit if z])) if any(zvuchit) else 0, 2)

    sv = j(os.path.join(d, 'sverka_not.json'))
    if sv:
        P['doverie_melodii'] = sv.get('doverie')
        # 13.11.2026: прежний максимум по всем парам давал 100.0 у 61 трека — дорожки одного найденного MIDI
        # совпадали сами с собой. Теперь пары «партитура <путь> партитура» в согласие не входят.
        sg = arbitr.soglasie_not(sv.get('pary'))
        _zv = [x for x in (sg['zvuk_max_proc'], sg['zvuk_s_partituroj_max_proc']) if x is not None]
        P['soglasie_svidetelej_max_proc'] = max(_zv) if _zv else None
        P['soglasie_zvuk_max_proc'] = sg['zvuk_max_proc']
        P['soglasie_zvuk_partitura_max_proc'] = sg['zvuk_s_partituroj_max_proc']
        P['soglasie_partitur_mezhdu_soboj_max_proc'] = sg['partitury_mezhdu_soboj_max_proc']

    P.update(iz_gemini(d))
    fl = sorted(glob.glob(os.path.join(d, 'flamingo', 'standart_*_flamingo*.json')))
    P['flamingo_modelej'] = sum(1 for f in fl if 'trek' in (j(f) or {}))
    P['flamingo_voprosy'] = os.path.exists(os.path.join(d, 'flamingo', 'voprosy.json'))
    return P
