#!/usr/bin/env python3
"""sravnit_melodii.py — сравнить снятую мелодию с эталонной по интервалам.

Зачем: транскрипция (SheetSage2, MuScriptor) ошибается, и на слух не всегда
понятно где. Если есть подлинные ноты, расхождения видны точно.

Сравниваются ПОСЛЕДОВАТЕЛЬНОСТИ ИНТЕРВАЛОВ (разницы высот соседних нот), а не
сами высоты: так тональность и октава не мешают, и сравнение честно для любой
транспозиции. Выравнивание — difflib: он находит совпадающие куски и показывает,
где снятая линия вставила лишнее или потеряла ноты.

  python sravnit_melodii.py etalon.mid snyatoe.mid [snyatoe2.mid ...] [--dorozhka N]
"""
import sys, difflib, mido

def melodiya(put, dorozhka=None):
    m = mido.MidiFile(put)
    tempo, t = 500000, 0.0
    noty = []
    treki = m.tracks if dorozhka is None else [m.tracks[dorozhka]]
    for msg in mido.merge_tracks(treki + ([] if dorozhka is None else [m.tracks[0]])):
        t += mido.tick2second(msg.time, m.ticks_per_beat, tempo)
        if msg.type == 'set_tempo': tempo = msg.tempo
        if msg.type == 'note_on' and msg.velocity > 0: noty.append((t, msg.note))
    noty.sort()
    # одновременные ноты (аккорд) сводим к верхней — мелодия идёт верхом
    svedeno = []
    for t, p in noty:
        if svedeno and abs(t - svedeno[-1][0]) < 0.05:
            if p > svedeno[-1][1]: svedeno[-1] = (t, p)
        else: svedeno.append((t, p))
    return svedeno

def intervaly(noty):
    return [noty[i+1][1] - noty[i][1] for i in range(len(noty)-1)]

def main():
    argv = sys.argv[1:]
    dor = None
    if '--dorozhka' in argv:
        i = argv.index('--dorozhka'); dor = int(argv[i+1]); del argv[i:i+2]
    fayly = [a for a in argv if not a.startswith('--')]
    et = melodiya(fayly[0], dor)
    et_i = intervaly(et)
    print(f'эталон: {fayly[0].split("/")[-1]} — {len(et)} нот, {len(et_i)} интервалов, '
          f'{et[-1][0]:.1f} с\n')
    for put in fayly[1:]:
        sn = melodiya(put)
        sn_i = intervaly(sn)
        sm = difflib.SequenceMatcher(None, et_i, sn_i, autojunk=False)
        bloki = [b for b in sm.get_matching_blocks() if b.size > 0]
        sovpalo = sum(b.size for b in bloki)
        print(f'=== {put.split("/")[-1]}: {len(sn)} нот, {len(sn_i)} интервалов, {sn[-1][0]:.1f} с')
        print(f'    совпало интервалов с эталоном: {sovpalo} из {len(et_i)} '
              f'({100*sovpalo/max(1,len(et_i)):.0f}% эталона, '
              f'{100*sovpalo/max(1,len(sn_i)):.0f}% снятого)')
        print(f'    самый длинный совпавший кусок: {max((b.size for b in bloki), default=0)} интервалов')
        # где расходится: операции difflib крупнее 2 интервалов
        print('    крупные расхождения (по времени эталона):')
        n = 0
        for teg, i1, i2, j1, j2 in sm.get_opcodes():
            if teg == 'equal' or (i2-i1) + (j2-j1) < 6: continue
            t = et[min(i1, len(et)-1)][0]
            opis = {'replace':'переврано','delete':'потеряно','insert':'лишнее'}[teg]
            skolko = (i2-i1) if teg != 'insert' else (j2-j1)
            print(f'      {int(t)//60}:{int(t)%60:02d}  {opis} {skolko} нот')
            n += 1
            if n >= 12: print('      ...'); break
        print()

main()
