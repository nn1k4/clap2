#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Кривая движения трека: где ткань шевелится, где громкость растёт. Решение Laimis 10.11.2026.

Зачем: эксперимент «трек под вкус» (08.11.2026) показал, что каркас (лад, голос, мелодический ход) не делает
трек живым. Живым его делают движение фактуры, арка громкости и контраст. У понравившихся вариантов было ~4.3
атаки в секунду в гармонической части, у скучных 2–3; размах громкости у Treblo 21 дБ против 8–10.
До этого прибора по базе это не мерилось.

Два режима:
  по общей записи (всегда): HPSS → гармоническая часть (аккорды, арпеджио, голос) и ударная;
  по стемам (если дан --stemy): плотность атак и громкость по каждому стему (vocals, drums, bass, other).

    python3 dvizhenie.py <аудио> --out <dvizhenie.json> [--stemy <папка с vocals.wav drums.wav bass.wav other.wav>]

Окна по 10 с. Числа описывают движение; что зайдёт — решает ухо (закон №1).
"""
import argparse, json, os, sys, time
import numpy as np


def okna_db(y, sr, okno):
    n = int(okno * sr)
    return [round(float(20 * np.log10(np.sqrt(np.mean(y[i:i + n] ** 2)) + 1e-9)), 1) for i in range(0, len(y) - n // 2, n)]


def ataki(y, sr, okno):
    import librosa
    on = librosa.onset.onset_detect(y=y, sr=sr, units='time')
    dl = len(y) / sr
    po_oknam = [int(((on >= a) & (on < a + okno)).sum()) for a in np.arange(0, dl - okno / 2, okno)]
    return round(len(on) / dl, 2), [round(c / okno, 2) for c in po_oknam]


def arka(db):
    """Форма громкости: старт и конец против середины, положение пика, размах."""
    a = np.array(db, dtype=float)
    if len(a) < 3: return {}
    sered = float(np.median(a))
    sgl = np.convolve(np.pad(a, 1, mode='edge'), np.ones(3) / 3, mode='valid')   # края — своим значением, не нулём
    pik = int(np.argmax(sgl))
    return {'razmah_db_p90_p10': round(float(np.percentile(a, 90) - np.percentile(a, 10)), 1),
            'start_minus_seredina_db': round(float(a[0] - sered), 1),
            'konec_minus_seredina_db': round(float(a[-1] - sered), 1),
            'pik_dolya_dliny': round((pik + 0.5) / len(a), 2),
            'voln_vyshe_3db': int(sum(1 for i in range(1, len(sgl) - 1)
                                      if sgl[i] > sgl[i - 1] and sgl[i] >= sgl[i + 1] and sgl[i] - min(sgl[:i + 1]) > 3))}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('audio'); ap.add_argument('--out', required=True); ap.add_argument('--stemy')
    ap.add_argument('--okno', type=float, default=10.0); ap.add_argument('--sr', type=int, default=22050)
    a = ap.parse_args()
    import librosa
    t0 = time.time()
    y, sr = librosa.load(a.audio, sr=a.sr, mono=True)
    h, p = librosa.effects.hpss(y)
    S = np.abs(librosa.stft(y)); fr = librosa.fft_frequencies(sr=sr); E = (S ** 2).sum(1)
    db = okna_db(y, sr, a.okno)
    at_h, at_h_okna = ataki(h, sr, a.okno)
    at_v, _ = ataki(y, sr, a.okno)
    cent = librosa.feature.spectral_centroid(S=S, sr=sr)[0]
    nf = int(a.okno * sr / 512)
    cent_okna = [int(np.median(cent[i:i + nf])) for i in range(0, len(cent) - nf // 2, nf)]
    rez = {'pribor': 'dvizhenie.py v1 (10.11.2026)', 'okno_s': a.okno, 'dlit_s': round(len(y) / sr, 2),
           'smes': {'gromkost_db_okna': db, 'arka': arka(db),
                    'ataki_v_s_vsego': at_v, 'ataki_v_s_garmonich': at_h, 'ataki_garmonich_okna': at_h_okna,
                    'udarnaya_dolya': round(float((p ** 2).sum() / ((y ** 2).sum() + 1e-12)), 3),
                    'niz_lt150_dolya': round(float(E[fr < 150].sum() / E.sum()), 3),
                    'centroid_okna_gc': cent_okna}}
    if a.stemy and os.path.isdir(a.stemy):
        st = {}
        for imya in ('vocals', 'drums', 'bass', 'other', 'piano', 'guitar'):
            f = os.path.join(a.stemy, imya + '.wav')
            if not os.path.exists(f): continue
            ys, _ = librosa.load(f, sr=a.sr, mono=True)
            if np.sqrt(np.mean(ys ** 2)) < 1e-4: st[imya] = {'tishina': True}; continue
            at, at_okna = ataki(ys, sr, a.okno)
            st[imya] = {'ataki_v_s': at, 'ataki_okna': at_okna, 'gromkost_db_okna': okna_db(ys, sr, a.okno)}
        rez['stemy'] = st
    rez['sek'] = round(time.time() - t0, 1)
    json.dump(rez, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('dvizhenie: %s — атак гармонич. %.2f/с, размах %.1f дБ, пик на %.0f %%, %d стемов, %.0f с' % (
        os.path.basename(a.audio), at_h, rez['smes']['arka'].get('razmah_db_p90_p10', 0),
        100 * rez['smes']['arka'].get('pik_dolya_dliny', 0), len(rez.get('stemy', {})), rez['sek']))


if __name__ == '__main__':
    main()
