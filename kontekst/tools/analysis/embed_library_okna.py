# -*- coding: utf-8 -*-
r"""
Пересчёт CLAP-эмбеддингов ВСЕЙ библиотеки детерминированными окнами 10 с (решение Laimis 22.09.2026).

Зачем: embeddings_full.npy построена ОДНИМ случайным сегментом на трек (embed_full.py),
а core_proximity.py и blizost_k_originalu.py теперь считают трек окнами. Окна дают косинус к ядру выше
на +0.07…+0.31 (журнал CORE_proximity_proverka_20260922) — числа разных способов несравнимы (Л9).

Способ — ТОТ ЖЕ, что в core_proximity.py: sf.read → моно → 48 кГц → все непересекающиеся окна 10 с
(хвост дополняется нулями только если трек короче окна) → get_audio_embedding_from_data по одному окну →
нормировка → среднее → нормировка.

Список и порядок файлов — РОВНО files_full.json (3068), индексы совпадают со старой библиотекой.
Выход (library):
  embeddings_okna.npy   float32 [3068, 512]; строка ошибки = нули
  files_okna.json       тот же список
  meta_okna.json        по каждому индексу: окон, стабильность, декодер, ошибка; и сводка
Продолжение после обрыва: берёт уже посчитанные из meta_okna.json. Чекпоинт каждые 25 треков, запись атомарная.

Запуск (только Windows-venv):
  python.exe embed_library_okna.py [--limit K]
"""
import os, sys, json, time, warnings, traceback
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
warnings.filterwarnings("ignore")
import numpy as np, laion_clap, soundfile as sf, librosa
from huggingface_hub import hf_hub_download

KOREN = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT_DIR = os.path.join(KOREN, "db", "library")
SRC_FILES = r"files_full.json" if os.name == "nt" else "files_full.json"
EMB = os.path.join(OUT_DIR, "embeddings_okna.npy")
FIL = os.path.join(OUT_DIR, "files_okna.json")
META = os.path.join(OUT_DIR, "meta_okna.json")
OKNO_S = 10.0; SR = 48000; CHECK = 25

limit = None
if "--limit" in sys.argv: limit = int(sys.argv[sys.argv.index("--limit") + 1])

os.makedirs(OUT_DIR, exist_ok=True)
files = json.load(open(SRC_FILES, encoding="utf-8"))
n_all = len(files)
E = np.zeros((n_all, 512), dtype=np.float32)
meta = {"sposob": "детерминированные непересекающиеся окна 10 с, 48 кГц моно, get_audio_embedding_from_data по одному окну, среднее нормированных",
        "istochnik_spiska": SRC_FILES, "n": n_all, "po_indeksu": {}}
if os.path.exists(META) and os.path.exists(EMB):
    meta = json.load(open(META, encoding="utf-8"))
    E = np.load(EMB).astype(np.float32)
    assert E.shape == (n_all, 512), E.shape
    print("продолжение: готово", len(meta["po_indeksu"]), flush=True)

ckpt = hf_hub_download(repo_id="lukewys/laion_clap", filename="music_audioset_epoch_15_esc_90.14.pt")
model = laion_clap.CLAP_Module(enable_fusion=False, amodel="HTSAT-base")
model.load_ckpt(ckpt, verbose=False); model.eval()

def zapisat():
    for path, obj in ((EMB, None), (META, meta), (FIL, files)):
        tmp = path + ".tmp"
        if obj is None:
            with open(tmp, "wb") as f: np.save(f, E)
        else:
            json.dump(obj, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=0 if path == META else 1)
        os.replace(tmp, path)

def dekod(p):
    try:
        x, sr = sf.read(p, dtype="float32", always_2d=True); x = x.mean(axis=1); dec = "soundfile"
    except Exception:
        x, sr = librosa.load(p, sr=None, mono=True); x = x.astype(np.float32); dec = "librosa"
    if sr != SR: x = librosa.resample(x, orig_sr=sr, target_sr=SR)
    return x, dec

def okna(p):
    x, dec = dekod(p)
    w = int(OKNO_S * SR); vs = []
    for k in [x[j:j + w] for j in range(0, max(len(x) - w + 1, 1), w)]:
        if len(k) < w: k = np.pad(k, (0, w - len(k)))
        v = np.asarray(model.get_audio_embedding_from_data(x=k.reshape(1, -1), use_tensor=False), dtype=np.float32).reshape(-1)
        vs.append(v / np.linalg.norm(v))
    v = np.mean(vs, axis=0); v /= np.linalg.norm(v)
    n = len(vs)
    stab = float(np.mean([vs[a] @ vs[b] for a in range(n) for b in range(a + 1, n)])) if n > 1 else 1.0
    return v, n, stab, dec, len(x) / SR

t0 = time.time(); sdelano = 0
for i, p in enumerate(files):
    if str(i) in meta["po_indeksu"]: continue
    if limit is not None and sdelano >= limit: break
    t1 = time.time()
    try:
        v, n, stab, dec, dur = okna(p)
        E[i] = v
        meta["po_indeksu"][str(i)] = {"okon": n, "stab": round(stab, 4), "dekoder": dec, "dlit_s": round(dur, 2), "sek": round(time.time() - t1, 2)}
    except Exception as e:
        meta["po_indeksu"][str(i)] = {"oshibka": type(e).__name__ + ": " + str(e)[:200], "trace": traceback.format_exc()[-400:]}
    sdelano += 1
    if sdelano % CHECK == 0:
        zapisat()
        gotovo = len(meta["po_indeksu"]); tempo = (time.time() - t0) / sdelano
        print(f"{gotovo}/{n_all}  {tempo:.1f} с/трек  осталось ~{(n_all - gotovo) * tempo / 3600:.1f} ч", flush=True)

oshibok = sum(1 for r in meta["po_indeksu"].values() if "oshibka" in r)
meta["svodka"] = {"gotovo": len(meta["po_indeksu"]), "oshibok": oshibok, "zaversheno": len(meta["po_indeksu"]) == n_all,
                  "vremya": time.strftime("%Y-%m-%dT%H:%M:%S")}
zapisat()
print("ГОТОВО", meta["svodka"], flush=True)
