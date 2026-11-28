# -*- coding: utf-8 -*-
"""
ПОЛНЫЙ анализ трека — одной командой. Сделано так, чтобы его нельзя было провести наполовину.

    python3 full_analysis.py <файл-или-папка> [--ref <исходный трек>] [--out <json>]
                             [--no-flamingo] [--no-sep]

Гоняет ВСЕ доступные движки. Каждый — своим подпроцессом: Essentia (tensorflow),
librosa (numba) и torch в одном интерпретаторе роняют друг друга сегфолтом.

Что считается:
  1. librosa-слух      — 15 описателей из hear_full.py: движение гармонии, аккорды, тема,
                         амбитус, скачки, вибрато, доля голоса, плотность, кульминация
  2. живость           — liveness_test: HF-песок 8-11 кГц, crest, dyn, varC, varR,
                         однотипность, grid-lock, ДЖИТТЕР высоты (маркер мёртвого вокала)
  3. брак              — провалы, хвост тишины, долгий вход, обрыв
  4. математика        — complexity.py: блочная сложность, энтропия, Морс-Хедлунд,
                         Вейль, DFT хромы по Льюину (диатоничность), дискрепантность метра
  5. головы Essentia   — voice/instrumental, gender, danceability, 7 настроений,
                         approachability, engagement, инструменты, moodtheme, жанр Discogs-400
  6. метр и сетка      — beat_this: сетка долей, downbeats, долей в такте
  7. жанр MAEST        — Discogs-400 точнее EffNet
  8. разделение        — вокал/инструментал; доля голоса меряется по ВЫДЕЛЕННОМУ вокалу,
                         а не по смеси (иначе главная ось отбора считается на глаз)
  9. Flamingo          — словесный разбор. ОСТОРОЖНО: на известных треках он ВСПОМИНАЕТ,
                         а не слушает; по генерациям выдаёт отсебятину. Читать как слабый
                         сигнал, инструментам и темпу не верить без DSP.
 10. сходство с ref    — гармония, тембр, рисунок мелодии, ритм, разница доли голоса

Эпистемика (не забывать): все эти числа — ФИЛЬТР БРАКА и карта, а не предсказание «зайдёт».
Близость к ядру даёт AUC 0.594. Судья — ухо Laimis через лайки и удаления в playlist3.
"""
import os, sys, json, glob, subprocess, tempfile, argparse, hashlib

HERE = os.path.dirname(os.path.abspath(__file__))
# B-2 15.09.2026: модели Essentia и чекпоинт beat_this — не рядом со скриптом (так было в контейнере), а на машине.
BEAT_THIS_CKPT = os.environ.get("BEAT_THIS_CKPT") or os.path.join(os.path.dirname(os.path.dirname(HERE)), "env", "models", "beat_this-final0.ckpt")  # B-2: sha256 8c328b45…, env/models/SHA256SUMS.txt
# B-2/E 15.09.2026: модель MAEST скачана в models (sha256 в SHA256SUMS.txt), головы EffNet — в models
MAEST_DIR = os.environ.get("MAEST_DIR") or os.path.join(os.path.dirname(os.path.dirname(HERE)), "env", "models")
MODELS = os.environ.get("CLAP2_MODELS") or (r"models" if os.name == "nt" else "models")
# B-2 15.09.2026: рабочие файлы (канон, стемы, allin1) — не рядом со скриптом в tools/, а в рабочей папке:
# FULL_ANALYSIS_WORK или временный каталог. Для трека конвейера — per_track/<трек>/_tmp/full_analysis.
WORK = os.environ.get("FULL_ANALYSIS_WORK") or os.path.join(tempfile.gettempdir(), "full_analysis_work")
os.makedirs(WORK, exist_ok=True)
SEPDIR = os.path.join(WORK, "sep")

def run(code, tag):
    """Каждый движок — отдельный процесс. Возвращает разобранный JSON или {'ошибка': ...}."""
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as f:
        f.write(code); p = f.name
    try:
        r = subprocess.run([sys.executable, p], capture_output=True, text=True, timeout=1800)
        out = r.stdout.strip()
        # ищем маркер БЕЗ ведущего перевода строки: strip() его срезает, если
        # движок ничего не печатал до JSON — на этом драйвер и спотыкался
        i = out.rfind("@@JSON@@")
        if i >= 0: out = out[i + 8:].strip()
        return json.loads(out)
    except Exception as e:
        # 13.11.2026: код возврата — обязательно. 12 треков партии analiz-025 (Kaggle) дали пустой stdout и пустой
        # stderr: процесс убит снаружи (код < 0 = сигнал, −9 = SIGKILL/нехватка памяти), а не упал в коде.
        return {"ошибка": "%s: %s" % (tag, repr(e)[:300]), "stderr": (r.stderr[-400:] if 'r' in dir() else ""),
                "kod_vozvrata": (r.returncode if 'r' in dir() else None)}
    finally:
        try: os.unlink(p)
        except: pass

# ── 1-4. всё, что на librosa: слух, живость, брак, математика ────────────────
LIBROSA_CODE = r'''
import os; os.environ.setdefault("NUMBA_CPU_NAME","generic")
import warnings; warnings.filterwarnings("ignore")
import sys, json, numpy as np, librosa
sys.path.insert(0, %(here)r)
from hear_full import analyze as hear
import complexity as CX
P = %(path)r
res = {}
res["слух"] = hear(P)
y, sr = librosa.load(P, sr=22050, mono=True)
dur = len(y)/sr
# --- живость (окно 30-90 с, как в liveness_test) ---
off = 30.0 if dur > 95 else 0.0
yl, _ = librosa.load(P, sr=22050, mono=True, offset=off, duration=60.0)
S = np.abs(librosa.stft(yl, n_fft=2048)); fr = librosa.fft_frequencies(sr=22050, n_fft=2048)
hf = (fr >= 8000) & (fr <= 11000)
rms = librosa.feature.rms(y=yl)[0]; rdb = librosa.amplitude_to_db(rms + 1e-9)
cent = librosa.feature.spectral_centroid(y=yl, sr=22050)[0]
mf = librosa.feature.mfcc(y=yl, sr=22050, n_mfcc=20); step = int(22050/512)
Xm = np.array([mf[:, i:i+step].mean(1) for i in range(0, mf.shape[1]-step, step)])
Xn = Xm/(np.linalg.norm(Xm, axis=1, keepdims=True)+1e-9); Sm = Xn@Xn.T; n = len(Xn)
far = [Sm[i, j] for i in range(n) for j in range(n) if j-i > 15]
try:
    _, bt = librosa.beat.beat_track(y=yl, sr=22050, units="time"); ioi = np.diff(bt)
    grid = float(np.std(ioi)/(np.mean(ioi)+1e-9)*100) if len(ioi) > 3 else None
except Exception: grid = None
# fmin=165 везде одинаково (мануал §4.6). Раньше тут было 150, в сходстве 110,
# в слухе 165 — и числа из трёх блоков были несравнимы между собой.
f0 = librosa.yin(yl, fmin=165, fmax=1000, sr=22050); f0 = f0[(f0 > 170) & (f0 < 1000)]
jitt = float(np.mean(np.abs(np.diff(f0))/(f0[:-1]+1e-9))*100) if len(f0) > 50 else None
res["живость"] = {"HF_проц": round(float(np.sum(S[hf]**2)/(np.sum(S**2)+1e-9)*100), 3),
    "crest_dB": round(float(20*np.log10((np.max(np.abs(yl))+1e-9)/(np.sqrt(np.mean(yl**2))+1e-9))), 1),
    "dyn_dB": round(float(np.percentile(rdb, 95)-np.percentile(rdb, 10)), 1),
    "varC_проц": round(float(np.std(cent)/(np.mean(cent)+1e-9)*100), 1),
    "varR": round(float(np.std(rdb)), 1),
    "однотипность": round(float(np.mean(far)), 3) if far else None,
    "grid_проц": round(grid, 1) if grid else None,
    "джиттер_проц": round(jitt, 2) if jitt else None}
res["коридоры_живого"] = {"HF_проц": "0.05-0.18", "crest_dB": "12.8-17.5",
    "varC_проц": "28.9-48.2", "джиттер_проц": "7.2-16.5", "dyn_dB": "4.8-16.1"}
# --- брак ---
r2 = librosa.feature.rms(y=y, hop_length=512)[0]; thr = 0.02*np.max(r2)
tail = 0.0
for v in r2[::-1]:
    if v < thr: tail += 512/22050
    else: break
lead = 0.0
for v in r2:
    if v < thr: lead += 512/22050
    else: break
res["брак"] = {"длительность_с": round(dur, 1), "тишины_проц": round(float(np.mean(r2 < thr))*100, 1),
               "хвост_с": round(tail, 1), "вход_с": round(lead, 1),
               "порог": "RMS < 0.02 от пика (жёсткая тишина). В блоке ось1_звучание тот же хвост считается по порогу 0.10 — там он длиннее, и это не противоречие, а разные пороги"}
res["живость"]["окно_с"] = [round(off,1), round(off+min(60.0, dur-off),1)]
# Живость ещё раз по ВСЕМУ треку. Контролёр справедливо указал: три блока считались
# в трёх разных окнах (слух — весь трек, живость 30-90, математика 20-140), и числа
# из них сравнивать между собой было нельзя. Теперь у живости есть и полный проход.
Sf = np.abs(librosa.stft(y, n_fft=2048)); frf = librosa.fft_frequencies(sr=22050, n_fft=2048)
hff = (frf >= 8000) & (frf <= 11000)
rmsf = librosa.feature.rms(y=y)[0]; rdbf = librosa.amplitude_to_db(rmsf + 1e-9)
centf = librosa.feature.spectral_centroid(y=y, sr=22050)[0]
f0f = librosa.yin(y, fmin=165, fmax=1000, sr=22050); f0f = f0f[(f0f > 170) & (f0f < 1000)]
res["живость_весь_трек"] = {
    "окно_с": [0.0, round(dur,1)],
    "HF_проц": round(float(np.sum(Sf[hff]**2)/(np.sum(Sf**2)+1e-9)*100), 3),
    "crest_dB": round(float(20*np.log10((np.max(np.abs(y))+1e-9)/(np.sqrt(np.mean(y**2))+1e-9))), 1),
    "dyn_dB": round(float(np.percentile(rdbf, 95)-np.percentile(rdbf, 10)), 1),
    "varC_проц": round(float(np.std(centf)/(np.mean(centf)+1e-9)*100), 1),
    "джиттер_проц": round(float(np.mean(np.abs(np.diff(f0f))/(f0f[:-1]+1e-9))*100), 2) if len(f0f) > 50 else None}
# Математика на сетке ИЗ beat_this, а не на своей автокорреляционной догадке.
# Раньше complexity сама угадывала bpm и брала 117.5, тогда как beat_this давал 115.4 —
# фаза внутри такта считалась по чужой сетке, и «горячие точки» смещались.
_bpm = %(bpm)s
res["математика"] = CX.analyze(P, bpm=_bpm, beats_per_bar=%(bpb)s)
res["математика"]["окно_с"] = [20.0, min(140.0, round(dur,1))]
res["математика"]["сетка_откуда"] = ("beat_this" if _bpm else "автокорреляция librosa (beat_this не дал сетку)")
print("\n@@JSON@@"); print(json.dumps(res, ensure_ascii=False))
'''

