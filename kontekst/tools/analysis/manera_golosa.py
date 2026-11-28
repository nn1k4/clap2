#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""МАНЕРА ГОЛОСА по кривой высоты SwiftF0 — пилот ремонта конвейера (REMONT_KONVEYERA.md, шаг 1).

Зачем: в базе нет ни вибрато, проверенного на записях (старое — 3.0–3.4 Гц у всех, `fa_vibrato_*` пусто),
ни «прямого тона», ни скольжений, ни длины фраз. А именно манера голоса (прямой тон хора мальчиков, медленное
вибрато сопрано) входила в промпты, которые зашли (память largo-swingle-luchshiy-recept).

    python manera_golosa.py <вокальный стем.wav> --out manera_golosa.json [--krivaya f0.npz]

Вход — ВОКАЛЬНЫЙ СТЕМ (UVR). Кривая высоты: SwiftF0 (MIT, бенчмарк lars76 — первый на шуме и реверберации),
шаг 16 мс, 16 кГц. Ноты — `swift_f0.segment_notes`.

Что меряется:
  вибрато — на выдержанных нотах ≥ 0.5 с: отклонение в центах от средней ноты, без линейного тренда; частота —
            пик спектра в полосе 3–9 Гц; глубина — отклонение «±» в центах (√2·СКО полосы), как принято
            в исследованиях голоса. Нота «с вибрато», если пик полосы явно выше фона и глубина ≥ ±10 центов;
  прямой тон — доля выдержанных нот без вибрато (глубина < ±10 центов);
  скольжения — переходы между соседними нотами (≤ 0.15 с паузы), где высота идёт плавно, без ступеньки, ≥ 0.1 с;
  фразы — отрезки голоса, разделённые паузой ≥ 0.4 с (вдох); длина, медиана, максимум;
  регистр — процентили высоты в MIDI (10/50/90) по уверенным кадрам.

