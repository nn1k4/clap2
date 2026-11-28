#!/usr/bin/env python3
"""midi_v_partituru.py — MIDI мелодии -> партитура score.abc формата YuE2.

Формат YuE2 (docs/SCORE_RECIPES.md): заголовок <путь>, два голоса
V: Vocal и V: Ins, тело идёт парами строк (Vocal, затем Ins под теми же тактами),
метки секций строкой `% имя`. Вокал ЗВУЧИТ октавой ниже написанного, поэтому
мелодию записываем на октаву выше желаемого звучания (--sdvig это учитывает).

  python midi_v_partituru.py melodiya.mid --out score.abc \
      [--ins bass.mid] [--akkordy chord.lab] [--sdvig 3] [--rastyazhka 2.0] \
      [--metr 2/4] [--temp 56] [--kluch Db] [--taktov-v-stroke 4]

--rastyazhka множит все длительности (2.0 = вдвое крупнее запись при вдвое
большем числе в Q:, абсолютное время то же).
Каждая нота проверяется: после записи ABC читается обратно и высоты сверяются.
"""
import argparse, mido, sys

# тональность -> какие буквы уже альтерированы ключом (pc: (буква, акцидент))
KLUCHI = {
 'Db': {0:('C',''),1:('D',''),2:('D','='),3:('E',''),4:('E','='),5:('F',''),
        6:('G',''),7:('G','='),8:('A',''),9:('A','='),10:('B',''),11:('B','=')},
 'C':  {0:('C',''),1:('C','^'),2:('D',''),3:('D','^'),4:('E',''),5:('F',''),
        6:('F','^'),7:('G',''),8:('G','^'),9:('A',''),10:('A','^'),11:('B','')},
}
PC_BUKVY = {'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}

def noty_iz_midi(put, sdvig=0):
    """Ноты в ДОЛЯХ исходника (не в секундах): темп исходника не должен влиять
    на запись — реальное время задаёт Q: нашей партитуры."""
    m = mido.MidiFile(put)
    tik, zvuchat, out = 0, {}, []
    for msg in mido.merge_tracks(m.tracks):
        tik += msg.time
        if msg.type == 'note_on' and msg.velocity > 0:
            zvuchat.setdefault(msg.note, []).append(tik)
        elif msg.type == 'note_off' or (msg.type == 'note_on' and msg.velocity == 0):
            if zvuchat.get(msg.note):
                n0 = zvuchat[msg.note].pop(0)
                out.append((n0 / m.ticks_per_beat, msg.note + sdvig,
                            (tik - n0) / m.ticks_per_beat))
    out.sort()
    mono = []
    for t0, p, d in out:
        if mono and t0 - mono[-1][0] < 0.02:
            if p > mono[-1][1]: mono[-1] = (t0, p, d)
            continue
        if mono and t0 < mono[-1][0] + mono[-1][2]:
            mono[-1] = (mono[-1][0], mono[-1][1], t0 - mono[-1][0])
        mono.append((t0, p, d))
    return mono, 1.0

def zapis_noty(pc_okt, kluch):
    p = pc_okt
    bukva, acc = KLUCHI[kluch][p % 12]
    okt = p // 12 - 1
    # буква задаёт свой pc; октаву берём по букве, а не по pc (Cb/B# не встречаются)
    if okt >= 5: zap = bukva.lower() + "'" * (okt - 5)
    else:        zap = bukva + ',' * (4 - okt)
    return acc + zap

def chitat_akkordy(put):
    akk = []
    for s in open(put, encoding='utf-8'):
        ch = s.split()
        if len(ch) >= 3:
            akk.append((float(ch[0]), float(ch[1]), ch[2]))
    return akk

def akkord_v_abc(imya):
    if imya in ('N', 'X'): return None
    t, _, vid = imya.partition(':')
    t = t.replace('b', 'b').replace('#', '#')
    karta = {'maj':'', 'min':'m', 'maj7':'maj7', 'min7':'m7', '7':'7', 'dim':'dim',
             'aug':'aug', 'sus4':'sus4', 'maj6':'6', 'min6':'m6', 'hdim7':'m7b5',
             'dim7':'dim7', 'minmaj7':'mmaj7', 'maj9':'maj9', 'min9':'m9', '9':'9'}
    vid = vid.split('/')[0]
    return t + karta.get(vid, '')

def main():
    p = argparse.ArgumentParser()
    p.add_argument('melodiya'); p.add_argument('--out', required=True)
    p.add_argument('--ins'); p.add_argument('--akkordy')
    p.add_argument('--sdvig', type=int, default=0)
    p.add_argument('--rastyazhka', type=float, default=1.0)
    p.add_argument('--metr', default='2/4'); p.add_argument('--temp', type=float, default=56)
    p.add_argument('--kluch', default='Db'); p.add_argument('--taktov-v-stroke', type=int, default=4)
    p.add_argument('--edinica', type=int, default=32)      # L:1/32
    p.add_argument('--akkordy-masshtab', type=float, default=1.0,
                   help='во сколько раз время оригинала (откуда аккорды) длиннее партитуры')
    a = p.parse_args()

    chislitel, znamenatel = (int(x) for x in a.metr.split('/'))
    ed_v_dole = a.edinica // znamenatel * (1 if znamenatel == 4 else 1)   # 1/32 в четверти = 8
    ed_v_dole = a.edinica // 4
    ed_v_takte = ed_v_dole * chislitel
    dolya_sek = 60.0 / a.temp
    ed_sek = dolya_sek / ed_v_dole

    mel, _ = noty_iz_midi(a.melodiya, a.sdvig)
    if not mel: sys.exit('в мелодии нет нот')
    akk = chitat_akkordy(a.akkordy) if a.akkordy else []

    # время -> единицы сетки, с растяжкой
    sobr = []
    for t0, vys, dl in mel:
        n0 = round(t0 * a.rastyazhka * ed_v_dole)
        dn = max(1, round(dl * a.rastyazhka * ed_v_dole))
        sobr.append([n0, dn, vys])
    # не допускаем наложений после квантования
    for i in range(len(sobr) - 1):
        if sobr[i][0] + sobr[i][1] > sobr[i+1][0]:
            sobr[i][1] = max(1, sobr[i+1][0] - sobr[i][0])
    vsego_ed = sobr[-1][0] + sobr[-1][1]
    taktov = -(-vsego_ed // ed_v_takte)

    # раскладка по тактам
    takty = [[] for _ in range(taktov)]
    for n0, dn, vys in sobr:
        t_i = n0 // ed_v_takte
        takty[t_i].append((n0 - t_i * ed_v_takte, dn, vys))

    def takt_v_abc(nomer, soderzh):
        poz, out = 0, ''
        nachalo_sek = nomer * ed_v_takte * ed_sek * a.akkordy_masshtab
        im = next((akkord_v_abc(n) for s, e, n in akk if s <= nachalo_sek < e), None) if akk else None
        if im: out += f'"{im}"'
        for off, dn, vys in soderzh:
            if off > poz:
                pauza = off - poz
                out += f'z{pauza if pauza > 1 else ""}'
                poz = off
            ostatok = min(dn, ed_v_takte - poz)
            if ostatok <= 0: continue
            out += zapis_noty(vys, a.kluch) + (str(ostatok) if ostatok > 1 else '')
            poz += ostatok
        if poz < ed_v_takte:
            pauza = ed_v_takte - poz
            out += f'z{pauza if pauza > 1 else ""}'
        return out

    stroki = [f'X:1', 'T:', f'M:{a.metr}', f'L:1/{a.edinica}', f'Q:1/4={a.temp:g}',
              'V: Vocal clef=treble name="Vocal Melody" snm="Vocal"',
              'V: Ins clef=treble name="Ins Melody" snm="Inst."', f'K:{a.kluch}']
    n = a.taktov_v_stroke
    for i in range(0, taktov, n):
        gruppa = [takt_v_abc(j, takty[j]) for j in range(i, min(i + n, taktov))]
        stroki += ['V: Vocal', '|'.join(gruppa) + '|', 'V: Ins', f'Z{len(gruppa)}|']
    open(a.out, 'w', encoding='utf-8').write('\n'.join(stroki) + '\n')

    # проверка: читаем записанное обратно и сверяем высоты
    import re
    NOTA = re.compile(r"([\^_=]*)([A-Ga-g])([',]*)")
    proch = []
    golos = None
    for s in open(a.out, encoding='utf-8'):
        s = s.rstrip('\n')
        if s.startswith('V:'): golos = s.split()[1] if len(s.split()) > 1 else golos; continue
        if not s or s[1:2] == ':' or s.startswith('%') or s.startswith('K:'): continue
        if golos != 'Vocal': continue
        for acc, b, zn in NOTA.findall(re.sub(r'"[^"]*"', '', s)):
            okt = (4 if b.isupper() else 5) + zn.count("'") - zn.count(',')
            pc = PC_BUKVY[b.upper()]
            if acc == '': pc += (-1 if KLUCHI[a.kluch][(pc - 1) % 12][0] == b.upper()
                                 and KLUCHI[a.kluch][(pc - 1) % 12][1] == '' else 0)
            elif acc == '_': pc -= 1
            elif acc == '^': pc += 1
            proch.append((okt + 1) * 12 + pc)
    ishod = [v for _, _, v in sobr]
    rash = sum(1 for x, y in zip(ishod, proch) if x != y)
    print(f'нот записано: {len(sobr)} (в MIDI {len(mel)}), тактов {taktov}, '
          f'длина {taktov * ed_v_takte * ed_sek:.1f} с')
    print(f'сверка высот при обратном чтении: прочитано {len(proch)}, расхождений {rash}')
    if akk: print(f'аккордов подставлено: {sum(1 for s in open(a.out) if chr(34) in s)}')

main()