# ── 5. головы Essentia ───────────────────────────────────────────────────────
ESSENTIA_CODE = r'''
import sys, json, os, numpy as np
import essentia.standard as es
M = %(models)r; P = %(wav)r
res = {}
audio = es.MonoLoader(filename=P, sampleRate=16000, resampleQuality=4)()
emb = es.TensorflowPredictEffnetDiscogs(graphFilename=os.path.join(M,"discogs-effnet-bs64-1.pb"),
                                        output="PartitionedCall:1")(audio)
def head(name, out="model/Softmax", top=None):
    pb = os.path.join(M, name+".pb")
    if not os.path.exists(pb): return None
    pr = es.TensorflowPredict2D(graphFilename=pb, output=out)(emb)
    mean = np.array(pr).mean(axis=0).ravel()
    meta = json.load(open(os.path.join(M, name+".json")))
    cls = meta.get("classes", [])
    if top:
        idx = np.argsort(mean)[::-1][:top]
        return {cls[i]: round(float(mean[i]), 3) for i in idx if i < len(cls)}
    return {cls[i]: round(float(mean[i]), 3) for i in range(min(len(cls), len(mean)))}
for n in ("voice_instrumental-discogs-effnet-1","gender-discogs-effnet-1","danceability-discogs-effnet-1",
          "mood_happy-discogs-effnet-1","mood_sad-discogs-effnet-1","mood_relaxed-discogs-effnet-1",
          "mood_aggressive-discogs-effnet-1","mood_electronic-discogs-effnet-1","mood_party-discogs-effnet-1",
          "mood_acoustic-discogs-effnet-1"):
    try: res[n.split("-")[0]] = head(n)
    except Exception as e: res[n.split("-")[0]] = "ошибка: "+repr(e)[:120]
for n, o in (("approachability_regression-discogs-effnet-1","model/Identity"),
             ("engagement_regression-discogs-effnet-1","model/Identity")):
    try:
        pr = es.TensorflowPredict2D(graphFilename=os.path.join(M,n+".pb"), output=o)(emb)
        res[n.split("_")[0]] = round(float(np.array(pr).mean()), 3)
    except Exception as e: res[n.split("_")[0]] = "ошибка: "+repr(e)[:120]
# у mtg_jamendo и genre400 выходной узел называется иначе — model/Sigmoid, а не Softmax.
# На Softmax они падали и молча писали "ошибка", а я этого не заметил.
for n in ("mtg_jamendo_instrument-discogs-effnet-1","mtg_jamendo_moodtheme-discogs-effnet-1",
          ):
    got = None
    for out_node in ("model/Sigmoid", "model/Softmax", "PartitionedCall:0", "PartitionedCall:1"):
        try:
            got = head(n, out=out_node, top=6); break
        except Exception as e:
            err = repr(e)[:120]
    res[n.split("-")[0]] = got if got is not None else "ошибка: "+err
# genre_discogs400 требует своё имя входного узла, у него другой интерфейс
try:
    pr = es.TensorflowPredict2D(graphFilename=os.path.join(M,"genre_discogs400-discogs-effnet-1.pb"),
                                input="serving_default_model_Placeholder", output="PartitionedCall:0")(emb)
    mean = np.array(pr).mean(axis=0).ravel()
    cls = json.load(open(os.path.join(M,"genre_discogs400-discogs-effnet-1.json")))["classes"]
    idx = np.argsort(mean)[::-1][:6]
    res["genre_discogs400"] = {cls[i]: round(float(mean[i]),3) for i in idx}
except Exception as e:
    res["genre_discogs400"] = "ошибка: "+repr(e)[:120]
# лад и аккорды чистым DSP
try:
    a44 = es.MonoLoader(filename=P, sampleRate=44100)()
    k, sc, st = es.KeyExtractor()(a44); res["лад"] = {"тоника": k, "лад": sc, "уверенность": round(float(st),3)}
except Exception as e: res["лад"] = "ошибка: "+repr(e)[:120]
print("\n@@JSON@@"); print(json.dumps(res, ensure_ascii=False))
'''

# ── 6. beat_this: сетка и метр ───────────────────────────────────────────────
BEATS_CODE = r'''
import json, numpy as np
from beat_this.inference import File2Beats
P = %(path)r
try:
    f2b = File2Beats(checkpoint_path=%(ckpt)r, device="cpu", dbn=False)
    b, db = f2b(P); b = np.array(b); db = np.array(db)
    # 13.11.2026: медиана интервала при кадре 20 мс квантует темп (34 значения на 260 треков, вида 3000/k).
    # Точный темп — среднее по интервалам в пределах ±20 % от медианы (без пропусков и вставок долей).
    _iv = np.diff(b); _ok = _iv[np.abs(_iv/np.median(_iv) - 1) <= 0.2] if len(b) > 2 else _iv
    r = {"долей": int(len(b)), "downbeats": int(len(db)),
         "bpm_сетки": round(60/np.median(np.diff(b)), 1) if len(b) > 2 else None,
         "bpm_сетки_точный": round(float(60/np.mean(_ok)), 2) if len(_ok) > 3 else None,
         "период_такта_с": round(float(np.median(np.diff(db))), 2) if len(db) > 2 else None,
         "долей_в_такте": round((60/np.median(np.diff(b)))*np.median(np.diff(db))/60, 1) if len(b) > 2 and len(db) > 2 else None}
except Exception as e:
    r = {"ошибка": repr(e)[:200]}
print("\n@@JSON@@"); print(json.dumps(r, ensure_ascii=False))
'''