ОСТОРОЖНО: на хоре кривая — одна линия (громкий голос в каждый момент), то есть это манера ВЕДУЩЕГО звучания,
а не каждого певца. Числа описывают; что из этого зайдёт — решает ухо (закон №1).
"""
import argparse, json, os, time
import numpy as np

SR = 16000
UVERENNOST = 0.5          # кадр с высотой — уверенность SwiftF0 не ниже
VYDERZHKA_S = 0.5         # выдержанная нота для вибрато
PAUZA_FRAZY_S = 0.4       # пауза голоса, разделяющая фразы
POROG_GLUBINY = 10.0      # центов «±»: глубина колебания ниже — прямой тон
# Калибровка ухом Laimis 14.11.2026 (8 треков пилота): колебание ±10–30 центов он НЕ слышит (Largo: прибор нашёл 21 ноту,
# ухо — «дрожания нет, разве что у конца»; самые глубокие ноты прибора как раз 2:06–2:47). Слышимое вибрато — от ±35
# центов, 4.5–8 раз в секунду; глубже ±150 или медленнее 4.5 Гц — не вибрато, а смена голоса/ноты (Pērļu zvejnieks:
# ±480 при 3.8 Гц — вокалист и хор по очереди).
SLYSHNO_OT = 35.0; SLYSHNO_DO = 150.0; VIBR_GC = (4.5, 8.0)


def _krivaya(y, sr):
    import swift_f0
    if sr != SR:
        from math import gcd
        from scipy.signal import resample_poly
        g = gcd(int(sr), SR); y = resample_poly(np.asarray(y, dtype='float32'), SR // g, int(sr) // g)
    r = swift_f0.SwiftF0().detect(np.asarray(y, dtype='float32'), SR)
    return r, swift_f0.segment_notes(r)


def vibrato_noty(centy, dt):
    """centy — отклонение высоты на ноте (центы), dt — шаг кадра. → (Гц, глубина ± центов, есть ли вибрато)."""
    x = np.asarray(centy, dtype=float)
    x = x - np.polyval(np.polyfit(np.arange(len(x)), x, 1), np.arange(len(x)))
    n = 1 << int(np.ceil(np.log2(len(x) * 4)))
    S = np.abs(np.fft.rfft(x * np.hanning(len(x)), n)) ** 2
    f = np.fft.rfftfreq(n, dt)
    pol = (f >= 3) & (f <= 9)
    if not pol.any(): return None, 0.0, False
    i = int(np.argmax(np.where(pol, S, 0)))
    fon = np.median(S[(f > 0.5) & (f <= 12)]) + 1e-9
    # глубина: полосовая часть сигнала (3–9 Гц) обратным преобразованием, амплитуда синуса = √2·СКО
    X = np.fft.rfft(x, n); X[~pol] = 0
    xb = np.fft.irfft(X, n)[:len(x)]
    glubina = float(np.sqrt(2) * np.std(xb))
    est = bool(S[i] > 8 * fon and POROG_GLUBINY <= glubina <= SLYSHNO_DO and VIBR_GC[0] <= f[i] <= VIBR_GC[1])
    return float(f[i]), glubina, bool(est)


def razobrat(y, sr):
    r, noty = _krivaya(y, sr)
    t = np.asarray(r.timestamps); hz = np.asarray(r.pitch_hz); c = np.asarray(r.confidence)
    dt = float(np.median(np.diff(t))) if len(t) > 1 else 0.016
    ok = (c >= UVERENNOST) & (hz > 0)
    midi = np.where(ok, 69 + 12 * np.log2(np.maximum(hz, 1e-6) / 440.0), np.nan)
    out = {'pribor': 'manera_golosa.py v1 (13.11.2026), SwiftF0', 'kadr_s': round(dt, 4), 'not': len(noty)}

    # регистр
    if ok.sum() >= 10:
        p = np.nanpercentile(midi, [10, 50, 90])
        out.update({'vysota_midi_p10': round(float(p[0]), 1), 'vysota_midi_p50': round(float(p[1]), 1),
                    'vysota_midi_p90': round(float(p[2]), 1), 'diapazon_p10_p90_polutonov': round(float(p[2] - p[0]), 1)})
    else:
        out.update({'vysota_midi_p10': None, 'vysota_midi_p50': None, 'vysota_midi_p90': None, 'diapazon_p10_p90_polutonov': None})

    # фразы: отрезки уверенных кадров, паузы < PAUZA_FRAZY_S склеиваются
    frazy = []
    idx = np.flatnonzero(ok)
    if len(idx):
        s = idx[0]; pr = idx[0]
        for i in idx[1:]:
            if (i - pr) * dt >= PAUZA_FRAZY_S: frazy.append((t[s], t[pr] + dt)); s = i
            pr = i
        frazy.append((t[s], t[pr] + dt))
    frazy = [(a, b) for a, b in frazy if b - a >= 0.3]
    dl = [b - a for a, b in frazy]
    out.update({'fraz': len(frazy), 'fraza_s_mediana': round(float(np.median(dl)), 2) if dl else None,
                'fraza_s_max': round(float(max(dl)), 2) if dl else None,
                'golos_zvuchit_dolya': round(float(ok.mean()), 3) if len(ok) else 0.0,
                'frazy_s': [[round(float(a), 2), round(float(b), 2)] for a, b in frazy]})

    # вибрато и прямой тон на выдержанных нотах
    vib = []; pryam = 0; vyd = 0; po_notam = []
    for nt in noty:
        if nt.end - nt.start < VYDERZHKA_S: continue
        m = (t >= nt.start + 0.08) & (t <= nt.end - 0.08) & ok         # без атаки и снятия
        if m.sum() < int(0.35 / dt): continue
        centy = 100 * (midi[m] - np.nanmean(midi[m]))
        gc, razm, est = vibrato_noty(centy, dt)
        vyd += 1
        po_notam.append([round(float(nt.start), 2), round(float(nt.end), 2), round(gc, 2) if gc else None, round(razm, 1), est])
        if est: vib.append((gc, razm))
        elif razm < POROG_GLUBINY: pryam += 1
    slysh = [v for v in vib if v[1] >= SLYSHNO_OT]
    out.update({'slyshimoe_vibrato_not': len(slysh),
                'slyshimoe_vibrato_dolya': round(len(slysh) / vyd, 3) if vyd else None,
                'slyshimoe_vibrato_gde_s': [x[0] for x in po_notam if x[4] and x[3] >= SLYSHNO_OT][:40],
                'vyderzhannyh_not': vyd,
                'vibrato_dolya_not': round(len(vib) / vyd, 3) if vyd else None,
                'vibrato_gc_mediana': round(float(np.median([v[0] for v in vib])), 2) if vib else None,
                'vibrato_glubina_centov_mediana': round(float(np.median([v[1] for v in vib])), 1) if vib else None,
                'pryamoj_ton_dolya': round(pryam / vyd, 3) if vyd else None,
                'dolgie_noty': po_notam})   # [начало, конец, Гц, глубина ±центов, вибрато?]

    # скольжения: между соседними нотами, высота меняется плавно (без ступеньки) за ≥ 0.1 с
    skol = 0
    for a, b in zip(noty, noty[1:]):
        if b.start - a.end > 0.15 or abs(12 * np.log2(b.pitch_hz / a.pitch_hz)) < 1: continue
        m = (t >= a.end - 0.12) & (t <= b.start + 0.12) & ok
        if m.sum() < 4: continue
        d = np.diff(midi[m]); d = d[~np.isnan(d)]
        if len(d) and np.max(np.abs(d)) < 0.6 and (m.sum() * dt) >= 0.1: skol += 1      # нет скачка за кадр
    # плавные подъезды внутри одной «ноты» segment_notes тоже ловим: уверенный участок, где высота монотонно
    # уходит на ≥ 2 полутона за 0.1–0.6 с без ступеньки
    w = int(0.3 / dt)
    for i in range(0, max(0, len(midi) - w), w):
        seg = midi[i:i + w]
        if np.isnan(seg).any(): continue
        d = np.diff(seg)
        if abs(seg[-1] - seg[0]) >= 2 and np.max(np.abs(d)) < 0.6 and (np.all(d >= -0.05) or np.all(d <= 0.05)): skol += 1
    out['skolzhenij'] = skol
    out['skolzhenij_v_minutu_golosa'] = round(skol / (ok.sum() * dt / 60), 2) if ok.sum() else None
    out['_krivaya'] = (t, hz, c)
    return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('vokal'); ap.add_argument('--out', required=True); ap.add_argument('--krivaya')
    a = ap.parse_args()
    import soundfile as sf
    t0 = time.time()
    y, sr = sf.read(a.vokal, dtype='float32', always_2d=True)
    r = razobrat(y.mean(1), sr)
    t, hz, c = r.pop('_krivaya')
    if a.krivaya: np.savez_compressed(a.krivaya, t=t, hz=hz, c=c)
    r['vhod'] = a.vokal; r['sek'] = round(time.time() - t0, 1)
    json.dump(r, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('manera_golosa: фраз %s (медиана %s с), вибрато %s Гц / %s центов у %s нот, прямой тон %s, скольжений %s, %.0f с' % (
        r['fraz'], r['fraza_s_mediana'], r['vibrato_gc_mediana'], r['vibrato_glubina_centov_mediana'],
        r['vibrato_dolya_not'], r['pryamoj_ton_dolya'], r['skolzhenij'], r['sek']))
