#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Qmax — близость дубля к оригиналу по хроме (мелодия + гармония, инвариант к тональности).

Единственная из протестированных на людях метрик, которая сильнее всех согласуется с
человеческим суждением о мелодии и гармонии (arXiv:2609.00987). CLAP мерит другую ось —
продакшен и тембр, поэтому годится как детектор «вообще не та музыка», не как ранг.

Печатает: OTI (на сколько полутонов дубль смещён), distance (меньше = ближе),
пол (оригинал сам с собой) и потолок, если задан --chuzhoy.
"""
import argparse, sys
import numpy as np

def hroma(put, sr=22050):
    import librosa
    y, _ = librosa.load(put, sr=sr, mono=True)
    c = librosa.feature.chroma_cens(y=y, sr=sr, hop_length=2048)
    return np.ascontiguousarray(c.T.astype(np.float32))      # кадры x 12

def rasstoyanie(a, b):
    import essentia.standard as es
    sim = es.ChromaCrossSimilarity(frameStackSize=9, frameStackStride=1,
                                   binarizePercentile=0.095, oti=True)(a, b)
    return float(es.CoverSongSimilarity(alignmentType='serra09',
                                        distanceType='asymmetric')(sim)[1])

def main():
    p = argparse.ArgumentParser()
    p.add_argument('original')
    p.add_argument('dubli', nargs='+')
    p.add_argument('--chuzhoy', help='неродственный трек для калибровки потолка')
    g = p.parse_args()
    A = hroma(g.original)
    pol = rasstoyanie(A, A)
    print('пол (оригинал сам с собой): %.4f' % pol)
    if g.chuzhoy:
        print('потолок (неродственный трек): %.4f' % rasstoyanie(A, hroma(g.chuzhoy)))
    ga = A.mean(axis=0)
    itog = []
    for d in g.dubli:
        B = hroma(d)
        gb = B.mean(axis=0)
        oti = int(np.argmax([float(np.dot(ga, np.roll(gb, k))) for k in range(12)]))
        r = rasstoyanie(A, B)
        itog.append((r, oti, d))
    print('\n%-10s %5s  %s' % ('distance', 'OTI', 'дубль'))
    for r, oti, d in sorted(itog):
        print('%-10.4f %5d  %s' % (r, oti, d.split('/')[-1]))

if __name__ == '__main__':
    main()