# ── 7. MAEST: жанр ──────────────────────────────────────────────────────────
MAEST_CODE = r'''
import json, os, numpy as np, essentia.standard as es
M = %(models)r; P = %(wav)r
try:
    a = es.MonoLoader(filename=P, sampleRate=16000, resampleQuality=4)()
    pr = es.TensorflowPredictMAEST(graphFilename=os.path.join(M,"discogs-maest-30s-pw-1.pb"),
        input="serving_default_melspectrogram", output="StatefulPartitionedCall:0")(a)
    cls = json.load(open(os.path.join(M,"discogs-maest-30s-pw-1.json")))["classes"]
    mean = np.array(pr).mean(axis=0).ravel(); idx = np.argsort(mean)[::-1][:8]
    r = {cls[i]: round(float(mean[i]), 3) for i in idx}
except Exception as e:
    r = {"ошибка": repr(e)[:200]}
print("\n@@JSON@@"); print(json.dumps(r, ensure_ascii=False))
'''

# ── 8б. замер одного стема: энергия, атаки, щипковость, высота ──────────────
STEM_CODE = r'''
import os; os.environ.setdefault("NUMBA_CPU_NAME","generic")
import warnings; warnings.filterwarnings("ignore")
import json, numpy as np, librosa
y, sr = librosa.load(%(path)r, sr=22050, mono=True)
S = np.abs(librosa.stft(y, n_fft=4096))**2; f = librosa.fft_frequencies(sr=sr, n_fft=4096)
tot = S.sum()+1e-12
oe = librosa.onset.onset_strength(y=y, sr=sr)
on = librosa.onset.onset_detect(onset_envelope=oe, sr=sr, units="time")
r = librosa.feature.rms(y=y, hop_length=512)[0]
f0 = librosa.yin(y, fmin=165, fmax=900, sr=sr, frame_length=2048, hop_length=512)
ok = (f0 > 170) & (f0 < 880) & (r[:len(f0)] > 0.15*np.max(r))
m = librosa.hz_to_midi(f0[ok]) if ok.sum() > 50 else np.array([60.0])
print("\n@@JSON@@"); print(json.dumps({
 "энергия_всего": round(float(tot), 3),
 "полосы_проц": {k: round(100*float(S[(f>=a)&(f<b)].sum()/tot),1) for k,(a,b) in
   {"<80":(0,80),"80-250":(80,250),"250-800":(250,800),"800-3k":(800,3000),">3k":(3000,12000)}.items()},
 "атак_в_мин": round(len(on)/(len(y)/sr)*60, 1),
 "резкость_атаки": round(float(np.median(oe[oe>np.percentile(oe,75)])/(np.mean(oe)+1e-9)), 2),
 "провалы_проц": round(float(np.mean(r < 0.35*np.median(r)))*100, 1),
 "звучит_проц": round(100*float(np.mean(r > 0.06*np.max(r))), 1),
 "высота_различима_проц": round(100*float(ok.mean()), 1),
 "медиана_MIDI": round(float(np.median(m)), 1),
 "плоскостность": round(float(np.mean(librosa.feature.spectral_flatness(y=y))), 4),
 "центроид_Гц": round(float(np.mean(librosa.feature.spectral_centroid(y=y, sr=sr)[0]))),
 # ЩИПКОВОСТЬ. Раньше комментарий её обещал, а полей не было — считал разовый скрипт,
 # которого потом не найти. Теперь считает драйвер. Щипок = быстрый вход и быстрый
 # экспоненциальный спад; выдержанная фактура за окно замера до 0.37 от пика не падает.
 "щипок": (lambda oe2, on2: (lambda: {
     "спад_до_37проц_с": round(float(np.median([
         (np.argmax(r[i+2:i+30] < 0.37*r[i:i+4].max())*512/sr)
         if (r[i+2:i+30] < 0.37*r[i:i+4].max()).any() else 0.65
         for i in on2 if i >= 6 and i+30 < len(r) and r[i:i+4].max() > 0])), 3),
     "предел_окна_с": 0.65,
     "глубина_атаки_0_1": round(float(np.median([
         (r[i:i+4].max()-r[max(0,i-6):i].min())/(r[i:i+4].max()+1e-9)
         for i in on2 if i >= 6 and i+30 < len(r) and r[i:i+4].max() > 0])), 3),
     "интервал_медиана_с": round(float(np.median(np.diff(on2)*512/sr)), 3),
     "интервал_разброс_проц": round(float(np.std(np.diff(on2)*512/sr) /
                                   (np.mean(np.diff(on2)*512/sr)+1e-9)*100), 1)})()
     if len(on2) >= 20 else {"атак_мало": int(len(on2))})(
     oe, librosa.onset.onset_detect(onset_envelope=oe, sr=sr, units="frames")),
 # ПОЛИФОНИЯ: не «число голосов», а число заметных классов хромы в кадре.
 # Контроль на инструментале даёт БОЛЬШЕ, чем на вокале, — значит певцов она не считает.
 # Пустота объявляется, а не оставляется голым None: у t4 в корзине drums громких
 # кадров оказалось меньше порога, метрика не считается, и это законно — но детектор
 # обязан был увидеть объявление, а не гадать. Тот же приём, что с ожидаемо_пусто.
 "классов_хромы_в_кадре": (lambda C, loud: round(float(np.mean(
     ((C[:, :len(loud)][:, loud]/(C[:, :len(loud)][:, loud].max(axis=0, keepdims=True)+1e-9)) > 0.45
     ).sum(axis=0))), 2) if loud.sum() > 10 else "не посчитано: громких кадров %%d при пороге 10 — метрика на таком материале не определена" %% int(loud.sum()))(
     librosa.feature.chroma_cqt(y=y, sr=sr, hop_length=512),
     r[:librosa.feature.chroma_cqt(y=y, sr=sr, hop_length=512).shape[1]] > 0.10*np.max(r)),
 "_что_значит_классы_хромы": "среднее число классов хромы в кадре с энергией выше 0.45 от максимума кадра, среди кадров громче 0.10 пика. Это НЕ число голосов."}, ensure_ascii=False))
'''

