# -*- coding: utf-8 -*-
r"""
Честная метрика для трека: близость к ЦЕНТРУ вкуса (taste_core_full),
со стабилизацией — эмбеддит трек N раз и усредняет, убирая дрожание
случайного аудио-сегмента. Поддерживает один файл И папку (--dir).

Запуск:
  python core_proximity.py "track.mp3"
  python core_proximity.py "track.mp3" --n 8
  python core_proximity.py --dir "per_track<трек>\suno\<плейлист>" --n 16 --core taste_core_center.npy
B-2 15.09.2026: ядра — cores (имя без пути ищется там); --core ОБЯЗАТЕЛЕН —
taste_core_full.npy сломан (побайтно = taste_core_dark.npy) и в clap2 не переносился.
Эмбеддинги библиотеки (embeddings_full.npy, files_full.json) — по-прежнему clap (в clap2 не переносились).

22.09.2026 — ПЕРЕПРОВЕРКА НА ПОВТОРЯЕМОСТЬ (журнал CORE_proximity_proverka_20260922):
  * старый способ (N=5 случайных сегментов) НЕВОСПРОИЗВОДИМ: на 6 дублях Torrini размах одного файла
    между тремя прогонами 0.033–0.134, порядок дублей разный во всех трёх прогонах, лидер менялся.
  * по умолчанию теперь ДЕТЕРМИНИРОВАННЫЕ окна 10 с (как blizost_k_originalu.py): два прогона побитово равны.
    Старый способ — под флагом --sluchayno.
  * «ближе к центру, чем X% библиотеки» в режиме окон НЕ ПЕЧАТАЕТСЯ: библиотека embeddings_full.npy
    построена ОДНИМ случайным сегментом на трек, а усреднение окон сдвигает косинус к ядру вверх на
    +0.07…+0.31 (8 из 8 треков, среднее +0.131) — процентиль был бы завышен (37 % → 76 %). Сравнимы
    только числа, посчитанные одним способом: дубли между собой. Ближайшие соседи из библиотеки —
    справка с той же оговоркой. Чтобы вернуть процентиль, нужна перепостройка библиотеки окнами.
"""
import os, sys, json, warnings
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING","1")
warnings.filterwarnings("ignore")
import numpy as np, laion_clap, soundfile as sf, librosa
from huggingface_hub import hf_hub_download

DATA_DIR   = r"clap" if os.name == "nt" else "clap"                 # библиотека эмбеддингов
CORES_DIR  = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "db", "cores")
EMB_PATH   = os.path.join(DATA_DIR,"embeddings_full.npy")
FILES_PATH = os.path.join(DATA_DIR,"files_full.json")
CORE_PATH  = None   # B-2: дефолтного ядра нет — taste_core_full.npy сломан
EXTS=(".mp3",".wav",".flac",".m4a",".ogg",".opus")
def short(p): return os.path.basename(p).replace(".mp3","")

# ---- аргументы: один трек или --dir ----
argv=sys.argv[1:]; N=5; folder=None; tracks=[]; corefile=CORE_PATH; SLUCHAYNO=False
i=0
while i<len(argv):
    a=argv[i]
    if a=="--n" and i+1<len(argv): N=int(argv[i+1]); i+=2; continue
    if a=="--sluchayno": SLUCHAYNO=True; i+=1; continue
    if a=="--dir" and i+1<len(argv): folder=argv[i+1]; i+=2; continue
    if a=="--core" and i+1<len(argv):
        corefile=argv[i+1]
        if not os.path.isabs(corefile): corefile=os.path.join(CORES_DIR,corefile)  # имя -> имя
        i+=2; continue
    tracks.append(a); i+=1
if folder:
    if not os.path.isdir(folder): sys.exit(f"Папка не найдена: {folder}")
    for r,_,ns in os.walk(folder):
        for n in ns:
            if n.lower().endswith(EXTS): tracks.append(os.path.join(r,n))
if not tracks: sys.exit("Дай путь к треку или --dir папка")
if not corefile: sys.exit("Укажи --core <ядро>: taste_core_center.npy / naktea / cinematic / dark (из cores). Дефолт full сломан.")
if not os.path.exists(corefile): sys.exit("Нет ядра: %s" % corefile)

ckpt=hf_hub_download(repo_id="lukewys/laion_clap",
                     filename="music_audioset_epoch_15_esc_90.14.pt")
model=laion_clap.CLAP_Module(enable_fusion=False, amodel="HTSAT-base")
model.load_ckpt(ckpt,verbose=False); model.eval()

