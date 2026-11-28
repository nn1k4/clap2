# -*- coding: utf-8 -*-
r"""
blizost_k_originalu.py — CLAP-близость КАЖДОГО дубля к САМОМУ ОРИГИНАЛУ (не к ядру вкуса).

Зачем отдельный прибор. `core_proximity.py` меряет близость к ядру вкуса, а мануал §4.10 требует
другой оси: «CLAP-близость к САМОМУ ОРИГИНАЛУ, калиброванная по его собственным соседям». Именно она
однажды совпала с ухом там, где поверхностные DSP-оси промахнулись: выбор уха имел МАКСИМУМ CLAP к
оригиналу (0.639), а трек, поставленный агентом первым по DSP, — минимум (0.257).

Эмбеддинг считается ТЕМ ЖЕ способом, что в `core_proximity.py` (Л9: разный код — несравнимые числа):
та же модель `music_audioset_epoch_15_esc_90.14.pt`, то же усреднение N прогонов с нормировкой каждого,
та же метрика стабильности (средний попарный косинус прогонов).

ЧЕСТНЫЕ ОГОВОРКИ, которые прибор печатает сам и которые нельзя опускать в отчёте:
  * близость к оригиналу — это НЕ «зайдёт». Закон №1: судит ухо. Мануал §4.10 и память
    `gates-calibrate-to-original`: оси не сводятся в один ранг и никого не отсеивают;
  * дрожание эмбеддинга (случайный аудио-сегмент) — порядка ±0.06 по промптам автосудьи.
    Разницу МЕНЬШЕ дрожания читать как «неразличимо», а не как место в таблице;
  * длительности дублей разные; CLAP берёт свой сегмент сам, поэтому N прогонов обязательны.

ЗАПУСК (нужен laion_clap — он есть только в Windows-venv venv):
  python.exe blizost_k_originalu.py ^
      --original "original.mp3" --n 8 --out "BLIZOST.json" "d1.ogg" "d2.ogg"
  (можно --dir <папка> вместо перечисления файлов)
"""
import os, sys, json, warnings
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
warnings.filterwarnings("ignore")
import numpy as np, laion_clap
from huggingface_hub import hf_hub_download

EXTS = (".mp3", ".wav", ".flac", ".m4a", ".ogg", ".opus")
ДРОЖАНИЕ = 0.06   # шум СТАРОГО (случайного) способа; у детерминированного он равен нулю по построению
ОКНО_С = 10.0     # длина окна детерминированного разбора, с
ДЕТЕРМИНИРОВАННО = True   # 17.09.2026: по умолчанию детерминированные окна. --sluchayno возвращает старый способ


def короткое(p):
    return os.path.splitext(os.path.basename(p))[0]


def разобрать(argv):
    global ДЕТЕРМИНИРОВАННО
    N, out, original, folder, files = 8, None, None, None, []
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--n" and i + 1 < len(argv): N = int(argv[i + 1]); i += 2; continue
        if a == "--out" and i + 1 < len(argv): out = argv[i + 1]; i += 2; continue
        if a == "--original" and i + 1 < len(argv): original = argv[i + 1]; i += 2; continue
        if a == "--dir" and i + 1 < len(argv): folder = argv[i + 1]; i += 2; continue
        if a == "--sluchayno": ДЕТЕРМИНИРОВАННО = False; i += 1; continue
        files.append(a); i += 1
    if folder:
        for r, _, ns in os.walk(folder):
            for n in sorted(ns):
                if n.lower().endswith(EXTS): files.append(os.path.join(r, n))
    return N, out, original, files