# ── 11. ТОНАЛЬНОСТЬ: 5 профилей KeyExtractor + ChordsDetection по HPCP ──────
# Мануал §4.6 прямо требует пять профилей (edma/temperley/krumhansl/bgate/shaath)
# и ChordsDetection, плюс §4.6 «сверка методов обязательна (ключ: 3 метода)».
# Раньше я гонял ОДИН дефолтный профиль и на нём один делал вывод.
KEY_CODE = r'''
import json, numpy as np, essentia.standard as es
P = %(wav44)r
res = {"профили": {}}
a = es.MonoLoader(filename=P, sampleRate=44100)()
for prof in ("edma", "temperley", "krumhansl", "bgate", "shaath"):
    try:
        k, sc, st = es.KeyExtractor(profileType=prof)(a)
        res["профили"][prof] = {"тоника": k, "лад": sc, "уверенность": round(float(st), 3)}
    except Exception as e:
        res["профили"][prof] = {"ошибка": repr(e)[:120]}
# ChordsDetection по HPCP — независимый от KeyExtractor путь
try:
    fc = es.FrameCutter(frameSize=4096, hopSize=2048)
    w = es.Windowing(type="blackmanharris62"); spec = es.Spectrum()
    sp = es.SpectralPeaks(orderBy="magnitude", magnitudeThreshold=0.00001,
                          minFrequency=40, maxFrequency=5000, maxPeaks=60)
    hp = es.HPCP()
    pool = []
    while True:
        fr = fc(a)
        if not len(fr): break
        f, m = sp(spec(w(fr)))
        pool.append(hp(f, m))
    hpcp = np.array(pool, dtype="float32")
    ch, ch_strength = es.ChordsDetection(hopSize=2048)(hpcp)
    from collections import Counter
    c = Counter(ch); tot = sum(c.values())
    res["аккорды_hpcp"] = {k: round(100.0*v/tot, 1) for k, v in c.most_common(10)}
    res["аккорды_разных"] = len(c)
except Exception as e:
    res["аккорды_hpcp"] = {"ошибка": repr(e)[:200]}
# Мануал §4.6 перечисляет отдельным списком: RhythmExtractor2013 (бит+уверенность),
# Danceability, DynamicComplexity, TuningFrequency, Dissonance. Я не гонял их НИ РАЗУ.
# TuningFrequency особенно важен: если запись расстроена или ускорена, определение
# тональности уезжает на полутон, и весь вывод о ладе становится недействительным.
dsp = {}
try:
    bpm, beats, conf, _, _ = es.RhythmExtractor2013(method="multifeature")(a)
    dsp["rhythm2013"] = {"bpm": round(float(bpm),1), "уверенность_0_5": round(float(conf),2),
                         "битов": int(len(beats))}
except Exception as e: dsp["rhythm2013"] = {"ошибка": repr(e)[:150]}
try:
    d, _ = es.Danceability()(a); dsp["danceability_dfa"] = round(float(d), 3)
except Exception as e: dsp["danceability_dfa"] = "ошибка: "+repr(e)[:120]
try:
    dc, ld = es.DynamicComplexity()(a)
    dsp["dynamic_complexity_dB"] = round(float(dc), 2); dsp["громкость_dB"] = round(float(ld), 2)
except Exception as e: dsp["dynamic_complexity_dB"] = "ошибка: "+repr(e)[:120]
try:
    # по ВСЕМУ треку, а не по одному кадру: на одном кадре 4096 отсчётов Essentia
    # дала 448.5 Гц, тогда как по всей записи строй 441.5 Гц. Один кадр — не измерение.
    tfe = es.TuningFrequencyExtractor(frameSize=4096, hopSize=2048)(a)
    dsp["строй_Гц"] = round(float(np.median(np.array(tfe))), 1) if len(tfe) else None
    dsp["строй_разброс_Гц"] = round(float(np.percentile(tfe,90)-np.percentile(tfe,10)), 1) if len(tfe) else None
except Exception as e: dsp["строй_Гц"] = "ошибка: "+repr(e)[:120]
try:
    fc2 = es.FrameCutter(frameSize=2048, hopSize=1024); w2 = es.Windowing(type="hann")
    sp2 = es.SpectralPeaks(); ds = es.Dissonance(); vals = []
    while True:
        fr = fc2(a)
        if not len(fr): break
        f2, m2 = sp2(es.Spectrum()(w2(fr)))
        if len(f2) > 1: vals.append(ds(f2, m2))
    dsp["диссонанс_медиана"] = round(float(np.median(vals)), 3) if vals else None
except Exception as e: dsp["диссонанс_медиана"] = "ошибка: "+repr(e)[:120]
res["dsp_essentia"] = dsp
# ── ТОНАЛЬНОСТЬ ПО СЕГМЕНТАМ ─────────────────────────────────────────────────
# Целиковый ключ на неоднотональном треке — среднее по чередованию, оно не описывает
# ни один раздел. На ранге 1 именно это и вышло: 5/5 «до мажор» по всему треку, тогда
# как один куплет реально в до миноре, а вся вторая половина в соль мажоре.
СЕГ = %(segments)s
if СЕГ:
    from collections import Counter as _C
    по_сегм = []
    # имена переменных цикла НЕ пересекаются с ch/ch_strength: раньше здесь стояло
    # `for st, en, lab`, и st затирал массив сил ChordsDetection
    for сег_с, сег_по, lab in СЕГ:
        if сег_по-сег_с < 4:
            по_сегм.append({"с": round(сег_с,1), "по": round(сег_по,1), "что": lab,
                            "консенсус": "слишком короткий отрезок"}); continue
        s = a[int(сег_с*44100):int(сег_по*44100)].astype("float32")
        v = []
        for p in ("edma","temperley","krumhansl","bgate","shaath"):
            try:
                k, sc, cf = es.KeyExtractor(profileType=p)(s); v.append("%%s %%s" %% (k, sc))
            except Exception: v.append("ошибка")
        c = _C(v).most_common()
        по_сегм.append({"с": round(сег_с,1), "по": round(сег_по,1), "что": lab,
                        "консенсус": "%%s (%%d/5)" %% (c[0][0], c[0][1]), "все_профили": v})
    res["тональность_по_сегментам"] = по_сегм
else:
    res["тональность_по_сегментам"] = {"НЕТ": "нет сегментов allin1 — посегментный лад не посчитан"}
# ── АККОРДЫ ПО ВРЕМЕНИ: где именно живёт каждый ──────────────────────────────
try:
    dt = 2048/44100.0; посл = []
    for i, c in enumerate(ch):
        if not посл or посл[-1][0] != c: посл.append([c, i, i])
        else: посл[-1][2] = i
    длин = [{"аккорд": c, "с": round(s*dt,1), "по": round((e+1)*dt,1), "длит": round((e-s+1)*dt,1)}
            for c, s, e in посл if (e-s+1)*dt >= 1.0]   # сравнение СЫРОЙ длительности
    вр = {}
    for r_ in длин: вр[r_["аккорд"]] = round(вр.get(r_["аккорд"], 0.0) + r_["длит"], 1)
    res["аккорды_по_времени_с"] = dict(sorted(вр.items(), key=lambda kv: -kv[1]))
    res["аккорды_отрезки"] = длин
    res["аккорды_уверенность"] = round(float(np.mean(ch_strength)), 3)
except Exception as e:
    res["аккорды_по_времени_с"] = {"ошибка": repr(e)[:150]}
print("\n@@JSON@@"); print(json.dumps(res, ensure_ascii=False))
'''

