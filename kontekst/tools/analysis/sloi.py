#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""СЛОИ ВО ВРЕМЕНИ: кривая громкости каждого стема и события «слой вошёл / слой ушёл».
Ремонт конвейера 13.11.2026 (REMONT_KONVEYERA.md, шаг 0 п. 2, сбой №5).

Зачем: до ремонта стемы стирались раньше, чем по ним считалась хоть одна кривая, — у 259 из 260 треков
не было ответа на вопрос «что вступает и когда». А именно движение ткани Laimis называет причиной «зашло».

    python3 sloi.py <папка стемов htdemucs_6s> --out <sloi.json> [--uvr <вокал UVR.wav>]

Окно 1 с. Слой «звучит» в окне, если (а) его уровень выше −50 дБFS, (б) не ниже пика этого же стема
минус 30 дБ и (в) он даёт не меньше 3 % энергии всех стемов в этом окне — так отсекаются утечки
разделителя. Провалы короче 3 с заполняются (вдох — не уход), отрезки короче 3 с выбрасываются.

ОСТОРОЖНО: стем — корзина, а не инструмент (контрабас Largo лежит в `other`, тянущийся голос уходит в
`bass`/`guitar`). События говорят «в корзине X появился звук», а что это за инструмент — решает ухо.
Метки времени ставит этот прибор, а не языковая модель.
"""
import argparse, json, os, time
import numpy as np

OKNO = 1.0; MIN_DL = 3.0; POROG_ABS = -50.0; POROG_OT_PIKA = 30.0; POROG_DOLI = 0.03
IMENA = ('vocals', 'drums', 'bass', 'guitar', 'piano', 'other')


def energiya_okon(put, okno=OKNO):
    import soundfile as sf
    x, sr = sf.read(put, dtype='float32', always_2d=True); m = x.mean(1)
    n = int(okno * sr); k = max(1, int(np.ceil(len(m) / n)))
    m = np.pad(m, (0, k * n - len(m)))
    return (m.reshape(k, n) ** 2).mean(1), len(x) / sr


def otrezki(aktiv, okno=OKNO, min_dl=MIN_DL):
    a = np.array(aktiv, dtype=bool); n = len(a); k = int(round(min_dl / okno))
    def kuski(mask):
        out = []; i = 0
        while i < n:
            if mask[i]:
                j0 = i
                while i < n and mask[i]: i += 1
                out.append((j0, i))
            else: i += 1
        return out
    for s, e in kuski(~a):                       # заполнить короткие провалы (не у краёв записи)
        if e - s < k and s > 0 and e < n: a[s:e] = True
    return [[round(s * okno, 1), round(e * okno, 1)] for s, e in kuski(a) if e - s >= k]


def provaly(put, n):
    """Отрывисто или плавно поёт голос (21.11.2026; ухо Laimis: Divano — «стаккато в унисон» против «полёта»).
    Огибающая голоса по 20 мс; провал — кадр на 12 дБ ниже максимума соседних ±0.5 с. Доля провалов в каждом окне 1 с
    (только где голос звучит). На Divano: стаккато-части 0.42–0.49, плавные 0.25–0.38 — различие слабое, но устойчивое."""
    import soundfile as sf
    from scipy.ndimage import maximum_filter1d
    x, sr = sf.read(put, dtype='float32', always_2d=True); m = x.mean(1)
    h = int(0.02 * sr); k = len(m) // h
    if k == 0: return []
    db = 20 * np.log10(np.sqrt((m[:k * h].reshape(k, h) ** 2).mean(1)) + 1e-9)
    mx = maximum_filter1d(db, size=51, mode='nearest')
    zvuk = mx > float(np.percentile(mx, 99)) - 30
    pr = (mx - db > 12) & zvuk
    out = []
    for i in range(n):
        z = zvuk[i * 50:(i + 1) * 50]
        out.append(round(float(pr[i * 50:(i + 1) * 50][z].mean()), 2) if z.sum() >= 10 else None)
    return out


def razobrat(papka, uvr=None):
    t0 = time.time(); E = {}; dlit = 0.0
    for imya in IMENA:
        f = os.path.join(papka, imya + '.wav')
        if os.path.exists(f): E[imya], dlit = energiya_okon(f)
    if not E: raise RuntimeError('в папке нет стемов: ' + papka)
    n = min(len(e) for e in E.values()); E = {k: e[:n] for k, e in E.items()}
    if n == 0: raise RuntimeError('стемы пустые (0 окон): ' + papka)
    summa = sum(E.values()) + 1e-12
    sloi = {}; sob = []; aktivnye = np.zeros(n, dtype=int)
    for imya, e in E.items():
        db = 10 * np.log10(e + 1e-12); pik = float(np.percentile(db, 99))
        akt = (db > POROG_ABS) & (db > pik - POROG_OT_PIKA) & (e / summa >= POROG_DOLI)
        otr = otrezki(akt)
        maska = np.zeros(n, dtype=bool)
        for a, b in otr: maska[int(a / OKNO):int(b / OKNO)] = True
        aktivnye += maska
        sloi[imya] = {'dolya_energii_proc': round(100 * float(e.sum() / summa.sum()), 2),
                      'zvuchit_dolya': round(float(maska.mean()), 3),
                      'pervyj_vhod_s': otr[0][0] if otr else None, 'otrezki_s': otr,
                      'gromkost_db_1s': [int(round(max(-90.0, v))) for v in db]}
        for a, b in otr:
            sob.append({'t_s': a, 'sloj': imya, 'chto': 'вход'}); sob.append({'t_s': b, 'sloj': imya, 'chto': 'уход'})
    sob.sort(key=lambda x: (x['t_s'], x['sloj'], x['chto']))
    rez = {'pribor': 'sloi.py v1 (13.11.2026)', 'okno_s': OKNO, 'dlit_s': round(dlit, 2), 'stemy_iz': papka,
           'sloi': sloi, 'sobytiya': sob, 'sloev_odnovremenno_1s': [int(x) for x in aktivnye],
           'sloev_odnovremenno_max': int(aktivnye.max()),
           'pravilo': 'звучит: > %d дБFS, > пик − %d дБ, ≥ %d %% энергии окна; провалы и отрезки < %d с не считаются'
                      % (POROG_ABS, POROG_OT_PIKA, 100 * POROG_DOLI, MIN_DL),
           'OSTOROZHNO': 'стем — корзина, не инструмент; что именно вошло — решает ухо'}
    if uvr and os.path.exists(uvr):          # второй свидетель голоса: вокал UVR MDX (другой разделитель)
        e, _ = energiya_okon(uvr); e = e[:n]; db = 10 * np.log10(e + 1e-12); pik = float(np.percentile(db, 99))
        otr = otrezki((db > POROG_ABS) & (db > pik - POROG_OT_PIKA))
        rez['vokal_uvr'] = {'otrezki_s': otr, 'pervyj_vhod_s': otr[0][0] if otr else None,
                            'gromkost_db_1s': [int(round(max(-90.0, v))) for v in db]}
        rez['vokal_uvr']['provaly_1s'] = provaly(uvr, n)
        # ИТОГ ГОЛОСА (ухо Laimis 15.11.2026, 5 размеченных треков): голос — только где его видят ОБА способа.
        # Каждый по отдельности даёт ложный голос (способ 1 — Soleil d'hiver 0:06; способ 2 — Alla Figaro 2:10–2:15 и
        # паузы хора Divano 2:11–2:15, 2:44–2:47); вместе — ложного 0, совпадение с ухом 92 %. Порог доли для голоса
        # мягче (1 %, от пика 40 дБ). Тихий далёкий хор (Pie Jesu 0:50–1:04, 3:19–3:36) оба способа теряют: разделитель
        # кладёт его во «всё остальное» — это предел разделителя, не порога.
        def akt(dbv):
            pk = float(np.percentile(dbv, 99))
            return (dbv > POROG_ABS) & (dbv > pk - 40) & (10 ** (dbv / 10) / summa >= 0.01)
        db1 = 10 * np.log10(E['vocals'] + 1e-12) if 'vocals' in E else None
        if db1 is not None:
            itog = otrezki(akt(db1) & akt(db))
            rez['golos_itog'] = {'otrezki_s': itog, 'pervyj_vhod_s': itog[0][0] if itog else None,
                                 'zvuchit_dolya': round(sum(b - a for a, b in itog) / max(1, n * OKNO), 3),
                                 'pravilo': 'голос там, где его видят оба способа (htdemucs_6s vocals и UVR), доля ≥ 1 %, от пика ≤ 40 дБ'}
    rez['sek'] = round(time.time() - t0, 1)
    return rez


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('stemy'); ap.add_argument('--out', required=True); ap.add_argument('--uvr')
    a = ap.parse_args()
    r = razobrat(a.stemy, a.uvr)
    json.dump(r, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('sloi: %d слоёв, %d событий, одновременно до %d, %.1f с' % (
        sum(1 for v in r['sloi'].values() if v['otrezki_s']), len(r['sobytiya']), r['sloev_odnovremenno_max'], r['sek']))
