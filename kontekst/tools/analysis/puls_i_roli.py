#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ПЕРВЫЙ прибор на новом треке: ровен ли пульс и кто какую роль играет.

Работа над ошибками 02.11.2026 (Swingle Singers — Largo). Часы были потеряны на том,
что карта времени строилась по транскрипции, у которой onset F1 = 14.4 — границы нот
почти случайны. Запись шла РОВНЫМ пульсом, и это видно за десять секунд.

Детектор онсетов на а капелла бесполезен (даёт сотни ложных срабатываний, проверено),
поэтому пульс ищется автокорреляцией огибающей, а роли — фазовым профилем энергии
по полосам, а не онсетами.

1. ПУЛЬС. Период автокорреляции + стабильность по кускам записи. Ровный пульс =>
   время брать из сетки, у транскрипции — только высоты.
2. РОЛИ. Для низа/середины/верха — энергия по фазе внутри такта. Разные профили =>
   голоса чередуются, и этот рисунок надо воспроизвести в партитуре.
"""
import argparse
import numpy as np

POLOSY = [('низ (бас)', 30, 52), ('середина (гармония)', 53, 72), ('верх (ведущий)', 70, 92)]

def ogibayushchaya(y, sr, hop, a=None, b=None):
    import librosa
    if a is None:
        env = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop, aggregate=np.median)
    else:
        S = np.abs(librosa.stft(y, n_fft=2048, hop_length=hop))
        f = librosa.fft_frequencies(sr=sr, n_fft=2048)
        m = (f >= librosa.midi_to_hz(a)) & (f <= librosa.midi_to_hz(b))
        env = librosa.onset.onset_strength(S=librosa.amplitude_to_db(S[m], ref=np.max),
                                           sr=sr, hop_length=hop)
    return env - env.mean()

def period(env, sr, hop, lo=0.3, hi=3.0):
    import librosa
    ac = librosa.autocorrelate(env, max_size=int((hi + 1) * sr / hop))
    if ac.max() <= 0: return None, 0.0
    ac = ac / ac.max()
    lag = librosa.frames_to_time(np.arange(len(ac)), sr=sr, hop_length=hop)
    m = (lag > lo) & (lag < hi)
    i = int(np.argmax(ac[m]))
    return float(lag[m][i]), float(ac[m][i])

def main():
    p = argparse.ArgumentParser()
    p.add_argument('zapis')
    p.add_argument('--v-takte', type=int, default=8, help='позиций в такте для профиля ролей')
    p.add_argument('--kusok', type=float, default=30.0, help='длина куска для проверки стабильности, с')
    g = p.parse_args()
    import librosa
    hop = 256
    y, sr = librosa.load(g.zapis, sr=22050, mono=True)
    print('запись: %.2f с' % (len(y) / sr))

    env = ogibayushchaya(y, sr, hop)
    per, sila = period(env, sr, hop)
    print('\n=== 1. ПУЛЬС ===')
    print('период %.4f с = %.1f в минуту (сила автокорреляции %.3f)' % (per, 60 / per, sila))

    # стабильность: тот же замер по кускам
    n = int(g.kusok * sr / hop)
    pery = []
    for k in range(0, len(env) - n, n):
        pk, sk = period(env[k:k + n], sr, hop)
        if pk: pery.append(pk)
    pery = np.array(pery)
    # привести кратные к одному уровню. 13.11.2026: прежнее приведение сравнивало с общим периодом и знало
    # только ×2 — у 99 треков из 260 перескок уровня счёта (×2, ×0.5, ×1.5, ×3) читался как «темп плывёт».
    # Теперь кусок приводится к МЕДИАНЕ кусков по ближайшему кратному отношению (допуск 6 %).
    # Ревью 13.11.2026: опора — самый населённый уровень (кусок с наибольшим числом соседей ±6 %, медиана группы),
    # а не медиана всех кусков: при [1,1,2,2] медиана 1.5 падала между уровнями. Перескок — только точное (±3 %)
    # попадание на кратное, иначе настоящее рубато «выпрямлялось». Та же логика — tools/baza/arbitr.py puls_po_kuskam.
    syrye = pery.copy(); pereskokov = 0
    if len(pery):
        gruppy = [pery[np.abs(pery / x - 1) <= 0.06] for x in pery]
        naib = max(len(g) for g in gruppy)
        kand = [float(np.median(g)) for g in gruppy if len(g) == naib]
        med = min(kand, key=lambda m: abs(m - float(np.median(pery))))
    else: med = per
    for i, x in enumerate(pery):
        for k in (2, 0.5, 1.5, 2 / 3, 3, 1 / 3, 4, 0.25):
            if abs(x / med / k - 1) <= 0.03: pery[i] = x / k; pereskokov += 1; break
    if pereskokov: print('перескоков уровня счёта: %d из %d кусков (приведены к медиане %.3f с); сырые: %s'
                         % (pereskokov, len(pery), med, ' '.join('%.3f' % x for x in syrye)))
    razbros = float(np.std(pery) / np.mean(pery))
    print('по кускам %.0f с: %s' % (g.kusok, ' '.join('%.3f' % x for x in pery)))
    print('разброс периода %.1f%%' % (100 * razbros))
    if razbros < 0.05:
        print('ВЫВОД: пульс РОВНЫЙ. Строить сетку с шагом %.4f с и брать время ИЗ НЕЁ.' % per)
        print('       Карту времени по транскрипции НЕ строить — её «дыхание» это шум,')
        print('       а не исполнение. У транскрипции брать только высоты.')
    elif razbros < 0.12:
        print('ВЫВОД: пульс почти ровный (%.1f%%). Начать с ровной сетки и проверить ухом' % (100 * razbros))
        print('       отдельный слой поверх оригинала, прежде чем вводить рубато.')
    else:
        print('ВЫВОД: темп плывёт (%.1f%%) — карта времени оправдана, но строить её по' % (100 * razbros))
        print('       ведущему голосу и обязательно проверить ухом.')

    print('\n=== 2. РОЛИ (энергия по фазе внутри такта из %d позиций) ===' % g.v_takte)
    takt = per * g.v_takte
    t = librosa.frames_to_time(np.arange(len(env)), sr=sr, hop_length=hop)

    def profil(e, off):
        faza = np.floor(((t[:len(e)] - off) % takt) / per).astype(int) % g.v_takte
        h = np.array([e[faza == k].mean() for k in range(g.v_takte)])
        return h / h.sum()

    polosy_env = {}
    for imya, a, b in POLOSY:
        e = np.clip(ogibayushchaya(y, sr, hop, a, b), 0, None)
        polosy_env[imya] = e - np.median(e)
        polosy_env[imya] = np.clip(polosy_env[imya], 0, None)
    # фазу подобрать по максимуму контраста нижней полосы
    nizh = polosy_env[POLOSY[0][0]]
    luchshe = max(((profil(nizh, o).max() / profil(nizh, o).min(), o)
                   for o in np.arange(0, per, per / 50)), key=lambda x: x[0])
    kontrast, off = luchshe
    profili = {imya: profil(e, off) for imya, e in polosy_env.items()}
    for imya, h in profili.items():
        print('%-22s %s' % (imya, ' '.join('%4.1f%%' % (100 * x) for x in h)))
    print('контраст нижней полосы %.2f (ровный профиль = 1.0)' % kontrast)

    if kontrast < 1.4:
        print('\nВЫВОД: роли из полной смеси НЕ определяются — профили плоские.')
        print('       Это нормально для a cappella: гармоники голосов заполняют все полосы.')
        print('       Приборам тут верить нельзя. Делать так:')
        print('       1) собрать слои-кандидаты (бас отдельно, гармония отдельно),')
        print('       2) озвучить каждый ОТДЕЛЬНО и ПОВЕРХ оригинала,')
        print('       3) отдать на ухо — вердикт выносит оно, не прибор.')
        print('       Приборы: tools/abc/ozvuchit_golosa.py, tools/abc/golosa_rovno.py')
    else:
        imena = list(profili)
        print('\nкорреляция профилей:')
        for i in range(len(imena)):
            for j in range(i + 1, len(imena)):
                r = float(np.corrcoef(profili[imena[i]], profili[imena[j]])[0, 1])
                print('  %-22s и %-22s %+.2f%s' % (imena[i], imena[j], r,
                      '   <= ЧЕРЕДУЮТСЯ' if r < -0.1 else ''))
        print('\nПроверить ухом всё равно обязательно: слой отдельно и поверх оригинала.')

if __name__ == '__main__':
    main()