# ── 12. librosa-Krumhansl (третий независимый метод) + темп grid и felt ─────
# Контролёр: felt-темп отсутствовал вовсе, а математика считалась на сетке 117.5,
# когда beat_this даёт 115.4. Здесь grid и felt считаются явно и рядом.
TEMPO_KEY_CODE = r'''
import os; os.environ.setdefault("NUMBA_CPU_NAME","generic")
import warnings; warnings.filterwarnings("ignore")
import json, numpy as np, librosa
P = %(wav44)r
y, sr = librosa.load(P, sr=22050, mono=True)
NOTES = ['C','C#','D','D#','E','F','F#','G','G#','A','A#','B']
KRU_MAJ = np.array([6.35,2.23,3.48,2.33,4.38,4.09,2.52,5.19,2.39,3.66,2.29,2.88])
KRU_MIN = np.array([6.33,2.68,3.52,5.38,2.60,3.53,2.54,4.75,3.98,2.69,3.34,3.17])
ch_raw = librosa.feature.chroma_cqt(y=y, sr=sr).mean(1)
ch = (ch_raw - ch_raw.mean())/(ch_raw.std()+1e-9)
best = []
for r in range(12):
    for nm, prof in (("major", KRU_MAJ), ("minor", KRU_MIN)):
        p = np.roll(prof, r); p = (p - p.mean())/(p.std()+1e-9)
        best.append((float(np.corrcoef(ch, p)[0,1]), NOTES[r], nm))
best.sort(reverse=True)
res = {"librosa_krumhansl": [{"тоника": b[1], "лад": b[2], "r": round(b[0], 3)} for b in best[:4]]}
# ВСЕ двенадцать ступеней. Прошлый раз я перенёс в отчёт одиннадцать, потеряв ступень A,
# и на усечённом списке построил вывод — контролёр поймал. Теперь список печатает код.
res["хрома_12_ступеней"] = {NOTES[i]: round(float(ch_raw[i]/ch_raw.max()), 3)
                            for i in np.argsort(-ch_raw)}
# СТРОЙ по всему треку и по 20-секундным окнам. Одно значение — не измерение:
# Essentia на одном кадре давала 448.5, по своим кадрам медиану 434.2 при разбросе 8.1 Гц.
окна = []
for i in range(0, max(1, len(y)-sr*20), sr*20):
    окна.append(round(float(librosa.estimate_tuning(y=y[i:i+sr*20], sr=sr)), 3))
if not окна: окна = [round(float(librosa.estimate_tuning(y=y, sr=sr)), 3)]
res["строй"] = {"окна_полутона": окна, "медиана_полутона": round(float(np.median(окна)), 3),
                "весь_трек_полутона": round(float(librosa.estimate_tuning(y=y, sr=sr)), 3),
                "A_Гц": round(440*2**(float(np.median(окна))/12), 1),
                "разброс_центов": round(float(np.percentile(окна,90)-np.percentile(окна,10))*100, 1),
                "метод": "librosa.estimate_tuning, окна по 20 с без перекрытия"}
# --- §4.11 ОСЬ 1: доля звучащего времени и провалы. Мануал требует ВСЕГДА. ---
# Введена после того, как дубль, звучащий 22.9 процента времени, прошёл все ворота.
r10 = librosa.feature.rms(y=y, hop_length=512)[0]
порог10 = 0.10*np.max(r10); зв = r10 > порог10
шаг = 512.0/sr
провалы = []; тек = 0
for v in зв:
    if not v: тек += 1
    elif тек: провалы.append(тек*шаг); тек = 0
if тек: провалы.append(тек*шаг)
хвост = 0.0
for v in зв[::-1]:
    if not v: хвост += шаг
    else: break
res["ось1_звучание"] = {"звучит_проц": round(100*float(зв.mean()), 1),
    "провалов_длиннее_2с": int(sum(1 for p in провалы if p > 2.0)),
    "самый_длинный_провал_с": round(float(max(провалы)), 1) if провалы else 0.0,
    "хвостовая_тишина_с": round(хвост, 1),
    "порог": "RMS < 0.10 от пика (мануал §4.11). В блоке брак тот же хвост считается по порогу 0.02 и потому короче",
    "ориентир": "у оригинала Sancte Deus 81.7 проц; брак — ниже 50 проц при провале длиннее 5 с (мануал 4.11)"}
# --- §4.11 ОСЬ 2: швы (резкие сломы тембра) по 20 MFCC ---
mf20 = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=20)
нов = np.sqrt(((np.diff(mf20, axis=1))**2).sum(axis=0))
нов = np.convolve(нов, np.ones(9)/9, mode="same")
мед = np.median(нов); mad = np.median(np.abs(нов-мед))+1e-9
z = 0.6745*(нов-мед)/mad
швы = []; посл = -1e9
for i in np.argsort(-z):
    t = float(i)*шаг
    if z[i] <= 6: break
    if all(abs(t-s) >= 3.0 for s in швы): швы.append(round(t, 1))
res["ось2_швы"] = {"швов": len(швы), "времена_с": sorted(швы)[:20],

    "оговорка": "мануал §4.11: на настоящей оркестровой музыке порог перебарщивает (у оригинала All Angels 7 «швов»). Метрика годится ТОЛЬКО для сравнения дублей внутри батча, не как абсолютный счётчик."}
# --- темп: сетка и ОЩУЩАЕМЫЙ ---
# История двух неверных версий, чтобы не наступить в третий раз:
#   v1 — смещённая автокорреляция растёт к малым лагам, «сила» всегда выбирала
#        самый быстрый кандидат;
#   v2 — фурье-темпограмма с окном по умолчанию: её разрешение при hop=512 и
#        win_length=384 равно 22050/512/384*60 = 6.7 BPM, поэтому 115.4 и 117.5
#        попадали в ОДИН бин и «пересчёт от измеренной сетки» ничего не менял.
# v3 — НЕСМЕЩЁННАЯ автокорреляция огибающей: делим на число перекрывающихся
# отсчётов, перекос по лагу исчезает, и лаг считается ТОЧНО, без бинов.
oenv = librosa.onset.onset_strength(y=y, sr=sr)
grid_librosa = float(np.atleast_1d(librosa.feature.tempo(onset_envelope=oenv, sr=sr))[0])
grid_изм = %(grid)s          # сетка из beat_this, если она есть
grid = grid_изм if grid_изм else grid_librosa
o = oenv - oenv.mean()
N = len(o)
ac = np.correlate(o, o, mode="full")[N-1:]
норма = np.arange(N, 0, -1).astype(float)     # число перекрывшихся отсчётов на каждом лаге
ac = ac/норма                                  # <- снятие смещения
ac = ac/(ac[0]+1e-12)
fps = sr/512.0
def сила(b):
    """Значение несмещённой автокорреляции ровно на лаге темпа b (линейная интерполяция)."""
    if b <= 0: return -1e9
    lag = 60.0/b*fps
    i = int(lag)
    if i < 1 or i+1 >= len(ac): return -1e9
    w = lag - i
    return float(ac[i]*(1-w) + ac[i+1]*w)
# Кандидаты — ОКТАВЫ измеренной сетки. Тройное деление (grid/3, grid*1.5) берём
# только при трёхдольном метре: на 4/4 оно даёт триольную долю, а не ощущаемый темп.
# Без этой оговорки felt на ранге 1 вышел 38.5 = 115.4/3 — триоль, а не пульс такта.
_bpb = %(bpb)s
cands = [grid/4, grid/2, grid, grid*2]
if _bpb in (3, 6): cands += [grid/3, grid*1.5]
живые = sorted(c for c in cands if 30 <= c <= 220)
топ = max(живые, key=сила) if живые else grid
порог = 0.6*сила(топ)
медленные = sorted([c for c in живые if сила(c) >= порог])
felt = медленные[0] if медленные else топ
# Разрешение метода по лагу возле сетки. Считаем честно: на лаге L кадров темп
# равен 60*fps/L, соседний лаг даёт 60*fps/(L+1), шаг между ними и есть предел.
_L = 60.0/grid*fps
_разр = abs(60.0*fps/_L - 60.0*fps/(_L+1))
res["темп"] = {"grid_измеренный": round(grid,1), "grid_librosa_догадка": round(grid_librosa,1),
               "felt": round(felt,1), "долей_в_такте": _bpb,
               "октавы_сила": {str(round(c,1)): round(сила(c),4) for c in живые},
               "разрешение_возле_сетки_BPM": round(_разр, 2),
               "оговорка_разрешения": "автокорреляция при hop=512 различает возле 115 BPM шаги примерно в %%.1f BPM — отличить 115.4 от 117.5 она НЕ может и не должна: сетку даёт beat_this, а этот блок только выбирает, какая ОКТАВА сетки ощущается как пульс (октавы отстоят вдвое, для этого разрешения хватает с запасом)" %% _разр,
               "как_выбран_felt": "несмещённая автокорреляция огибающей атак, значение ровно на лаге октавы; felt = самая медленная октава с силой не ниже 0.6 от сильнейшей",
               "сетка_откуда": ("beat_this" if grid_изм else "догадка librosa — beat_this не дал сетку")}
# ключ «ожидаемо_пусто» ставится ТОЛЬКО когда пустота действительно законна.
# Раньше он писался всегда: при швах больше нуля туда шёл пустой список, и детектор
# ловил уже ЕГО — ложная позиция в пяти файлах из шести. Обесцененный детектор
# опаснее отсутствующего.
if len(швы) == 0: res["ось2_швы"]["ожидаемо_пусто"] = ["времена_с"]
print("\n@@JSON@@"); print(json.dumps(res, ensure_ascii=False))
'''

