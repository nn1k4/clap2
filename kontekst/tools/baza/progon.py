#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""МАССОВЫЙ ПРОХОД БАЗЫ — драйвер. Решения Laimis 03.11.2026 (память massovyy-prohod-bazy):
собрать о каждом треке всё, что умеют приборы и головы, БЕЗ генерации (YuE2/Treblo/Suno — только
когда Laimis сам возьмётся за трек). Регламент для агента: BAZA_PROHOD.md

    python3 tools/baza/progon.py spisok                 # построить SPISOK.json
    python3 tools/baza/progon.py cpu   --n 10           # тяжёлые шаги, трек за треком
    python3 tools/baza/progon.py kvoty --n 10 [--zhdat] # Flamingo и Gemini (сеть, лимиты)
    python3 tools/baza/progon.py status                 # что сделано, что ждёт квоты, что ждёт агента

Два процесса можно запускать одновременно: `cpu` тяжёлый (MuScriptor large съедает ~11 ГБ —
всю память WSL, поэтому тяжёлые шаги строго по одному), `kvoty` лёгкий — сеть. Каждый шаг пишет
свой файл-отметку baza/<трек>/.shagi/<шаг>.json, общего файла состояния нет — гонки нет.

Шаг сделан, когда есть отметка со статусом "gotovo" И его выходные файлы на месте. Упавший шаг
не повторяется тем же способом без изменения причины (AGENTS: доказательный контракт) — повтор
только с --povtor. Квота кончилась — шаг "zhdet_kvoty", драйвер идёт дальше по трекам.
"""
import argparse, glob, hashlib, json, os, re, shutil, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arbitr      # 13.11.2026: без него драйвер не работает (ревью: ImportError не должен превращаться в «голос есть»)

# Пути переопределяются переменными окружения (Kaggle, 05.11.2026); по умолчанию — домашние.
KOREN = os.environ.get('CLAP2_KOREN', 'clap2')
BAZA = os.environ.get('CLAP2_BAZA') or os.path.join(KOREN, 'baza')
AN = os.environ.get('CLAP2_AN') or os.path.join(KOREN, 'tools', 'analysis')
SPISOK = os.environ.get('CLAP2_SPISOK') or os.path.join(BAZA, 'SPISOK.json')
PY = sys.executable
SS2_PY = os.environ.get('CLAP2_SS2_PY') or os.path.join(KOREN, 'env', 'sheetsage2', '.venv', 'bin', 'python')
UVR = os.environ.get('CLAP2_UVR', 'audio-separator')
UVR_MODELI = os.environ.get('CLAP2_UVR_MODELI') or os.path.join(KOREN, 'env', 'models', 'audio-separator')
MUSCRIPTOR_DEVICE = os.environ.get('CLAP2_MUSCRIPTOR_DEVICE', 'cpu')
HF_STATE = os.path.join(KOREN, 'env', 'hf_quota_state.json')
GEM_STATE = os.path.join(KOREN, 'env', 'gemini_quota_state.json')
# Порог «в треке есть голос» для шагов, которые имеют смысл только на голосе (MuScriptor по
# вокальному стему, crepe, Gemini). Доля энергии вокального стема UVR в сумме двух стемов, %.
# Инструментальный трек даёт в вокальный стем 1–3 % утечек. Порог низкий намеренно: лучше лишний
# прогон, чем пропущенный голос (Laimis: «собрать как можно больше»).
POROG_GOLOSA = 5.0


# ───────────────────────── общие мелочи ─────────────────────────
def win2wsl(p):
    if re.match(r'^[A-Za-z]:\\', p):
        return '<путь>' + p[0].lower() + p[2:].replace('\\', '/')
    return p

def slug(s):
    s = s.lower()
    s = re.sub(r'\[.*?\]|\(.*?\)', '', s)
    s = re.sub(r'[^a-z0-9а-яёāčēģīķļņšūž]+', '_', s).strip('_')
    return s[:60]

def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()

def sejchas():
    return time.strftime('%Y-%m-%dT%H:%M:%S')

def zapusk(cmd, log, env=None, timeout=None, cwd=None):
    """Подпроцесс с логом в файл. Возвращает (код, секунд)."""
    t0 = time.time()
    with open(log, 'a', encoding='utf-8') as f:
        f.write('\n### %s\n### %s\n' % (sejchas(), ' '.join(map(str, cmd))))
        f.flush()
        try:
            r = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT, env=env, timeout=timeout, cwd=cwd)
            kod = r.returncode
        except subprocess.TimeoutExpired:
            f.write('\n### ТАЙМ-АУТ %s с\n' % timeout); kod = -9
    return kod, round(time.time() - t0, 1)


class Trek:
    def __init__(self, z):
        self.z = z
        self.d = os.path.join(BAZA, z['papka'])
        self.tmp = os.path.join(self.d, '_tmp')
        self.work = os.path.join(self.tmp, 'fa')            # FULL_ANALYSIS_WORK
        self.wav = os.path.join(self.tmp, 'trek.wav')       # единый вход всех приборов
        self.shagi = os.path.join(self.d, '.shagi')
        self.log = os.path.join(self.d, 'progon.log')
        for p in (self.d, self.tmp, self.shagi): os.makedirs(p, exist_ok=True)

    # отметки шагов
    def otmetka(self, shag):
        p = os.path.join(self.shagi, shag + '.json')
        try: return json.load(open(p, encoding='utf-8'))
        except Exception: return None

    def otmetit(self, shag, status, **kw):
        z = {'shag': shag, 'status': status, 'kogda': sejchas()}; z.update(kw)
        json.dump(z, open(os.path.join(self.shagi, shag + '.json'), 'w', encoding='utf-8'),
                  ensure_ascii=False, indent=1)
        print('  [%s] %-18s %s %s' % (self.z['papka'][:34], shag, status,
              ' '.join('%s=%s' % (k, v) for k, v in kw.items() if k in ('sek', 'prichina'))), flush=True)

    # пути стемов
    def stem4(self, s): return os.path.join(self.work, 'demucs_out', 'htdemucs', 'trek', s + '.wav')
    def stem6_dir(self): return os.path.join(self.work, 'demucs6_out', 'htdemucs_6s')
    def stem6(self, s): return os.path.join(self.stem6_dir(), 'trek', s + '.wav')
    def uvr(self, tag):
        f = glob.glob(os.path.join(self.work, 'sep', '*(' + tag + ')*.wav'))
        return f[0] if f else None


# ───────────────────────── шаги ─────────────────────────
def s_istochnik(t):
    src = t.z['put_wsl']
    if not os.path.exists(src): raise RuntimeError('нет файла-источника: ' + src)
    info = os.path.join(t.d, 'istochnik.json')
    if not os.path.exists(info):
        r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of',
                            'default=nw=1:nk=1', src], capture_output=True, text=True)
        json.dump({'rank': t.z['rank'], 'nazvanie': t.z['nazvanie'], 'put': t.z['put'],
                   'sha256': sha256(src), 'dlitelnost_s': round(float(r.stdout.strip() or 0), 2),
                   'per_track': t.z.get('per_track')},
                  open(info, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return [info]

def podgotovit_wav(t):
    """Единый вход для всех приборов — 44.1 кГц стерео WAV. Временный: убирается в конце."""
    if not os.path.exists(t.wav):
        r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', t.z['put_wsl'], '-vn', '-ac', '2',
                            '-ar', '44100', t.wav], capture_output=True, text=True)
        if r.returncode: raise RuntimeError('ffmpeg: ' + r.stderr[-300:])

def podgotovit_stemy(t):
    """Стемы временные: если уборка их уже стёрла, а шагу они нужны, — сделать заново."""
    podgotovit_wav(t)
    if not os.path.exists(t.stem4('vocals')):
        zapusk([PY, '-m', 'demucs', '-n', 'htdemucs', '-o', os.path.join(t.work, 'demucs_out'), t.wav], t.log)
    if not os.path.exists(t.stem6('vocals')):
        zapusk([PY, '-m', 'demucs', '-n', 'htdemucs_6s', '-o', os.path.join(t.work, 'demucs6_out'), t.wav], t.log)
    if not t.uvr('Vocals'):
        os.makedirs(UVR_MODELI, exist_ok=True)
        zapusk([UVR, t.wav, '-m', 'UVR-MDX-NET-Voc_FT.onnx', '--output_dir', os.path.join(t.work, 'sep'),
                '--output_format', 'WAV', '--model_file_dir', UVR_MODELI], t.log)
    nehvataet = [p for p in (t.stem4('vocals'), t.stem6('vocals'), t.uvr('Vocals')) if not p or not os.path.exists(p)]
    if nehvataet: raise RuntimeError('стемы не получились, см. progon.log')

def s_stemy(t):
    """Доли энергии и полосы по всем трём разделителям — тот же расчёт, что на Largo (STEMS_ALL)."""
    podgotovit_stemy(t)
    import numpy as np, soundfile as sf
    def an(p):
        x, sr = sf.read(p, dtype='float32', always_2d=True); m = x.mean(1)
        e = float((m ** 2).sum()); X = np.abs(np.fft.rfft(m)) ** 2; f = np.fft.rfftfreq(len(m), 1 / sr)
        pol = {'<80': (0, 80), '80-250': (80, 250), '250-800': (250, 800), '800-3k': (800, 3000), '>3k': (3000, 1e9)}
        b = {k: float(X[(f >= a) & (f < c)].sum()) for k, (a, c) in pol.items()}; tot = sum(b.values()) or 1
        fr = int(sr * 0.05); r = np.sqrt(np.array([np.mean(m[i:i + fr] ** 2) for i in range(0, len(m) - fr, fr)]))
        return e, {k: round(100 * v / tot, 1) for k, v in b.items()}, round(100 * float((r > 0.1 * r.max()).mean()), 1)
    out = {}
    for imya, pat in [('htdemucs_4', os.path.join(t.work, 'demucs_out', 'htdemucs', 'trek', '*.wav')),
                      ('htdemucs_6s', os.path.join(t.stem6_dir(), 'trek', '*.wav')),
                      ('uvr_mdx_voc_ft', os.path.join(t.work, 'sep', '*.wav'))]:
        rs = {os.path.basename(p): an(p) for p in sorted(glob.glob(pat))}
        tot = sum(r[0] for r in rs.values()) or 1
        out[imya] = {k: {'dolya_energii_proc': round(100 * r[0] / tot, 2), 'polosy_proc': r[1],
                         'zvuchit_proc_porog0.1': r[2]} for k, r in rs.items()}
    uv = out['uvr_mdx_voc_ft']
    vok = next((v['dolya_energii_proc'] for k, v in uv.items() if '(Vocals)' in k), 0.0)
    out['_golos'] = {'dolya_vokala_uvr_proc': vok, 'porog_proc': POROG_GOLOSA, 'est_golos': vok >= POROG_GOLOSA,
                     'VNIMANIE': 'est_golos здесь — ответ одного UVR (до 13.11.2026 решал он один). Решение '
                                 'выносит голосование четырёх судей: tools/baza/arbitr.py golos().',
                     'OSTOROZHNO': 'demucs режет по артикуляции: тянущийся голос уходит в bass/guitar/other '
                                   '(Largo, 03.11.2026). Доли — не состав оркестра.'}
    p = os.path.join(t.d, 'stemy.json')
    json.dump(out, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return [p]

def est_golos(t):
    """13.11.2026: голос есть/нет решают четыре судьи (UVR, vocals htdemucs_6s, голова Essentia voice,
    Flamingo — сколько из них уже измерено), а не один порог UVR 5 %: тот давал ложное «нет голоса»
    у 18 из 52 «безголосых» (Niagara 4.02 % UVR при 21 % у htdemucs_6s)."""
    # Ревью 13.11.2026: на Kaggle нет файлов Flamingo (он идёт дома), и голоса, найденные с его помощью, там бы снова
    # «пропали». Домашнее решение приходит в записи списка партии (поле est_golos_dom, sobrat_analiz.py).
    if t.z.get('est_golos_dom') is True: return True
    try:
        return arbitr.golos(t.d)['est_golos']
    except (OSError, ValueError, KeyError, TypeError): return True    # ошибки чтения данных — не отсекать голос

SHAGI_GOLOSA = ('crepe', 'muscriptor_vokal', 'gemini')      # пропускаются, когда голоса нет

def s_full_analysis(t):
    podgotovit_stemy(t)
    # find_stems в full_analysis ищет UVR как *.wav в WORK/sep и demucs4 в WORK/demucs_out/htdemucs/<имя>
    env = dict(os.environ, FULL_ANALYSIS_WORK=t.work)
    out = os.path.join(t.d, 'full_analysis.json')
    kod, sek = zapusk([PY, os.path.join(AN, 'full_analysis.py'), t.wav, '--role', 'исходник',
                       '--flamingo-otdelno', os.path.join(t.d, 'flamingo', 'standart_SVERKA.json'),
                       '--out', out], t.log, env=env, timeout=3 * 3600)
    if kod or not os.path.exists(out): raise RuntimeError('full_analysis код %s' % kod)
    return [out]

def prostoj(imya, skript, argi_fn, vyhod):
    """Шаг «скрипт → один json». argi_fn(t) даёт аргументы."""
    def f(t):
        podgotovit_stemy(t)
        out = os.path.join(t.d, vyhod)
        kod, sek = zapusk([PY, os.path.join(AN, skript)] + argi_fn(t, out), t.log, timeout=2 * 3600)
        if kod or not os.path.exists(out): raise RuntimeError('%s код %s' % (skript, kod))
        return [out]
    f.__name__ = 's_' + imya
    return f

s_opisanie = prostoj('opisanie', 'opisanie.py', lambda t, o: ['--out', o, t.wav], 'opisanie.json')
s_logika = prostoj('logika', 'melodicheskaya_logika.py', lambda t, o: ['--out', o, t.wav], 'melodicheskaya_logika.json')
s_pianino = prostoj('pianino', 'pianino_i_sloi.py',
                    lambda t, o: ['--stems', t.stem6_dir(), '--out', o, 'trek=' + t.wav], 'pianino_i_sloi.json')
s_pereklichka = prostoj('pereklichka', 'pereklichka.py',
                        lambda t, o: ['--stems', t.stem6_dir(), '--out', o, 'trek'], 'pereklichka.json')

def s_puls(t):
    podgotovit_wav(t)
    out = os.path.join(t.d, 'puls_i_roli.txt')
    r = subprocess.run([PY, os.path.join(AN, 'puls_i_roli.py'), t.wav], capture_output=True, text=True, timeout=3600)
    open(out, 'w', encoding='utf-8').write(r.stdout + ('\n--- stderr ---\n' + r.stderr[-1500:] if r.returncode else ''))
    if r.returncode: raise RuntimeError('puls_i_roli код %s' % r.returncode)
    return [out]

def s_sheetsage2(t):
    podgotovit_wav(t)
    out = os.path.join(t.d, 'sheetsage2')
    kod, sek = zapusk([SS2_PY, os.path.join(AN, 'sheetsage2.py'), t.wav, '--out', out], t.log, timeout=3 * 3600)
    if kod or not os.path.exists(os.path.join(out, 'score.abc')): raise RuntimeError('sheetsage2 код %s' % kod)
    return [os.path.join(out, 'score.abc')]

def muscriptor(t, vhod, imya):
    os.makedirs(os.path.join(t.d, 'muscriptor'), exist_ok=True)
    out = os.path.join(t.d, 'muscriptor', imya)
    # Только large — решение Laimis 03.11.2026. Без --quantize: квантование делаем своими
    # приборами по сетке beat_this; сырые времена нужны для сверки.
    kod, sek = zapusk(['/usr/bin/time', '-v', 'uvx', '--python', '3.12', 'muscriptor', 'transcribe', vhod,
                       '-m', 'large', '-d', MUSCRIPTOR_DEVICE, '-f', 'midi', '-o', out], t.log, timeout=4 * 3600)
    if kod or not os.path.exists(out): raise RuntimeError('muscriptor код %s' % kod)
    return [out]

def s_muscriptor_smes(t):
    podgotovit_wav(t)
    return muscriptor(t, t.wav, 'smes_large.mid')

def s_muscriptor_vokal(t):
    if not est_golos(t): return 'propushcheno'
    podgotovit_stemy(t)
    return muscriptor(t, t.uvr('Vocals'), 'vokal_large.mid')

def s_crepe(t):
    if not est_golos(t): return 'propushcheno'
    podgotovit_stemy(t)
    d = os.path.join(t.d, 'crepe'); os.makedirs(d, exist_ok=True)
    out = os.path.join(d, 'melodiya.mid')
    kod, sek = zapusk([PY, os.path.join(AN, 'melodiya_iz_zvuka.py'), t.uvr('Vocals'), '--out', out,
                       '--f0-out', os.path.join(d, 'f0.npz')], t.log, timeout=3 * 3600)
    if kod or not os.path.exists(out): raise RuntimeError('melodiya_iz_zvuka код %s' % kod)
    return [out]

def s_dvizhenie(t):
    """Кривая движения (10.11.2026): атаки в фактуре и громкость по 10-секундным окнам по смеси, а если стемы
    ещё на месте (Kaggle, до uborka) — то и по каждому стему. Дома для старых треков — только по смеси."""
    audio = t.wav if os.path.exists(t.wav) else t.z['put_wsl']
    stemy = os.path.dirname(t.stem4('vocals'))
    cmd = [PY, os.path.join(AN, 'dvizhenie.py'), audio, '--out', os.path.join(t.d, 'dvizhenie.json')]
    if os.path.exists(t.stem4('vocals')): cmd += ['--stemy', stemy]
    kod, sek = zapusk(cmd, t.log, timeout=1800)
    if kod or not os.path.exists(os.path.join(t.d, 'dvizhenie.json')): raise RuntimeError('dvizhenie код %s' % kod)
    return [os.path.join(t.d, 'dvizhenie.json')]

def s_sloi(t):
    """Слои во времени (13.11.2026): кривая каждого стема окнами 1 с и события «вход / уход слоя».
    Идёт ДО uborka; если стемы уже стёрты (все треки до ремонта) — podgotovit_stemy делит заново."""
    podgotovit_stemy(t)
    out = os.path.join(t.d, 'sloi.json')
    cmd = [PY, os.path.join(AN, 'sloi.py'), os.path.join(t.stem6_dir(), 'trek'), '--out', out]
    if t.uvr('Vocals'): cmd += ['--uvr', t.uvr('Vocals')]
    kod, sek = zapusk(cmd, t.log, timeout=1800)
    if kod or not os.path.exists(out): raise RuntimeError('sloi код %s' % kod)
    return [out]

def s_sverka_not(t):
    """Доверие к мелодии: согласие свидетелей по ИНТЕРВАЛАМ (тональность и октава не мешают).
    Свидетели: SheetSage2 melody_vocal (или melody.mid), верхний голос MuScriptor по вокалу,
    crepe. Найденная партитура (.mxl/.mid из сети) — эталон; кладёт её агент в partitura/."""
    sys.path.insert(0, AN)
    import difflib, mido
    def noty(p):
        m = mido.MidiFile(p); tempo = 500000; tt = 0.0; on = []
        for msg in mido.merge_tracks(m.tracks):
            tt += mido.tick2second(msg.time, m.ticks_per_beat, tempo)
            if msg.type == 'set_tempo': tempo = msg.tempo
            if msg.type == 'note_on' and msg.velocity > 0 and getattr(msg, 'channel', 0) != 9: on.append((tt, msg.note))
        on.sort(); return on
    def verh(on, okno=0.05):
        out = []
        for tt, n in on:
            if out and tt - out[-1][0] < okno:
                if n > out[-1][1]: out[-1] = (out[-1][0], n)
            else: out.append((tt, n))
        return out
    svid = {}
    ss = os.path.join(t.d, 'sheetsage2')
    # 13.11.2026: брался первый СУЩЕСТВУЮЩИЙ файл, даже пустой. У инструментальных вещей melody_vocal.mid есть,
    # но нот в нём 0, и до melody.mid (400–1000 нот) дело не доходило — у 24 треков SheetSage2 выпадал из сверки.
    for f in ('melody_vocal.mid', 'melody.mid'):
        if os.path.exists(os.path.join(ss, f)):
            n = verh(noty(os.path.join(ss, f)))
            if len(n) >= 8: svid['sheetsage2'] = n; svid_ss2_fajl = f; break
    if os.path.exists(os.path.join(t.d, 'muscriptor', 'vokal_large.mid')):
        svid['muscriptor_vokal_verh'] = verh(noty(os.path.join(t.d, 'muscriptor', 'vokal_large.mid')))
    if os.path.exists(os.path.join(t.d, 'crepe', 'melodiya.mid')):
        svid['crepe'] = verh(noty(os.path.join(t.d, 'crepe', 'melodiya.mid')))
    # Трек без голоса: crepe и MuScriptor по вокалу не гоняются, и SheetSage2 оставался единственным
    # свидетелем — сверять не с чем, доверие всегда «очень низкое». Вторым свидетелем идёт верхний голос
    # MuScriptor по смеси (у инструментальной вещи мелодия обычно сверху). Найдено 04.11.2026.
    # 13.11.2026: условие — «нет ни одного свидетеля по голосу», а не «голоса нет»: у треков, где голосование
    # нашло голос, crepe и MuScriptor по вокалу ещё не гонялись, и без этого свидетеля доверие падало.
    if not any(k in svid for k in ('crepe', 'muscriptor_vokal_verh')) and os.path.exists(os.path.join(t.d, 'muscriptor', 'smes_large.mid')):
        svid['muscriptor_smes_verh'] = verh(noty(os.path.join(t.d, 'muscriptor', 'smes_large.mid')))
    for f in sorted(glob.glob(os.path.join(t.d, 'partitura', '*.mid'))):
        svid['partitura:' + os.path.basename(f)] = verh(noty(f))
    # Калибровка 08.11.2026 (baza/KALIBROVKA_130.md): длинные цепочки повторов одной ноты давали ложные
    # «подтверждения» на нотах чужих треков (MuScriptor 8.2–8.6 % пар, SheetSage2/CREPE 0.9 %). Перед сравнением
    # повторы одной ноты схлопываются (ложных 0 из 847). Сырой процент сохраняется полем proc_syroj.
    def sxlop(on):
        out = []
        for x in on:
            if not out or x[1] != out[-1][1]: out.append(x)
        return out
    def interv(on): return [b[1] - a[1] for a, b in zip(on, on[1:])]
    imena = list(svid); pary = {}
    for i in range(len(imena)):
        for j in range(i + 1, len(imena)):
            ra, rb = interv(svid[imena[i]]), interv(svid[imena[j]])
            a, b = interv(sxlop(svid[imena[i]])), interv(sxlop(svid[imena[j]]))
            if not a or not b: continue
            sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
            bloki = sm.get_matching_blocks()
            sovp = sum(bl.size for bl in bloki)
            sr = sum(bl.size for bl in difflib.SequenceMatcher(None, ra, rb, autojunk=False).get_matching_blocks()) if ra and rb else 0
            pary['%s <путь> %s' % (imena[i], imena[j])] = {'sovpalo_intervalov': sovp,
                'dlinnejshij_kusok': max([bl.size for bl in bloki] or [0]),
                'iz': min(len(a), len(b)), 'proc': round(100 * sovp / max(1, min(len(a), len(b))), 1),
                'proc_syroj': round(100 * sr / max(1, min(len(ra), len(rb))), 1) if ra and rb else 0}
    # ДОВЕРИЕ МЕРИТСЯ, А НЕ НАЗНАЧАЕТСЯ (Laimis 04.11.2026): ноты, которые удаётся найти, бывают другой
    # версией, аранжировкой или импровизацией — в них есть мелодия, но не обязательно эта запись. Поэтому
    # найденная партитура — тоже свидетель. Высокое доверие она получает, только если её подтверждает
    # сама запись (свидетели со звука) или вторая независимая партитура.
    # Порог: случайные совпадения двух разных мелодий ERA дали 16 % (Enae Volare против Ameno, 04.11.2026);
    # одна мелодия в двух разных аранжировках — 95 % (Ameno SATB против Dorime для гитар).
    zvuk = [k for k in imena if not k.startswith('partitura:')]
    part = [k for k in imena if k.startswith('partitura:')]
    def para(a, b):
        return pary.get('%s <путь> %s' % (a, b)) or pary.get('%s <путь> %s' % (b, a)) or {}
    ocenka_partitur = {}
    for pk in part:
        # Найденные MIDI/ноты бывают некачественными и подписанными не тем (Laimis 04.11.2026), а кандидатов
        # от одного MIDI до 12 — одна дорожка может набрать процент случайно. Поэтому кроме процента нужен
        # длинный совпавший кусок подряд: у случайно похожих мелодий он короткий (Enae Volare <путь> Ameno: 5),
        # у одной мелодии в разных аранжировках — длинный (Ameno <путь> Dorime: 72). Порог — 12 интервалов.
        def zachet(pp): return pp.get('proc', 0) if pp.get('dlinnejshij_kusok', 0) >= 12 else min(pp.get('proc', 0), 34.9)
        # 08.11.2026: MuScriptor не подтверждает партитуру один (его ложных совпадений в 9 раз больше) —
        # подтверждают SheetSage2 или CREPE; короче 30 интервалов — не подтверждается вовсе (фрагмент).
        zvuk_podtv = [z for z in zvuk if not z.startswith('muscriptor')]
        n_int = len(interv(sxlop(svid[pk])))
        n_ss2 = len(svid.get('sheetsage2', []))
        fragment = n_int < 30 or (n_ss2 and len(svid[pk]) < n_ss2 / 2)
        so_zvukom = 0 if n_int < 30 else max([zachet(para(pk, z)) for z in zvuk_podtv] or [0])
        so_muscriptor = max([para(pk, z).get('proc', 0) for z in zvuk if z.startswith('muscriptor')] or [0])
        so_zvukom_syroj = max([para(pk, z).get('proc', 0) for z in zvuk] or [0])
        # ревью 13.11.2026: дорожки одного MIDI (ПРЕФИКС_d01, _d02 …) друг другу не «вторая партитура»
        s_partituroj = max([zachet(para(pk, q)) for q in part if q != pk and not arbitr.odin_istochnik(pk, q)] or [0])
        if so_zvukom >= 50: v = 'подтверждена записью'
        elif so_zvukom >= 35: v = 'похожа частично — вероятно, та же мелодия в другой версии'
        elif zvuk: v = 'не сходится с записью — другая версия или другая вещь'
        else: v = 'сверить не с чем (нет свидетелей со звука)'
        if fragment and v == 'подтверждена записью': v = 'подтверждена записью (фрагмент: нот меньше половины SheetSage2)'
        ocenka_partitur[pk] = {'s_zapisyu_proc': so_zvukom, 's_zapisyu_proc_bez_proverki_kuska': so_zvukom_syroj,
                               'so_muscriptor_proc_spravka': so_muscriptor, 'intervalov': n_int, 'fragment': bool(fragment),
                               's_drugoj_partituroj_proc': s_partituroj, 'vyvod': v}
    luchshee_zvuk = max([para(a, b).get('proc', 0) for i, a in enumerate(zvuk) for b in zvuk[i + 1:]] or [0])
    # несколько кандидатов (скрипки I / гобои / скрипки II; две гитары) — первой идёт та, что ближе к записи
    podtv = sorted((k for k, v in ocenka_partitur.items() if v['vyvod'].startswith('подтверждена записью') and not v['fragment']),
                   key=lambda k: -ocenka_partitur[k]['s_zapisyu_proc'])
    dve_partitury = any(v['s_drugoj_partituroj_proc'] >= 60 for v in ocenka_partitur.values())
    if podtv and dve_partitury: doverie = 'высокое: партитура подтверждена записью и второй партитурой'
    elif podtv: doverie = 'высокое: партитура подтверждена записью'
    elif dve_partitury and not zvuk: doverie = 'среднее: две партитуры согласны между собой; со звуком ещё не сверено'
    elif dve_partitury: doverie = 'среднее: две партитуры согласны между собой, запись их не подтвердила'
    elif luchshee_zvuk >= 60: doverie = 'среднее: два свидетеля со звука согласны ≥60 %, ухом не проверено'
    elif luchshee_zvuk >= 35: doverie = 'низкое: свидетели согласны 35–60 %, черновик'
    else: doverie = 'очень низкое: свидетели расходятся, черновик — ждёт уха'
    out = os.path.join(t.d, 'sverka_not.json')
    json.dump({'sheetsage2_fajl': locals().get('svid_ss2_fajl'), 'svideteli': {k: {'not': len(v), 'diapazon_midi': [min(n for _, n in v), max(n for _, n in v)] if v else None,
                                 'mediana_midi': sorted(n for _, n in v)[len(v) // 2] if v else None}
                             for k, v in svid.items()},
               'pary': pary, 'partitury': ocenka_partitur,
               'partitura_dlya_melodii': podtv[0].split(':', 1)[1] if podtv else None, 'doverie': doverie,
               'NAPOMINANIE': 'Largo 03.11.2026: MuScriptor и SheetSage2 сошлись на 36 % интервалов, а '
                              'мелодию поймало только ухо. Согласие свидетелей — не доказательство.'},
              open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return [out]

def s_uborka(t):
    """Стемы и WAV — временные (~1 ГБ на трек; на диске 223 ГБ на 2562 трека не хватит).
    Остаются JSON, MIDI, ABC, тексты. Нужны снова — podgotovit_stemy сделает заново."""
    razmer = sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(t.tmp) for f in fs)
    shutil.rmtree(t.tmp, ignore_errors=True); os.makedirs(t.tmp, exist_ok=True)
    return {'osvobozhdeno_mb': round(razmer / 1e6, 1)}

# ── шаги на квотах (сеть) ──
def mp3_dlya_seti(t, imya):
    p = os.path.join(t.d, '_set_' + imya + '.mp3')
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', t.z['put_wsl'], '-vn', '-ac', '2', '-ar', '44100',
                        '-b:a', '192k', p], capture_output=True, text=True)
    if r.returncode: raise RuntimeError('ffmpeg: ' + r.stderr[-300:])
    return p

def s_flamingo(t):
    """Обе модели одним промптом (DEC_flamingo_two_models_always_compare_20260917). Свои вопросы
    агента — отдельный шаг агента (flamingo_voprosy), после того как приборы всё измерили."""
    d = os.path.join(t.d, 'flamingo'); os.makedirs(d, exist_ok=True)
    mp3 = mp3_dlya_seti(t, 'flamingo')
    try:
        zad = os.path.join(d, 'zadanie.json'); json.dump({'trek': mp3}, open(zad, 'w'))
        log = os.path.join(d, 'flamingo.log')
        kod, sek = zapusk([PY, os.path.join(AN, 'flamingo.py'), zad, '--out', os.path.join(d, 'standart.json'),
                           '--space', 'обе'], log, cwd=AN, timeout=3600)
        txt = open(log, encoding='utf-8', errors='replace').read()
        gotovo = []
        for m in ('music_flamingo', 'audio_flamingo_next'):
            f = os.path.join(d, 'standart_%s.json' % m)
            try:
                if 'trek' in json.load(open(f, encoding='utf-8')): gotovo.append(f)
            except Exception: pass
        if len(gotovo) == 2: return gotovo
        if 'ВСЕ КЛЮЧИ ИСЧЕРПАНЫ' in txt[-3000:]: return 'kvota'
        raise RuntimeError('flamingo: готово %d из 2 моделей, см. %s' % (len(gotovo), log))
    finally:
        try: os.remove(mp3)
        except OSError: pass

def s_gemini(t):
    if not est_golos(t): return 'propushcheno'
    d = os.path.join(t.d, 'gemini')
    kod, sek = zapusk([PY, os.path.join(KOREN, 'tools', 'baza', 'gemini_slova.py'), t.z['put_wsl'],
                       '--vyhod', d], t.log, timeout=1800)
    if kod == 3: return 'kvota'
    fs = sorted(glob.glob(os.path.join(d, 'out_t*.txt')))
    if kod or len(fs) < 2: raise RuntimeError('gemini код %s, проходов %d' % (kod, len(fs)))
    return fs

def s_svodka(t):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import svodka_treka
    return [svodka_treka.sobrat(t.d)]


# порядок важен: тяжёлое и независимое от квот — сначала
SHAGI_CPU = [('istochnik', s_istochnik), ('stemy', s_stemy), ('full_analysis', s_full_analysis),
             ('opisanie', s_opisanie), ('logika', s_logika), ('pianino', s_pianino),
             ('pereklichka', s_pereklichka), ('puls', s_puls), ('sheetsage2', s_sheetsage2),
             ('crepe', s_crepe), ('muscriptor_vokal', s_muscriptor_vokal),
             ('muscriptor_smes', s_muscriptor_smes), ('dvizhenie', s_dvizhenie), ('sloi', s_sloi),
             ('sverka_not', s_sverka_not)]
# uborka (стирает стемы) выполняется в cmd_cpu только ПОСЛЕ всех шагов SHAGI_CPU — dvizhenie и sloi успевают.
SHAGI_KVOTY = [('flamingo', s_flamingo), ('gemini', s_gemini)]
SHAGI_AGENTA = {
    'flamingo_voprosy': 'свои вопросы обеим моделям Flamingo по тому, чего приборы не берут (ждёт квоты и full_analysis)',
    'poisk_partitury': 'найти .mxl/MusicXML/MIDI (IMSLP, MuseScore, сайты аранжировщиков) → partitura/, перезапустить sverka_not',
    'zagotovka_yue2': 'партитура ABC в нужном ключе + свой текст под слоги фраз (3-граммы=0) + style + JSON yue2.cpp, без запуска (ждёт gemini)',
    'annotaciya': 'ANNOTACIYA.md: музыка простыми словами, роли, форма, сомнения приборов (ждёт всего остального)',
}


def vypolnit(t, imya, fn, povtor=False):
    o = t.otmetka(imya)
    if o and o['status'] in ('gotovo', 'propushcheno') and not povtor:
        # 13.11.2026: «пропущено, голоса нет» пересматривается, если голосование судей теперь нашло голос
        peresmotr = o['status'] == 'propushcheno' and imya in SHAGI_GOLOSA and est_golos(t)
        if peresmotr: pass
        elif o['status'] == 'propushcheno' or all(os.path.exists(p) for p in o.get('fajly', [])): return o['status']
    if o and o['status'] == 'oshibka' and not povtor:
        return 'oshibka'          # не повторять тем же способом (доказательный контракт)
    t0 = time.time()
    try:
        r = fn(t)
    except Exception as e:
        t.otmetit(imya, 'oshibka', prichina=str(e)[:300], sek=round(time.time() - t0, 1)); return 'oshibka'
    sek = round(time.time() - t0, 1)
    if r == 'kvota': t.otmetit(imya, 'zhdet_kvoty', sek=sek); return 'zhdet_kvoty'
    if r == 'propushcheno': t.otmetit(imya, 'propushcheno', prichina='голоса нет (голосование судей, arbitr.golos)', sek=sek); return 'propushcheno'
    if isinstance(r, dict): t.otmetit(imya, 'gotovo', sek=sek, **r); return 'gotovo'
    t.otmetit(imya, 'gotovo', fajly=r, sek=sek)
    # ревью 13.11.2026: появился новый свидетель по голосу — прежняя сверка нот устарела; отметка снимается,
    # и sverka_not (он в SHAGI_CPU после crepe и muscriptor_vokal) пересчитается в этом же проходе
    if imya in ('crepe', 'muscriptor_vokal'):
        try: os.remove(os.path.join(t.shagi, 'sverka_not.json'))
        except OSError: pass
    return 'gotovo'


def zagruzit_spisok():
    return json.load(open(SPISOK, encoding='utf-8'))

def kvota_hf_zhiva():
    """Есть ли ключ HF, не помеченный исчерпанным за последние 24 ч."""
    sys.path.insert(0, AN)
    import hf_tokeny
    try: s = json.load(open(HF_STATE, encoding='utf-8')).get('ключи', {})
    except Exception: s = {}
    for metka, _ in hf_tokeny.ключи():
        u = s.get(metka, {}).get('исчерпан_в_unix')
        if not u or time.time() - u > 24 * 3600: return True
    return False

def kvota_gemini_zhiva():
    try: p = json.load(open(GEM_STATE, encoding='utf-8'))['poslednee']
    except Exception: return True
    if p['kod'] in (429, 402, 403): return time.time() - p['unix'] > 3600
    if p['kod'] >= 500: return time.time() - p['unix'] > 900     # перегрузка — пробовать через 15 мин
    return True


def cmd_spisok(a):
    """Порядок: сначала треки, пройденные раньше (per_track), затем очередь плейлистов (ochered_B),
    затем остальная библиотека по рангу. Дубли (dup_status «ДУБЛЬ…») — пропуск."""
    lib = {}
    for l in open(os.path.join(KOREN, 'db', 'favorites_master.jsonl'), encoding='utf-8'):
        d = json.loads(l)
        if d.get('type') == 'library_track': lib[d['rank']] = d
    def glavnyj(rank):
        s = str(lib[rank].get('dup_status', ''))
        m = re.match(r'ДУБЛЬ.*?ранг\s*(\d+)', s)
        return int(m.group(1)) if m and int(m.group(1)) in lib else rank
    poryadok = []
    q = json.load(open(os.path.join(KOREN, 'db', 'queue', 'ochered_B.json'), encoding='utf-8'))
    for x in q:
        if x.get('rank') in lib: poryadok.append((glavnyj(x['rank']), x.get('балл'), x.get('плейлистов'), x.get('позиции')))
    for r in sorted(lib): poryadok.append((glavnyj(r), None, 0, {}))
    # пройденные раньше (per_track) — вперёд. Связь папки с рангом — по журналу (queue_pick:
    # library_rank или путь источника), а не по имени: имена в библиотеке разные у копий одной
    # записи (Torrini лежит под тремя рангами, Divano — под «ERA - Divano» и «era - divano»).
    per = {}
    papki = {json.load(open(os.path.join(p, 'STATUS.json'), encoding='utf-8'))['track_ref']: p
             for p in glob.glob(os.path.join(KOREN, 'per_track', '2026-*'))}
    put2rank = {d['path']: r for r, d in lib.items()}
    for l in open(os.path.join(KOREN, 'db', 'favorites_master.jsonl'), encoding='utf-8'):
        d = json.loads(l)
        if d.get('type') != 'queue_pick' or d.get('track_ref') not in papki: continue
        r = d.get('library_rank') or next((put2rank.get(s.get('file')) for s in d.get('sources', [])
                                           if put2rank.get(s.get('file'))), None)
        if r: per[glavnyj(r)] = papki[d['track_ref']]
    # ERA - Divano пройден в эпоху Codex, queue_pick в журнале нет; в очереди B он под рангом 48
    if 'ERA - Divano' in papki and not any(v == papki['ERA - Divano'] for v in per.values()):
        per[glavnyj(48)] = papki['ERA - Divano']
    vidno = set(); spisok = []
    for r, ball, npl, poz in poryadok:
        if r in vidno: continue
        vidno.add(r); d = lib[r]
        put = d['path']; naz = os.path.splitext(os.path.basename(win2wsl(put)))[0]
        spisok.append({'rank': r, 'nazvanie': naz, 'put': put, 'put_wsl': win2wsl(put),
                       'papka': '%04d_%s' % (r, slug(naz)), 'ball_pleylistov': ball, 'pleylistov': npl,
                       'pozicii': poz, 'per_track': per.get(r)})
    pervye = [z for z in spisok if z['per_track']]
    ostalnye = [z for z in spisok if not z['per_track']]
    spisok = pervye + ostalnye
    os.makedirs(BAZA, exist_ok=True)
    json.dump(spisok, open(SPISOK, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('треков в списке: %d (уникальных, без дублей); пройденных раньше вперёд: %d' % (len(spisok), len(pervye)))
    for z in spisok[:12]: print('  %4d  %s%s' % (z['rank'], z['nazvanie'][:60], '   ← per_track' if z['per_track'] else ''))

def takoj_zhe_zvuk(t):
    """В библиотеке есть копии одной записи без пометки ДУБЛЬ (Torrini — три ранга). Звук тот же —
    разбор тот же; повтор сожрал бы час процессора. Сверка по sha256 файла (закон №3)."""
    moj = json.load(open(os.path.join(t.d, 'istochnik.json'), encoding='utf-8'))['sha256']
    for f in glob.glob(os.path.join(BAZA, '*', 'istochnik.json')):
        if os.path.dirname(f) == t.d: continue
        try:
            if json.load(open(f, encoding='utf-8'))['sha256'] == moj and \
               not os.path.exists(os.path.join(os.path.dirname(f), '.shagi', 'dubl.json')):
                return os.path.basename(os.path.dirname(f))
        except Exception: continue
    return None

def cmd_cpu(a):
    sp = zagruzit_spisok()[a.s:a.s + a.n]
    for z in sp:
        t = Trek(z); print('\n=== %d %s' % (z['rank'], z['nazvanie']), flush=True)
        st = vypolnit(t, 'istochnik', s_istochnik, a.povtor)
        if st == 'oshibka': continue
        dubl = takoj_zhe_zvuk(t)
        if dubl:
            t.otmetit('dubl', 'gotovo', prichina='тот же звук (sha256), что в ' + dubl)
            print('  ДУБЛЬ по sha256 — пропуск, разбор в', dubl); continue
        for imya, fn in SHAGI_CPU[1:]:
            if a.tolko and imya not in a.tolko.split(','): continue
            vypolnit(t, imya, fn, a.povtor and (not a.tolko or imya in a.tolko.split(',')))
        cpu_vse = all((t.otmetka(i) or {}).get('status') in ('gotovo', 'propushcheno') for i, _ in SHAGI_CPU)
        if cpu_vse and not a.ne_ubirat: vypolnit(t, 'uborka', s_uborka, True)
        vypolnit(t, 'svodka', s_svodka, True)

def cmd_kvoty(a):
    while True:
        sp = zagruzit_spisok()[a.s:a.s + a.n]; ostalos = 0
        for z in sp:
            t = Trek(z)
            if not (t.otmetka('istochnik') or {}).get('status') == 'gotovo': ostalos += 1; continue
            for imya, fn in SHAGI_KVOTY:
                o = t.otmetka(imya) or {}
                if o.get('status') == 'gotovo': continue
                if o.get('status') == 'propushcheno' and not (imya in SHAGI_GOLOSA and est_golos(t)): continue
                if o.get('status') == 'oshibka' and not a.povtor: continue
                if imya == 'gemini' and not (t.otmetka('stemy') or {}).get('status') == 'gotovo':
                    ostalos += 1; continue        # без stemy.json не знаем, есть ли голос
                if imya == 'flamingo' and not kvota_hf_zhiva(): ostalos += 1; continue
                if imya == 'gemini' and not kvota_gemini_zhiva(): ostalos += 1; continue
                if os.path.exists(os.path.join(t.d, '_set_flamingo.mp3')): pass
                st = vypolnit(t, imya, fn, True)
                if st == 'zhdet_kvoty': ostalos += 1
            vypolnit(t, 'svodka', s_svodka, True)
        if not a.zhdat or ostalos == 0:
            print('kvoty: осталось ждать %d' % ostalos); return
        print('kvoty: ждут %d шагов; следующая проверка через 30 мин (%s)' % (ostalos, sejchas()), flush=True)
        time.sleep(1800)

def cmd_status(a):
    sp = zagruzit_spisok()[a.s:a.s + a.n]
    vse = [i for i, _ in SHAGI_CPU] + [i for i, _ in SHAGI_KVOTY]
    sokr = {'gotovo': '✓', 'propushcheno': '–', 'zhdet_kvoty': 'К', 'oshibka': '✗', None: '·'}
    print('%-40s %s' % ('трек', ' '.join(i[:4] for i in vse)))
    for z in sp:
        t = Trek(z)
        print('%-40s %s' % (z['papka'][:40], ' '.join('%-4s' % sokr.get((t.otmetka(i) or {}).get('status'), '?') for i in vse)))
        for i in vse:
            o = t.otmetka(i) or {}
            if o.get('status') == 'oshibka': print('      ✗ %s: %s' % (i, o.get('prichina', '')[:150]))
        agent = [k for k in SHAGI_AGENTA if not os.path.exists(os.path.join(t.shagi, k + '.json'))]
        if agent: print('      ждёт агента:', ', '.join(agent))
    print('\n✓ готово  – не нужно (нет голоса)  К ждёт квоты  ✗ ошибка  · не начат')

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('rezhim', choices=['spisok', 'cpu', 'kvoty', 'status'])
    p.add_argument('--n', type=int, default=10); p.add_argument('--s', type=int, default=0, help='с какой позиции списка')
    p.add_argument('--povtor', action='store_true', help='повторить упавшие шаги (после устранения причины)')
    p.add_argument('--tolko', help='только эти шаги через запятую')
    p.add_argument('--ne-ubirat', action='store_true'); p.add_argument('--zhdat', action='store_true')
    a = p.parse_args()
    {'spisok': cmd_spisok, 'cpu': cmd_cpu, 'kvoty': cmd_kvoty, 'status': cmd_status}[a.rezhim](a)