def main():
    N, out, original, files = разобрать(sys.argv[1:])
    if not original or not os.path.exists(original):
        sys.exit("нужен --original <путь к оригиналу> (существующий файл)")
    if not files:
        sys.exit("дай файлы дублей или --dir <папка>")
    отсутствуют = [f for f in files if not os.path.exists(f)]
    if отсутствуют:
        sys.exit("нет файлов: %s" % отсутствуют[:3])

    ckpt = hf_hub_download(repo_id="lukewys/laion_clap",
                           filename="music_audioset_epoch_15_esc_90.14.pt")
    model = laion_clap.CLAP_Module(enable_fusion=False, amodel="HTSAT-base")
    model.load_ckpt(ckpt, verbose=False); model.eval()

    def эмбеддинг_случайный(путь):
        """СТАРЫЙ способ: N прогонов, каждый берёт из файла СЛУЧАЙНЫЙ сегмент.
        Измерено 17.09.2026: невоспроизводим — см. журнал CLAP_blizost_ne_vosproizvodima_20260917."""
        vs = []
        for _ in range(N):
            v = model.get_audio_embedding_from_filelist(x=[путь], use_tensor=False)
            vs.append(np.asarray(v, dtype=np.float32).reshape(-1))
        vn = [x / np.linalg.norm(x) for x in vs]
        v = np.mean(vn, axis=0); v /= np.linalg.norm(v)
        стаб = float(np.mean([vn[a] @ vn[b] for a in range(N) for b in range(N) if a < b])) if N > 1 else 1.0
        return v, стаб, len(vn)

    def эмбеддинг_детерминированный(путь):
        """НОВЫЙ способ (17.09.2026): режем трек на ВСЕ непересекающиеся окна по ОКНО_С секунд,
        эмбеддим каждое и усредняем. Случайности нет вообще: тот же файл всегда даёт тот же вектор,
        и покрыт ВЕСЬ трек, а не случайный кусок. Это лечение найденной невоспроизводимости."""
        import soundfile as sf
        import librosa
        x, sr = sf.read(путь, dtype="float32", always_2d=True)
        x = x.mean(axis=1)
        if sr != 48000:
            x = librosa.resample(x, orig_sr=sr, target_sr=48000); sr = 48000
        w = int(ОКНО_С * sr)
        окна = [x[i:i + w] for i in range(0, max(len(x) - w + 1, 1), w)]
        if not окна: окна = [np.pad(x, (0, max(0, w - len(x))))]
        vs = []
        for k in окна:
            if len(k) < w: k = np.pad(k, (0, w - len(k)))
            v = model.get_audio_embedding_from_data(x=k.reshape(1, -1), use_tensor=False)
            vs.append(np.asarray(v, dtype=np.float32).reshape(-1))
        vn = [v / np.linalg.norm(v) for v in vs]
        v = np.mean(vn, axis=0); v /= np.linalg.norm(v)
        стаб = float(np.mean([vn[a] @ vn[b] for a in range(len(vn)) for b in range(len(vn)) if a < b])) if len(vn) > 1 else 1.0
        return v, стаб, len(vn)

    эмбеддинг = эмбеддинг_детерминированный if ДЕТЕРМИНИРОВАННО else эмбеддинг_случайный

    print("оригинал:", короткое(original), "| способ:",
          ("ДЕТЕРМИНИРОВАННЫЙ, окна по %.0f с" % ОКНО_С) if ДЕТЕРМИНИРОВАННО else ("случайный сегмент, N=%d" % N), flush=True)
    v0, стаб0, окон0 = эмбеддинг(original)
    print("оригинал: окон %d, разнородность по длине %.3f" % (окон0, стаб0), flush=True)

    строки = []
    for f in files:
        try:
            v, стаб, окон = эмбеддинг(f)
        except Exception as e:
            print("[пропуск] %s: %s" % (короткое(f), str(e)[:60]), flush=True); continue
        cos = float(v @ v0)
        строки.append({"файл": os.path.basename(f), "путь": f,
                       "близость_к_оригиналу": round(cos, 4),
                       "разнородность_по_длине": round(стаб, 3), "окон": окон})
        print("  %-28s близость %+.4f  окон %2d  разнородность %.3f" % (короткое(f)[:28], cos, окон, стаб), flush=True)

    строки.sort(key=lambda r: -r["близость_к_оригиналу"])
    лучший = строки[0]["близость_к_оригиналу"] if строки else None
    for r in строки:
        r["отставание_от_лидера"] = round(лучший - r["близость_к_оригиналу"], 4)
        r["различимо_прибором"] = bool(r["отставание_от_лидера"] >= ДРОЖАНИЕ)

    итог = {
        "оригинал": {"путь": original, "разнородность_по_длине": round(стаб0, 3), "окон": окон0},
        "способ": ("детерминированные непересекающиеся окна по %.0f с — тот же файл всегда даёт тот же вектор" % ОКНО_С)
                   if ДЕТЕРМИНИРОВАННО else ("случайный сегмент, N=%d прогонов — НЕВОСПРОИЗВОДИМ (журнал CLAP_blizost_ne_vosproizvodima_20260917)" % N),
        "модель": "laion_clap music_audioset_epoch_15_esc_90.14.pt, HTSAT-base, enable_fusion=False",
        "метод": "N=%d прогонов на файл, каждый нормирован, усреднён, снова нормирован — как в core_proximity.py (Л9)" % N,
        "метрика": "косинус между усреднёнными эмбеддингами дубля и оригинала",
        "шум_прибора": ДРОЖАНИЕ,
        "ОГОВОРКИ": [
            "близость к оригиналу НЕ предсказывает «зайдёт» — судит ухо (закон №1)",
            "разницу меньше %.2f читать как «неразличимо», а не как место в таблице" % ДРОЖАНИЕ,
            "оси не сводятся в один ранг и никого не отсеивают (мануал §4.10)"
        ],
        "результаты": строки
    }
    if out:
        with open(out, "w", encoding="utf-8") as fh:
            json.dump(итог, fh, ensure_ascii=False, indent=1)
        print("записано:", out)
    else:
        print(json.dumps(итог, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