# ── 13. ВОКАЛ-СТЕМ: f0 / регистр / вибрато / полифония ──────────────────────
# Мануал §4.6: «вокал-стем анализ (vocal_stem_analysis.py — по demucs vocals.wav:
# f0/регистр/вибрато/полифония)». Контролёр поймал: vib_hz 3.06 и pitch_med 60.2
# в отчёте были посчитаны ПО СМЕСИ, где высоту в полосе 170-880 дают и инструменты.
VOCAL_CODE = r'''
import os; os.environ.setdefault("NUMBA_CPU_NAME","generic")
import warnings; warnings.filterwarnings("ignore")
import json, numpy as np, librosa
y, sr = librosa.load(%(path)r, sr=22050, mono=True)
hop = 512
f0, vflag, vprob = librosa.pyin(y, fmin=165, fmax=1200, sr=sr, frame_length=2048, hop_length=hop)
rms = librosa.feature.rms(y=y, hop_length=hop)[0][:len(f0)]
ok = np.isfinite(f0) & (vflag[:len(f0)]) & (rms > 0.06*np.max(rms))
res = {"кадров": int(len(f0)), "озвучено_проц": round(100*float(ok.mean()), 1)}
if ok.sum() > 50:
    midi = librosa.hz_to_midi(f0[ok])
    hz = f0[ok]
    res.update({
      "f0_медиана_Гц": round(float(np.median(hz)), 1),
      "f0_p5_Гц": round(float(np.percentile(hz, 5)), 1),
      "f0_p95_Гц": round(float(np.percentile(hz, 95)), 1),
      "медиана_MIDI": round(float(np.median(midi)), 1),
      "нота_медианы": ['C','C#','D','D#','E','F','F#','G','G#','A','A#','B'][int(round(np.median(midi)))%%12]
                      + str(int(round(np.median(midi)))//12 - 1),
      "амбитус_полутонов": round(float(np.percentile(midi,95)-np.percentile(midi,5)), 1)})
    # регистр по медиане f0 (границы певческих голосов)
    m = float(np.median(hz))
    res["регистр"] = ("бас/баритон" if m < 175 else "тенор/альт" if m < 260 else
                      "меццо" if m < 330 else "сопрано/дискант")
    # вибрато v2 (04.11.2026). Старый способ — один FFT по всей склеенной кривой — давал 3.0-3.4 Гц
    # у ЛЮБОГО трека, включая инструментальные: пик прилипал к нижнему краю полосы от переходов
    # между нотами. Теперь — внутри выдержанных нот (≥0.7 с, без разрывов и скачков ≥0.8 пт):
    # квадратичный тренд долой, спектр с окном Ханна, пик 3-9 Гц должен быть локальным максимумом
    # не на краю и ≥4× медианы спектра 1-15 Гц. Проверено: синтетика 5.5/6.5 Гц → 5.55/6.48,
    # без вибрато → None; Swingle Singers (прямой звук) — вибрато у 6 %% нот.
    midi_all = librosa.hz_to_midi(f0); hop_s = hop/sr
    segs, cur = [], []
    for i in range(len(ok)):
        if ok[i] and (not cur or abs(midi_all[i] - midi_all[cur[-1]]) < 0.8): cur.append(i)
        else:
            if len(cur)*hop_s >= 0.7: segs.append(cur)
            cur = [i] if ok[i] else []
    if len(cur)*hop_s >= 0.7: segs.append(cur)
    rates, depths = [], []
    for s in segs:
        x = midi_all[s]; tt = np.arange(len(x)); x = x - np.polyval(np.polyfit(tt, x, 2), tt)
        N = max(256, 1 << int(np.ceil(np.log2(len(x)*4))))
        sp = np.abs(np.fft.rfft(x*np.hanning(len(x)), N)); fr = np.fft.rfftfreq(N, d=hop_s)
        band = (fr >= 3) & (fr <= 9); ref = (fr >= 1) & (fr <= 15)
        if band.sum() < 3: continue
        k = int(np.argmax(np.where(band, sp, 0)))
        krai = fr[k] < 3.3 or fr[k] > 8.7 or sp[k] <= sp[k-1] or sp[k] <= sp[k+1]
        if not krai and sp[k] >= 4*np.median(sp[ref]) and np.std(x) > 0.05:
            rates.append(fr[k]); depths.append(np.sqrt(2)*np.std(x))
    res["вибрато_метод"] = "v2_ноты"
    res["выдержанных_нот"] = len(segs)
    res["вибрато_доля_нот"] = round(len(rates)/len(segs), 3) if segs else None
    res["вибрато_Гц"] = round(float(np.median(rates)), 2) if rates else None
    res["вибрато_глубина_полутонов"] = round(float(np.median(depths)), 3) if depths else None
    # джиттер именно голоса (а не смеси)
    d = np.abs(np.diff(hz))/(hz[:-1]+1e-9)
    res["джиттер_проц"] = round(float(np.mean(d))*100, 2)
# полифония: сколько одновременных высот держится в стеме.
# Считаем число заметных пиков хромы на кадр (порог 0.45 от максимума кадра).
C = librosa.feature.chroma_cqt(y=y, sr=sr, hop_length=hop)
loud = rms[:C.shape[1]] > 0.10*np.max(rms)
if loud.sum() > 10:
    Cl = C[:, :len(loud)][:, loud]
    Cn = Cl/(Cl.max(axis=0, keepdims=True)+1e-9)
    res["полифония_голосов"] = round(float(np.mean((Cn > 0.45).sum(axis=0))), 2)
else:
    res["полифония_голосов"] = None
print("\n@@JSON@@"); print(json.dumps(res, ensure_ascii=False))
'''

# ── 10. сходство с эталоном ─────────────────────────────────────────────────
SIM_CODE = r'''
import os; os.environ.setdefault("NUMBA_CPU_NAME","generic")
import warnings; warnings.filterwarnings("ignore")
import json, numpy as np, librosa
def prof(p):
    y, sr = librosa.load(p, sr=22050, mono=True)
    ch = librosa.feature.chroma_cqt(y=y, sr=sr).mean(1)
    m = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=20)
    f0 = librosa.yin(y, fmin=165, fmax=900, sr=sr, frame_length=2048, hop_length=512)
    rms = librosa.feature.rms(y=y, hop_length=512)[0][:len(f0)]
    ok = (f0 > 170) & (f0 < 880) & (rms > 0.25*np.max(rms))
    v = librosa.hz_to_midi(f0[ok]) if ok.sum() > 50 else np.array([60.0])
    return {"chroma": ch/(ch.sum()+1e-9), "mfcc": np.concatenate([m.mean(1), m.std(1)]),
            "pitch": np.histogram(v-np.median(v), bins=24, range=(-12,12), density=True)[0],
            "voiced": 100*float(ok.mean())}
cos = lambda a,b: float(np.dot(a,b)/((np.linalg.norm(a)*np.linalg.norm(b))+1e-9))
A = prof(%(path)r); B = prof(%(ref)r)
print("\n@@JSON@@"); print(json.dumps({
  "гармония": round(cos(B["chroma"],A["chroma"]),3),
  "тембр": round(cos(B["mfcc"],A["mfcc"]),3),
  "рисунок_мелодии": round(cos(B["pitch"],A["pitch"]),3),
  "голос_разница_пп": round(A["voiced"]-B["voiced"],1),
  "голос_эталона_проц": round(B["voiced"],1), "голос_трека_проц": round(A["voiced"],1)}, ensure_ascii=False))
'''

def md5(path, blk=1 << 20):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(blk), b""): h.update(b)
    return h.hexdigest()

CANON = os.path.join(WORK, "canon")

def canon_audio(path):
    """Канонизация входа. КРИТИЧНО: раньше .wav шёл в Essentia напрямую (её собственный
    ресемплер), а .mp3/.ogg — через ffmpeg на 16 кГц. Один и тот же трек в двух форматах
    давал РАЗНЫЕ числа: джиттер 16.47 против 13.67, MAEST Pop-Vocal 0.097 против 0.184.
    Теперь ЛЮБОЙ вход, включая уже готовый .wav, проходит один и тот же путь через ffmpeg:
    44.1 кГц моно для librosa/torch и 16 кГц моно для Essentia. Сравнение стало
    симметричным по построению, а не по везению.
    Возвращает (wav44, wav16)."""
    os.makedirs(CANON, exist_ok=True)
    tag = md5(path)[:12]
    w44 = os.path.join(CANON, tag + ".44k.wav")
    w16 = os.path.join(CANON, tag + ".16k.wav")
    if not os.path.exists(w44):
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", path,
                        "-ar", "44100", "-ac", "1", "-sample_fmt", "s16", w44], check=False)
    if not os.path.exists(w16):
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", w44,
                        "-ar", "16000", "-ac", "1", "-sample_fmt", "s16", w16], check=False)
    return (w44 if os.path.exists(w44) else path), (w16 if os.path.exists(w16) else path)

def to_wav16(path):
    """Совместимость со старыми вызовами: только 16 кГц из канонизации."""
    return canon_audio(path)[1]

def молчащие_падения(obj, путь="", найдено=None):
    """Детектор молчащих падений. Прошлая версия искала «ошибка» как КЛЮЧ — а драйвер
    пишет её и как СТРОКОВОЕ ЗНАЧЕНИЕ ("ошибка: ..."), и головы тогда молча не считались,
    а я отчитывался об успехе. Теперь обходим дерево целиком: ключи, строковые значения,
    пустые словари/списки и None."""
    if найдено is None: найдено = []
    if isinstance(obj, dict):
        if not obj: найдено.append((путь, "ПУСТОЙ словарь"))
        # Объявление законной пустоты привязано к ИМЕНИ поля, а не к блоку целиком:
        # иначе одно объявление глушило бы и все будущие поля этого же блока.
        _з = obj.get("ожидаемо_пусто")
        законные = set(_з) if isinstance(_з, (list, tuple)) else set()
        for k, v in obj.items():
            if k in законные and (v == [] or v == {}):
                continue          # производитель объявил пустоту законной ИМЕННО здесь

            p = путь + "/" + str(k)
            if "ошибк" in str(k).lower() or str(k) == "НЕТ":
                найдено.append((p, str(v)[:160]))
            молчащие_падения(v, p, найдено)
    elif isinstance(obj, list):
        if not obj: найдено.append((путь, "ПУСТОЙ список"))
        # Пустоту пропускаем ТОЛЬКО если рядом её объявили законной (ключ
        # "ожидаемо_пусто": true). Умолчание остаётся «пусто = подозрительно»:
        # список исключений по типу поля — это и есть способ вырастить молчащее падение.
        for i, v in enumerate(obj): молчащие_падения(v, "%s[%d]" % (путь, i), найдено)
    elif isinstance(obj, str):
        if "ошибк" in obj.lower() or "traceback" in obj.lower():
            найдено.append((путь, obj[:160]))
    elif obj is None:
        найдено.append((путь, "None"))
    return найдено

