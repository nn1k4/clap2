#!/usr/bin/env python3
"""muzhskoy_golos.py — найти по времени, где в вокальной дорожке поёт мужской голос.

Основной тон мужского голоса лежит ниже женского: баритон ~98-200 Гц,
тенор ~130-260, альт ~175-700, сопрано ~260-1050. В многоголосии одной f0 мало,
поэтому считается ДОЛЯ энергии вокальной дорожки в полосе 90-185 Гц (ниже F3) —
у женского ансамбля там почти ничего, у мужского голоса это область основного тона.

  python muzhskoy_golos.py vocals.wav [vocals2.wav ...] [--okno 5]

Выводит по каждому файлу профиль по окнам и отрезки, где доля превышает порог.
Порог не абсолютный: сравнивай файлы между собой (оригинал как база).
"""
import sys, numpy as np, librosa

NIZ = (90, 185)     # полоса основного тона мужского голоса
VES = (90, 1100)    # вся полоса, по которой считается доля

def profil(put, okno):
    y, sr = librosa.load(put, sr=22050, mono=True)
    n = 2048
    S = np.abs(librosa.stft(y, n_fft=n, hop_length=512)) ** 2
    f = librosa.fft_frequencies(sr=sr, n_fft=n)
    niz = S[(f >= NIZ[0]) & (f <= NIZ[1])].sum(axis=0)
    ves = S[(f >= VES[0]) & (f <= VES[1])].sum(axis=0)
    dolya = np.where(ves > 0, niz / np.maximum(ves, 1e-12), 0.0)
    t = librosa.frames_to_time(np.arange(len(dolya)), sr=sr, hop_length=512)
    kadrov = int(okno / (512 / sr))
    out = []
    for i in range(0, len(dolya), kadrov):
        kus, tk = dolya[i:i+kadrov], t[i:i+kadrov]
        if len(kus) == 0: continue
        out.append((tk[0], float(np.median(kus)), float(np.percentile(kus, 90))))
    return out, float(np.median(dolya))

def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    okno = 5.0
    if '--okno' in sys.argv: okno = float(sys.argv[sys.argv.index('--okno') + 1])
    svodka = {}
    for put in args:
        prof, med = profil(put, okno)
        svodka[put] = (prof, med)
        print(f'\n=== {put}   медиана доли низа: {med:.3f}')
        for t, m, p90 in prof:
            metka = '#' * int(m * 60)
            print(f'  {int(t)//60}:{int(t)%60:02d}  {m:.3f}  {metka}')
    if len(svodka) > 1:
        baza = list(svodka)[0]
        print(f'\n=== сравнение с {baza} (база)')
        for put, (prof, med) in list(svodka.items())[1:]:
            print(f'{put}: медиана {med:.3f} против {svodka[baza][1]:.3f} у базы')
            n = min(len(prof), len(svodka[baza][0]))
            hudshie = sorted(((prof[i][1] - svodka[baza][0][i][1], prof[i][0]) for i in range(n)),
                             reverse=True)[:8]
            print('  окна с наибольшим превышением низа над базой:')
            for d, t in hudshie:
                print(f'    {int(t)//60}:{int(t)%60:02d}   +{d:.3f}')

main()
