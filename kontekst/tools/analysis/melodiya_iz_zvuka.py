#!/usr/bin/env python3
"""melodiya_iz_zvuka.py — снять СПЕТУЮ мелодию прямо из звука (torchcrepe) в MIDI.

Зачем. Транскриберы (MuScriptor, SheetSage2) отдают свою догадку о нотах, и в
многоголосии ведущая линия у них перескакивает между партиями. Здесь измеряется
основной тон доминирующего голоса кадр за кадром, с декодированием Витерби —
линия получается непрерывной, с теми смещениями и украшениями, которые
исполнитель действительно спел, а не с теми, что стоят в нотах.

Измерение медленное (на CPU ~10 мин на 3 минуты звука), поэтому его результат
сохраняется через --f0-out и потом сегментируется за секунды через --f0-in.

  python melodiya_iz_zvuka.py vocals.wav --out mel.mid --f0-out f0.npz
  python melodiya_iz_zvuka.py vocals.wav --out mel.mid --f0-in f0.npz \
      --blizost 1.0 --min-dlina 0.12 --nizhe 55
"""
import argparse, numpy as np, mido

def main():
    p = argparse.ArgumentParser()
    p.add_argument('zvuk'); p.add_argument('--out', required=True)
    p.add_argument('--porog', type=float, default=0.5)
    p.add_argument('--shag', type=int, default=10)
    p.add_argument('--min-dlina', type=float, default=0.08)
    p.add_argument('--sgladit', type=int, default=3)
    p.add_argument('--temp', type=float, default=56.0)
    p.add_argument('--blizost', type=float, default=0.7)
    p.add_argument('--nizhe', type=int, default=0)
    p.add_argument('--f0-out'); p.add_argument('--f0-in')
    p.add_argument('--fmin', type=float, default=60.0, help='нижняя граница поиска тона, Гц (сопрано ~392)')
    p.add_argument('--fmax', type=float, default=1100.0)
    a = p.parse_args()

    if a.f0_in:
        d = np.load(a.f0_in); f0, uver = d['f0'], d['uver']
        print(f'тон взят из файла: {len(f0)} кадров')
    else:
        import torch, torchcrepe, librosa
        SR = 16000
        y, _ = librosa.load(a.zvuk, sr=SR, mono=True)
        f0, uver = torchcrepe.predict(torch.tensor(y)[None], SR, int(SR * a.shag / 1000),
                                      fmin=a.fmin, fmax=a.fmax, model='full', batch_size=512,
                                      device=__import__('os').environ.get('CREPE_DEVICE', 'cpu'), return_periodicity=True,
                                      decoder=torchcrepe.decode.viterbi)
        f0, uver = f0[0].cpu().numpy(), uver[0].cpu().numpy()
        if a.f0_out:
            np.savez(a.f0_out, f0=f0, uver=uver); print(f'тон сохранён -> {a.f0_out}')

    if a.sgladit > 1:
        k = a.sgladit | 1
        f0 = np.array([np.median(f0[max(0, i - k // 2):i + k // 2 + 1]) for i in range(len(f0))])
    midi = np.where(f0 > 0, 69 + 12 * np.log2(np.maximum(f0, 1e-6) / 440.0), 0)
    zvonkie = uver >= a.porog
    print(f'кадров {len(f0)}, звонких {zvonkie.sum()} ({100 * zvonkie.mean():.0f}%), '
          f'длина {len(f0) * a.shag / 1000:.1f} с')

    noty, tek = [], None
    for i, (m, z) in enumerate(zip(midi, zvonkie)):
        t = i * a.shag / 1000.0
        if not z:
            if tek: noty.append(tek); tek = None
            continue
        if tek and abs(m - tek['sred']) < a.blizost:
            tek['kadry'].append(m); tek['konec'] = t + a.shag / 1000.0
            tek['sred'] = float(np.median(tek['kadry']))
        else:
            if tek: noty.append(tek)
            tek = {'nachalo': t, 'konec': t + a.shag / 1000.0, 'kadry': [m], 'sred': float(m)}
    if tek: noty.append(tek)
    bylo = len(noty)
    noty = [n for n in noty if n['konec'] - n['nachalo'] >= a.min_dlina
            and round(n['sred']) >= a.nizhe]
    print(f'нот после сегментации: {len(noty)} (до отбора {bylo})')

    TPB, tempo = 480, mido.bpm2tempo(a.temp)
    out = mido.MidiFile(ticks_per_beat=TPB); tr = mido.MidiTrack(); out.tracks.append(tr)
    tr.append(mido.MetaMessage('set_tempo', tempo=tempo, time=0))
    sob = []
    for n in noty:
        v = max(0, min(127, int(round(n['sred']))))
        n0 = int(mido.second2tick(n['nachalo'], TPB, tempo))
        n1 = max(n0 + 1, int(mido.second2tick(n['konec'], TPB, tempo)))
        sob.append((n0, 0, mido.Message('note_on', note=v, velocity=85, time=0)))
        sob.append((n1, 1, mido.Message('note_off', note=v, velocity=0, time=0)))
    sob.sort(key=lambda x: (x[0], x[1])); pred = 0
    for abs_t, _, msg in sob:
        msg.time = max(0, abs_t - pred); pred = abs_t; tr.append(msg)
    out.save(a.out)
    v = [int(round(n['sred'])) for n in noty]
    print(f'диапазон {min(v)}-{max(v)} MIDI, средняя длина ноты '
          f'{np.mean([n["konec"]-n["nachalo"] for n in noty]):.2f} с -> {a.out}')

main()