def find_stems(path):
    """ВСЕ стемы, а не только вокал. Раньше искался только *Vocals* — и drums/bass/other,
    физически лежащие на диске, драйвер молча игнорировал."""
    base = os.path.splitext(os.path.basename(path))[0]
    out = {}
    d4 = os.path.join(WORK, "demucs_out", "htdemucs", base)
    if os.path.isdir(d4):
        for s in ("vocals", "drums", "bass", "other"):
            f = os.path.join(d4, s + ".wav")
            if os.path.exists(f): out["4stem_" + s] = f
        # no_vocals — инструментальный стем ДВУХСТЕМНОГО режима demucs. Он не входил
        # в список, лежал на диске и молча выбрасывался: у шести дублей в анализ попал
        # ровно один стем из двух, и требование про инструментальную подложку
        # оказалось непроверяемым. Ровно тот же класс, что «bass как знаменатель».
        f = os.path.join(d4, "no_vocals.wav")
        if os.path.exists(f): out["2stem_demucs_instrumental"] = f
    for tag in ("Vocals", "Instrumental"):
        for f in glob.glob(os.path.join(SEPDIR, "*" + base + "*(" + tag + ")*.wav")):
            out["2stem_" + tag.lower()] = f; break
    return out

def run_allin1(wav44):
    """Структура verse/chorus по allin1 (мануал §4.5, отдельный venv).
    Вынесено в функцию, потому что теперь запускается ДО тональности:
    посегментный лад считается по границам этих сегментов."""
    al = os.environ.get("ALLIN1_PY") or os.path.expanduser("python")  # B-2: на 15.09 allin1 не установлен
    if not os.path.exists(al):
        return {"НЕТ": "venv allin1 не найден — структуры и второго голоса по метру нет"}
    try:
        od = os.path.join(WORK, "allin1_out")
        # на КАНОНИЧЕСКОМ файле, как и все остальные движки — иначе структура
        # считается по другому декодированию, чем метр и слух
        subprocess.run([al, "-m", "allin1.cli", wav44, "-o", od], capture_output=True, timeout=1800)
        j = os.path.join(od, os.path.splitext(os.path.basename(wav44))[0] + ".json")
        return json.load(open(j, encoding="utf-8")) if os.path.exists(j) else {"ошибка": "json не создан"}
    except Exception as e:
        return {"ошибка": repr(e)[:200]}

РОЛИ = ("исходник", "дубль", "победитель")

def analyze_one(path, ref=None, flamingo_on=True, роль=None, flamingo_otdelno=None):
    # Умолчания у роли НЕТ намеренно. Вторая линия обороны заведена ровно для вызовов
    # в обход CLI — и если бы умолчание было разрешающим («дубль»), то будущий батч-скрипт,
    # забывший передать роль, получил бы законно выглядящую пометку POL005 на исходнике
    # или победителе. То есть дыра открывалась бы именно там, где эта защита нужна.
    if роль not in РОЛИ:
        raise ValueError("POL005: роль обязательна и должна быть одной из %s, получено %r. "
                         "Умолчания нет намеренно." % (list(РОЛИ), роль))
    res = {"файл": os.path.basename(path), "путь": path, "md5": md5(path)}
    wav44, wav = canon_audio(path)
    res["канонизация"] = {"44к": os.path.basename(wav44), "16к": os.path.basename(wav),
        "правило": "любой вход, включая .wav, декодируется через ffmpeg одинаково — иначе два прогона одного трека дают разные числа"}
    # beat_this ПЕРВЫМ: его сетка нужна математике. Порядок был обратный, и математика
    # считалась на своей догадке, расходясь с измеренным метром.
    res["метр_beat_this"] = run(BEATS_CODE % {"path": wav44,
        "ckpt": BEAT_THIS_CKPT}, "beat_this")
    bt = res["метр_beat_this"] if isinstance(res["метр_beat_this"], dict) else {}
    bpm_bt = bt.get("bpm_сетки")
    bpb_bt = bt.get("долей_в_такте")
    bpb = int(round(bpb_bt)) if isinstance(bpb_bt, (int, float)) and bpb_bt else 4
    res["librosa_слух_живость_брак_математика"] = run(
        LIBROSA_CODE % {"here": HERE, "path": wav44,
                        "bpm": (repr(float(bpm_bt)) if bpm_bt else "None"), "bpb": bpb}, "librosa")
    res["головы_essentia"] = run(ESSENTIA_CODE % {"models": MODELS, "wav": wav}, "essentia")
    res["темп_и_krumhansl"] = run(TEMPO_KEY_CODE % {"wav44": wav44,
        "grid": (repr(float(bpm_bt)) if bpm_bt else "None"), "bpb": bpb}, "tempo")
    res["жанр_maest"] = run(MAEST_CODE % {"models": MAEST_DIR, "wav": wav}, "maest")
    # allin1 ДО тональности: посегментный лад считается по его границам
    res["структура_allin1"] = run_allin1(wav44)
    сегменты = [(s.get("start", 0), s.get("end", 0), s.get("label", "?"))
                for s in (res["структура_allin1"] or {}).get("segments", [])]
    res["тональность_5_профилей"] = run(KEY_CODE % {"wav44": wav44,
        "segments": repr(сегменты)}, "key5")
    stems = find_stems(path)
    if stems:
        res["стемы"] = {}
        for name, f in stems.items():
            res["стемы"][name] = run(STEM_CODE % {"path": f}, "stem-" + name)
        res["стемы"]["_файлы"] = stems
        # ВОКАЛ-СТЕМ отдельным блоком: f0/регистр/вибрато/полифония меряются
        # по выделенному голосу, а не по смеси (мануал §4.6).
        res["вокал_стем"] = {}
        for k in ("2stem_vocals", "4stem_vocals"):
            if k in stems:
                res["вокал_стем"][k] = run(VOCAL_CODE % {"path": stems[k]}, "vocal-" + k)
        if not res["вокал_стем"]:
            res["вокал_стем"] = {"НЕТ": "вокал-стема нет — f0/регистр/вибрато/полифония по голосу не посчитаны"}
    else:
        res["стемы"] = {"НЕТ": "разделение не прогнано — ни 2, ни 4 стема. Доля голоса и щипковость не проверены."}
        res["вокал_стем"] = {"НЕТ": "стемов нет"}
    if ref:
        # Защита от сравнения файла с самим собой. В прошлом прогоне --ref указывал
        # на тот же файл, и «сходство 1.000» выглядело как измерение, ничего не измеряя.
        if os.path.abspath(ref) == os.path.abspath(path) or md5(ref) == res["md5"]:
            res["сходство_с_эталоном"] = {"ПРОПУЩЕНО":
                "эталон побайтно совпадает с самим треком — сравнение бессмысленно, единицы ничего не значат"}
        else:
            ref44, _ = canon_audio(ref)
            res["сходство_с_эталоном"] = run(SIM_CODE % {"path": wav44, "ref": ref44}, "similarity")
    res["роль_файла"] = роль
    if flamingo_otdelno:
        # МАССОВЫЙ ПРОХОД (решение Laimis 03.11.2026, память massovyy-prohod-bazy): Flamingo
        # НЕ пропускается, а вынесен в отдельный шаг драйвера tools/baza/progon.py — обе модели,
        # один промпт, плюс свои вопросы агента. Вынесен потому, что квота ZeroGPU кончается, а
        # остальные движки ждать её не должны. Пометка называет файл, куда ответ ляжет; драйвер
        # не закрывает трек, пока этот файл не появится.
        res["flamingo"] = {"ВЫНЕСЕНО_В_ШАГ_ДРАЙВЕРА": "tools/baza/progon.py шаг flamingo",
                           "файл_результата": flamingo_otdelno, "роль_файла": роль}
    elif not flamingo_on:
        # ПРОПУСК ПО ПРАВИЛУ, а не молчаливое отсутствие блока. Разница принципиальная:
        # «блока нет» читается как сбой, «блок пропущен по правилу POL005» — как решение.
        # Детектор молчащих падений на объявленный пропуск не срабатывает.
        #
        # НО пометка обязана нести РОЛЬ файла и проверять собственную предпосылку.
        # Без роли она удостоверяла бы то, чего не знает: прогон ИСХОДНИКА с --no-flamingo
        # давал ту же законно выглядящую строку, детектор молчал, а POL005 нарушалось
        # при зелёном свете в данных. POL005 разрешает пропуск ТОЛЬКО на промежуточном дубле.
        if роль in ("исходник", "победитель"):
            res["flamingo"] = {"ошибка": "НАРУШЕНИЕ POL005: пропуск Flamingo запрещён для роли «%s». "
                "Правило разрешает пропуск только на промежуточных дублях." % роль,
                "роль_файла": роль}
        else:
            res["flamingo"] = {"ПРОПУЩЕНО_ПО_ПРАВИЛУ": "POL005", "роль_файла": роль,
            "правило": "Flamingo гоняется только по ИСХОДНИКУ трека и по ФИНАЛЬНОМУ победителю. "
                       "Промежуточные дубли Treblo и SUNO анализируются без него: суточная квота "
                       "ZeroGPU рассчитана примерно на один вызов, а кампания идёт по треку в день.",
            "решение": "Laimis, 2026-08-11",
            "что_это_НЕ_значит": "это не сбой и не пропущенный этап; остальные движки прогнаны полностью",
            "область_действия": "пометка закрывает ТОЛЬКО Flamingo и ТОЛЬКО на промежуточном дубле; "
                                "над любым другим движком она недействительна"}
    if flamingo_on and not flamingo_otdelno:
        try:
            sys.path.insert(0, HERE)
            from modern import flamingo
            # текст НЕ режем: прошлый обрез на 2500 знаках отсёк ровно ту фразу,
            # где Flamingo говорил про отсутствие ведущего пения и про «Sail Away»
            # НА КАНОНИЧЕСКОМ входе, как и все остальные движки. Раньше здесь стоял
            # сырой path — единственный движок, оставшийся на неканоническом входе,
            # и именно к нему была претензия про «другой вход».
            res["flamingo"] = {"текст": str(flamingo(wav44)), "вход": os.path.basename(wav44),
                "ОСТОРОЖНО": "на известных треках вспоминает, а не слушает; по генерациям врёт. Слабый сигнал."}
        except Exception as e:
            res["flamingo"] = {"ошибка": repr(e)[:200]}
    res["_детектор_молчащих_падений"] = [{"где": p, "что": v} for p, v in молчащие_падения(res)]
    return res

