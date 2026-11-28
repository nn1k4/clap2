#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Разобрать запись на роли ОДНИМИ ПРИБОРАМИ, без нот: ведущая, гармония, бас.

Для треков, где партитуры не найти (почти все). Порядок:
  1. Пульс — автокорреляцией огибающей (детектор онсетов на a cappella не годится).
  2. Ноты транскрипции кладутся на ровную сетку восьмых — время из сетки, у транскрипции
     берутся только высоты (её onset F1 на хоровом материале 14.4).
  3. Роли назначаются по регистру на каждой восьмой: нижняя нота — бас, верхняя линия —
     ведущая, остальное — гармония.
  4. Рисунок чередования выводится из данных: на каких восьмых бас встречается чаще.
Выход — три MIDI, которые надо ОЗВУЧИТЬ и отдать на ухо: приборы роли не доказывают.
"""
import argparse, collections
import numpy as np
import mido

# Систематическая поправка фазы: энергия ноты достигает максимума ПОЗЖЕ её атаки,
# поэтому оптимум по энергии запаздывает против слуха. Largo 02.11.2026: прибор дал
# -0.20 с, ухо Laimis село на -0.33 с. Разница 0.13 с.
POPRAVKA_UKHA = 0.13


def noty(put):
    m = mido.MidiFile(put); tpb = m.ticks_per_beat
    tempo = 500000; sec = 0.0; zh = {}; out = []
    imena = {}
    for i, t in enumerate(m.tracks):
        for e in t:
            if e.type == 'track_name': imena[i] = e.name
    for e in mido.merge_tracks(m.tracks):
        sec += mido.tick2second(e.time, tpb, tempo)
        if e.type == 'set_tempo': tempo = e.tempo
        elif e.type == 'note_on' and e.velocity > 0: zh.setdefault(e.note, []).append(sec)
        elif e.type == 'note_off' or (e.type == 'note_on' and e.velocity == 0):
            if zh.get(e.note):
                t0 = zh[e.note].pop(0)
                if sec > t0: out.append([t0, sec, e.note])
    return sorted(out)

def puls(put_audio):
    """Период пульса автокорреляцией с параболическим уточнением пика.

    Уточнение обязательно: без него шаг решётки автокорреляции (11.6 мс при hop 256)
    даёт ошибку, которая за 170 восьмых накапливается в секунды. С уточнением оценка
    на этом треке совпала с оптимумом по записи до четвёртого знака."""
    import librosa
    hop = 256
    y, sr = librosa.load(put_audio, sr=22050, mono=True)
    env = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop, aggregate=np.median)
    env = env - env.mean()
    ac = librosa.autocorrelate(env, max_size=int(4 * sr / hop)); ac /= ac.max()
    lag = librosa.frames_to_time(np.arange(len(ac)), sr=sr, hop_length=hop)
    m = (lag > 0.3) & (lag < 3.0)
    i = int(np.argmax(ac[m])) + int(np.argmax(m))
    if 0 < i < len(ac) - 1:
        d = (ac[i - 1] - ac[i + 1]) / (2 * (ac[i - 1] - 2 * ac[i] + ac[i + 1]) + 1e-12)
        i = i + d
    return float(i * hop / sr), len(y) / sr


def faza_po_zapisi(put_audio, per, noty_nizkie):
    """Фазу сетки подобрать по тому, где басовые ноты громче всего в самой записи."""
    import librosa
    y, sr = librosa.load(put_audio, sr=22050, mono=True)
    C = np.abs(librosa.cqt(y, sr=sr, fmin=librosa.midi_to_hz(30), n_bins=78,
                           bins_per_octave=12, hop_length=512))
    C /= C.max()
    tt = librosa.frames_to_time(np.arange(C.shape[1]), sr=sr, hop_length=512)
    def ocenka(f):
        s = []
        for k, v in noty_nizkie:
            t = f + k * per
            if t > tt[-1] or not (30 <= v < 108): continue
            j = int(np.argmin(np.abs(tt - t)))
            okno = C[:, max(0, j - 2):j + 3].max(axis=1)
            s.append(okno[v - 30] / (okno.mean() + 1e-9))
        return float(np.mean(s)) if s else 0.0
    luch = max(((ocenka(f), f) for f in np.arange(-per / 2, per / 2, per / 40)), key=lambda x: x[0])
    # КАЛИБРОВКА ПО УХУ (02.11.2026): энергия ноты достигает максимума ПОЗЖЕ её атаки,
    # поэтому оптимум по энергии систематически запаздывает. На Largo прибор дал -0.20 с,
    # ухо Laimis село на -0.33 с: поправка 0.13 с. Без неё всё звучит чуть позже записи.
    return luch[1] - POPRAVKA_UKHA, luch[0]


def vydelennost(put_audio, kandidaty, per, nach):
    """Насколько каждая нота-кандидат громче среднего в записи в свой момент.
    Транскрипция ставит ноты и там, где их нет; этот фильтр отсеивает призраки."""
    import librosa
    y, sr = librosa.load(put_audio, sr=22050, mono=True)
    C = np.abs(librosa.cqt(y, sr=sr, fmin=librosa.midi_to_hz(30), n_bins=78,
                           bins_per_octave=12, hop_length=512))
    C /= C.max()
    tt = librosa.frames_to_time(np.arange(C.shape[1]), sr=sr, hop_length=512)
    out = {}
    for k, v in kandidaty:
        t = nach + k * per
        if t > tt[-1] or not (30 <= v < 108): out[(k, v)] = 0.0; continue
        j = int(np.argmin(np.abs(tt - t)))
        okno = C[:, max(0, j - 2):j + 3].max(axis=1)
        out[(k, v)] = float(okno[v - 30] / (okno.mean() + 1e-9))
    return out

def main():
    a = argparse.ArgumentParser()
    a.add_argument('--zapis', required=True, help='аудио — для поиска пульса')
    a.add_argument('--smes', required=True, help='MIDI транскрипции полной смеси')
    a.add_argument('--vokal', help='MIDI транскрипции вокального стема (лучший источник мелодии)')
    a.add_argument('--vyhod', required=True, help='куда класть три MIDI (префикс)')
    a.add_argument('--v-takte', type=int, default=8)
    a.add_argument('--bas-nizhe', type=int, default=56, help='граница баса по высоте')
    a.add_argument('--vedushchaya-vyshe', type=int, default=62)
    a.add_argument('--stakkato', type=float, default=0.5, help='доля восьмой на длину ноты аккомпанемента')
    a.add_argument('--otsev-bas', type=float, default=50, help='процентиль отсева тихих басовых нот')
    a.add_argument('--otsev-garm', type=float, default=50, help='то же для гармонии')
    a.add_argument('--golosov-garmonii', type=int, default=3, help='сколько нот оставлять в созвучии')
    g = a.parse_args()

    per, dlit = puls(g.zapis)
    print('пульс (автокорреляция с уточнением): %.4f с = %.1f в минуту; запись %.1f с'
          % (per, 60 / per, dlit))
    vse = noty(g.smes)
    vedushchie = noty(g.vokal) if g.vokal else None
    print('нот в смеси %d%s' % (len(vse), (', в вокальном стеме %d' % len(vedushchie)) if vedushchie else ''))

    # фаза: подбирается по записи, по громкости низких нот на точках сетки
    gruboe = min(n[0] for n in (vedushchie or vse))
    nizkie = [(int(round((t0 - gruboe) / per)), v) for t0, t1, v in vse if v < g.bas_nizhe]
    f, sila = faza_po_zapisi(g.zapis, per, nizkie)
    nach = gruboe + f
    print('фаза сетки %.3f с (выделенность низа в записи %.2f)' % (nach, sila))
    vsego = int((dlit - nach) / per)
    print('восьмых %d' % vsego)

    def na_setku(ns):
        d = collections.defaultdict(list)
        for t0, t1, v in ns:
            k = int(round((t0 - nach) / per))
            if 0 <= k < vsego: d[k].append(v)
        return d

    smes_po = na_setku(vse)
    ved_po = na_setku(vedushchie) if vedushchie else {}

    # --- роли, с отсевом призраков по громкости в самой записи ---
    kand_b, kand_g = [], []
    for k in range(vsego):
        vys = sorted(set(smes_po.get(k, [])))
        n = [v for v in vys if v < g.bas_nizhe]
        if n: kand_b.append((k, min(n)))
        for v in vys:
            if g.bas_nizhe <= v < g.vedushchaya_vyshe + 14: kand_g.append((k, v))
    vyd = vydelennost(g.zapis, kand_b + kand_g, per, nach)
    pb = np.percentile([vyd[x] for x in kand_b], g.otsev_bas) if kand_b else 0
    pg = np.percentile([vyd[x] for x in kand_g], g.otsev_garm) if kand_g else 0
    print('порог отсева: бас %.2f (%d%%), гармония %.2f (%d%%)' % (pb, g.otsev_bas, pg, g.otsev_garm))
    bas_po, garm_po, mel_po = {}, {}, collections.defaultdict(list)
    for k, v in kand_b:
        if vyd[(k, v)] >= pb: bas_po[k] = v
    gg = collections.defaultdict(list)
    for k, v in kand_g:
        if vyd[(k, v)] >= pg: gg[k].append(v)
    for k, vv in gg.items(): garm_po[k] = sorted(vv)[-g.golosov_garmonii:]
    for k in range(vsego):
        if ved_po.get(k): mel_po[k] = max(ved_po[k])
        elif smes_po.get(k): mel_po[k] = max(smes_po[k])
    mel_po = {k: v for k, v in mel_po.items()}

    # --- рисунок чередования из данных ---
    prof_b = np.zeros(g.v_takte); prof_g = np.zeros(g.v_takte)
    for k in bas_po: prof_b[k % g.v_takte] += 1
    for k in garm_po: prof_g[k % g.v_takte] += 1
    print('\nрисунок по восьмым такта (из данных, не из нот):')
    print('  бас:      %s' % ' '.join('%3d' % x for x in prof_b))
    print('  гармония: %s' % ' '.join('%3d' % x for x in prof_g))
    kontrast = prof_b.max() / max(prof_b.min(), 1)
    silnye = set(np.argsort(-prof_b)[:g.v_takte // 2])
    print('  контраст баса %.2f; его сильные позиции: %s' % (kontrast, sorted(x + 1 for x in silnye)))
    if kontrast >= 1.6:
        print('  => рисунок ЕСТЬ: бас оставляю только на своих позициях, гармонию — между ними')
        bas_po = {k: v for k, v in bas_po.items() if k % g.v_takte in silnye}
        garm_po = {k: v for k, v in garm_po.items() if k % g.v_takte not in silnye}
    else:
        print('  => рисунок не выражен, оставляю как есть — ПРОВЕРИТЬ УХОМ')

    # --- запись трёх MIDI ---
    TPB = 480; TEMPO = int(round(per * 1e6)); DL = int(round(g.stakkato * TPB))
    def sohranit(imya, sloy, prog, akkordy=False, svoya_dlina=None):
        mf = mido.MidiFile(ticks_per_beat=TPB)
        sl = mido.MidiTrack(); mf.tracks.append(sl)
        sl.append(mido.MetaMessage('set_tempo', tempo=TEMPO))
        tr = mido.MidiTrack(); mf.tracks.append(tr)
        tr.append(mido.Message('program_change', program=prog))
        ev = []
        kl = sorted(sloy)
        for i, k in enumerate(kl):
            t0 = k * TPB
            dl = DL
            if svoya_dlina:                       # ведущая тянется до следующей ноты
                sled = kl[i + 1] if i + 1 < len(kl) else k + 2
                dl = max(TPB // 4, (sled - k) * TPB - 40)
            vv = sloy[k] if akkordy else [sloy[k]]
            for v in vv:
                ev += [(t0, 1, v), (t0 + dl, 0, v)]
        ev.sort(key=lambda e: (e[0], e[1])); tek = 0
        for t, vkl, v in ev:
            tr.append(mido.Message('note_on' if vkl else 'note_off', note=int(v),
                                   velocity=100 if vkl else 0, time=max(0, t - tek)))
            tek = t
        mf.save(imya)
        return sum(1 for e in ev if e[1] == 1)
    n1 = sohranit(g.vyhod + '_vedushchaya.mid', mel_po, 54, svoya_dlina=True)
    n2 = sohranit(g.vyhod + '_bas.mid', bas_po, 53)
    n3 = sohranit(g.vyhod + '_garmoniya.mid', garm_po, 52, akkordy=True)
    print('\nведущая %d нот, бас %d, гармония %d' % (n1, n2, n3))
    print('ОЗВУЧИТЬ и отдать на ухо — приборы роли не доказывают.')

if __name__ == '__main__':
    main()