E=np.load(EMB_PATH).astype(np.float32); En=E/np.linalg.norm(E,axis=1,keepdims=True)
files=json.load(open(FILES_PATH,encoding="utf-8"))
core=np.load(corefile); core=core/np.linalg.norm(core)
sims_lib=En@core   # близость всех треков библиотеки к ядру
print(f"[ядро] {os.path.basename(corefile)}")
print("[способ]", f"случайный сегмент, N={N} — НЕВОСПРОИЗВОДИМ, только для сравнения со старыми числами" if SLUCHAYNO
      else "детерминированные окна 10 с — тот же файл всегда даёт тот же вектор; процентиль к библиотеке не печатается (несравним)")

def okna(track):
    x,sr=sf.read(track,dtype="float32",always_2d=True); x=x.mean(axis=1)
    if sr!=48000: x=librosa.resample(x,orig_sr=sr,target_sr=48000); sr=48000
    w=int(10*sr); vs=[]
    for k in [x[j:j+w] for j in range(0,max(len(x)-w+1,1),w)]:
        if len(k)<w: k=np.pad(k,(0,w-len(k)))
        vs.append(np.asarray(model.get_audio_embedding_from_data(x=k.reshape(1,-1),use_tensor=False),dtype=np.float32).reshape(-1))
    return vs

def analyze(track):
    if SLUCHAYNO:
        vs=[np.asarray(model.get_audio_embedding_from_filelist(x=[track],use_tensor=False),dtype=np.float32).reshape(-1) for _ in range(N)]
    else:
        vs=okna(track)
    n=len(vs)
    vn=[x/np.linalg.norm(x) for x in vs]
    v=np.mean(vn,axis=0); v/=np.linalg.norm(v)
    jit=float(np.mean([vn[a]@vn[b] for a in range(n) for b in range(n) if a<b])) if n>1 else 1.0
    cos_core=float(v@core)
    pct=(sims_lib < cos_core).mean()*100 if SLUCHAYNO else None
    return v, jit, cos_core, pct

results=[]
for t in tracks:
    try: v,jit,cos_core,pct=analyze(t)
    except Exception as e:
        print(f"[пропуск] {short(t)[:40]}: {str(e)[:50]}"); continue
    results.append((t,jit,cos_core,pct,v))
    print("\n"+"="*60); print("ТРЕК:", short(t)); print("="*60)
    # стабильность = насколько похож звук в РАЗНЫХ частях трека.
    # Низкая = высокая динамика (дуга интро->кульминация, смены секций) — это НЕЙТРАЛЬНО,
    # часто признак выразительности. Гул метрикой НЕ определяется — только ухом.
    if   jit>0.90: stab="звук ровный по всей длине (мало динамических контрастов)"
    elif jit>0.75: stab="умеренная динамика — дуга/смены секций, норма для выразительного трека"
    else:          stab="сильные контрасты между частями (резкая дуга или разнородные секции) — оцени ухом"
    print(f"Стабильность эмбеддинга ({'прогонов' if SLUCHAYNO else 'окон 10 с'}): {jit:.3f}  ({stab})")
    if SLUCHAYNO:
        print(f"Близость к ЯДРУ: {cos_core:+.3f} | ближе к центру, чем {pct:.0f}% библиотеки (невоспроизводимо)")
    else:
        print(f"Близость к ЯДРУ: {cos_core:+.3f} | процентиль к библиотеке не считается: библиотека — один случайный сегмент, окна дают +0.07…+0.31")
    sims=En@v; order=np.argsort(-sims)
    print("Ближайшие треки (справка; библиотека — один случайный сегмент на трек):")
    for k in order[:5]: print(f"   {sims[k]:+.3f}  {short(files[k])[:48]}")

# ---- рейтинг дублей в папке ----
if folder and len(results)>1:
    print("\n"+"#"*60)
    print("РЕЙТИНГ ДУБЛЕЙ по близости к ядру (стаб = динамичность, не качество):")
    # сортировка по близости к ядру; стабильность показываем рядом как справку,
    # НЕ как оценку качества — финальный выбор за ухом.
    for t,jit,cos_core,pct,_ in sorted(results,key=lambda r:-r[2]):
        dyn = "ровный" if jit>0.90 else "динамичный" if jit>0.75 else "очень контрастный"
        pp=f"{pct:3.0f}%" if pct is not None else " — "
        print(f"   ядро {cos_core:+.3f} | {pp} | стаб {jit:.2f} ({dyn})  {short(t)[:40]}")