def самотест():
    """Каждая защита обязана быть выполнена хотя бы раз на ОТРИЦАТЕЛЬНОМ случае.
    Иначе «проверки пройдены» означает «ни одна не выстрелила». Правило контролёра,
    здесь оно распространено с проверок промпта на защиты драйвера.

        python3 full_analysis.py --selftest --role дубль x
    """
    из_ = {}
    # ПУНКТЫ 1-3 ГОНЯЮТ НАСТОЯЩИЙ CLI ПОДПРОЦЕССОМ. Первая версия этого самотеста
    # переписывала условие прямо здесь (`if роль in ("исходник","победитель")`) — то есть
    # проверяла копию условия, а не код. Такой тест зелен по построению и не заметил бы,
    # если бы защиту в драйвере удалили. Теперь вызывается сам файл, как его вызывает человек.
    def cli(*арг):
        r = subprocess.run([sys.executable, os.path.abspath(__file__)] + list(арг),
                           capture_output=True, text=True, timeout=120)
        return r.returncode, (r.stderr or "") + (r.stdout or "")
    к, т = cli("нет_такого_файла.wav", "--no-flamingo", "--role", "исходник")
    из_["CLI_запрещает_пропуск_на_исходнике"] = (к != 0 and "POL005" in т)
    к, т = cli("нет_такого_файла.wav", "--no-flamingo", "--role", "победитель")
    из_["CLI_запрещает_пропуск_на_победителе"] = (к != 0 and "POL005" in т)
    к, т = cli("нет_такого_файла.wav", "--no-flamingo")
    из_["CLI_требует_роль_обязательно"] = (к != 0 and "role" in т.lower())
    к, т = cli("нет_такого_файла.wav", "--no-flamingo", "--role", "дубль")
    из_["CLI_разрешает_пропуск_на_дубле"] = ("POL005" not in т)   # файла нет, но запрета быть не должно
    # ПРЯМОЙ ВЫЗОВ ФУНКЦИИ без роли — так её вызовет будущий батч-скрипт.
    try:
        analyze_one("нет_такого_файла.wav", flamingo_on=False)
        из_["функция_падает_без_роли"] = False
    except ValueError as e:
        из_["функция_падает_без_роли"] = "POL005" in str(e)
    except Exception:
        из_["функция_падает_без_роли"] = False
    try:
        analyze_one("нет_такого_файла.wav", flamingo_on=False, роль="кто_то_придумал")
        из_["функция_падает_на_чужой_роли"] = False
    except ValueError as e:
        из_["функция_падает_на_чужой_роли"] = "POL005" in str(e)
    except Exception:
        из_["функция_падает_на_чужой_роли"] = False
    # 4. детектор молчит на объявленном пропуске
    из_["детектор_молчит_на_объявленном"] = not молчащие_падения(
        {"flamingo": {"ПРОПУЩЕНО_ПО_ПРАВИЛУ": "POL005", "роль_файла": "дубль", "правило": "x",
                      "решение": "x", "что_это_НЕ_значит": "x", "область_действия": "x"}})
    # 5. детектор ловит НЕобъявленную пустоту
    из_["детектор_ловит_пустой_блок"] = bool(молчащие_падения({"flamingo": {}}))
    # 6. детектор ловит незаконный пропуск как ошибку
    из_["детектор_ловит_незаконный_пропуск"] = bool(молчащие_падения(
        {"flamingo": {"ошибка": "НАРУШЕНИЕ POL005", "роль_файла": "исходник"}}))
    # 7. детектор ловит None
    из_["детектор_ловит_None"] = bool(молчащие_падения({"flamingo": None}))
    print(json.dumps({"самотест_защит": из_, "все_сработали": all(из_.values())},
                     ensure_ascii=False, indent=1))
    return 0 if all(из_.values()) else 1

if __name__ == "__main__":
    if "--selftest" in sys.argv: sys.exit(самотест())
    ap = argparse.ArgumentParser()
    ap.add_argument("target"); ap.add_argument("--ref"); ap.add_argument("--out")
    ap.add_argument("--no-flamingo", action="store_true"); ap.add_argument("--no-sep", action="store_true")
    ap.add_argument("--flamingo-otdelno", metavar="ФАЙЛ",
                    help="Flamingo гоняет драйвер массового прохода отдельным шагом; сюда ляжет его ответ")
    ap.add_argument("--role", "--роль", dest="role", required=True, choices=list(РОЛИ),
                    help="роль файла в петле: исходник | дубль | победитель (POL005)")
    a = ap.parse_args()
    # Запрет ДО прогона, а не пометка после: не тратить час на анализ, который заведомо
    # нарушает правило. Роль обязательна — умолчания нет намеренно, чтобы её нельзя было
    # «забыть» и получить пропуск на исходнике.
    if a.no_flamingo and a.role in ("исходник", "победитель"):
        ap.error("POL005: --no-flamingo запрещён для роли «%s». Flamingo обязателен на исходнике "
                 "и на финальном победителе; пропуск разрешён только на промежуточных дублях." % a.role)
    files = sorted(glob.glob(os.path.join(a.target, "*"))) if os.path.isdir(a.target) else [a.target]
    files = [f for f in files if f.lower().endswith((".mp3",".ogg",".wav",".flac",".m4a"))]
    out = {}
    for f in files:
        print("=== %s" % os.path.basename(f), flush=True)
        out[os.path.basename(f)] = analyze_one(f, ref=a.ref, flamingo_on=not a.no_flamingo, роль=a.role,
                                               flamingo_otdelno=a.flamingo_otdelno)
    dst = a.out or os.path.join(a.target if os.path.isdir(a.target) else os.path.dirname(a.target), "full_analysis.json")
    json.dump(out, open(dst, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("записано:", dst)
