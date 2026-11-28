# -*- coding: utf-8 -*-
r"""
liveness_test.py — измеряет «живость» и «цифровой песок» в аудио-генерациях.
Отвечает на вопрос «мне кажется или SUNO правда звучит цифрово/неживо?».

Запуск (Windows, в venv где стоит librosa):
    venv\Scripts\python.exe liveness_test.py --dir suno_takes\suno
    python.exe liveness_test.py --dir <папка> --ref real_refs   (HF% уже в процентах; порог 0.16 — полюс Naíre)
    venv\Scripts\python.exe liveness_test.py --files "a.mp3" "b.mp3"

    # обход вложенных подпапок (suno_takes\suno + suno_takes\sunauto разом):
    venv\Scripts\python.exe liveness_test.py -r --dir suno_takes
По умолчанию берётся ТОЛЬКО верхний уровень папки. Флаг -r/--recursive включает
обход подпапок; в таблице к имени трека тогда добавляется имя родительской папки.

МЕТРИКИ (что значит каждая):
  HF%   — доля энергии в 8-11 кГц. «Цифровой песок» живёт здесь. Реальные эталоны 0.05-0.18.
          Выше 0.2 = избыточный верх/фиzz.
  crest — пик минус RMS, дБ. ГЛАВНЫЙ маркер «живости»: транзиенты не задавлены.
          Реальные 12.8-17.5. Ниже 13 = плотно/скомпрессировано = «неживо».
  dyn   — разброс громкости p95-p10, дБ. Музыка дышит.
  varC  — коэф. вариации спектрального центроида, %. Реальные ~29-48.
          Сильно выше (>65) = тембр «дёргается», нестабилен, не «живой».
  repet — сходство далёких кадров (>15 c) по MFCC. Выше = однотипнее по структуре.
          ВНИМАНИЕ: реальные треки тоже высокие (0.86-0.98) — метрика слабо различает.
  jitt% — микро-нестабильность высоты тона (yin). «Идеальность» голоса.
          Реальные 7-16%. Ниже ~7% = слишком ровно/синтетично.
          ОГОВОРКА: считается по всему миксу, не только по голосу — грубая оценка.
  grid% — разброс интервалов между битами. Низкий = жёсткая сетка. Ненадёжен на
          хоровом/свободном материале (beat-tracker шумит) — читать с осторожностью.
"""
import os, glob, argparse, warnings
import numpy as np
import librosa

warnings.filterwarnings("ignore")
SR = 22050


def analyze(path, offset=30.0, duration=60.0):
    """Считает все метрики по одному файлу. Возвращает dict."""
    y, sr = librosa.load(path, sr=SR, mono=True, offset=offset, duration=duration)
    if len(y) < sr * 5:  # слишком короткий фрагмент — берём с начала
        y, sr = librosa.load(path, sr=SR, mono=True, duration=duration)

    S = np.abs(librosa.stft(y, n_fft=2048))
    freqs = librosa.fft_frequencies(sr=sr, n_fft=2048)
    hf = (freqs >= 8000) & (freqs <= 11000)

    # доля энергии в ВЧ-полосе (spectral band energy) — «песок»
    hfpct = float(np.sum(S[hf] ** 2) / (np.sum(S ** 2) + 1e-9) * 100)

    # общая спектральная плоскостность (для справки; слабо различает)
    flat = float(librosa.feature.spectral_flatness(y=y).mean())

    # динамика и crest factor (пик-фактор) — главный маркер живости
    rms = librosa.feature.rms(y=y)[0]
    rdb = librosa.amplitude_to_db(rms + 1e-9)
    dyn = float(np.percentile(rdb, 95) - np.percentile(rdb, 10))
    crest = float(20 * np.log10((np.max(np.abs(y)) + 1e-9) / (np.sqrt(np.mean(y ** 2)) + 1e-9)))

    # вариативность тембра во времени (coefficient of variation)
    cent = librosa.feature.spectral_centroid(y=y, sr=sr)[0]
    varC = float(np.std(cent) / (np.mean(cent) + 1e-9) * 100)
    varR = float(np.std(rdb))

    # однотипность: косинус-сходство далёких (>15 c) кадров по MFCC
    mf = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=20)
    step = int(sr / 512)  # ~1 секунда
    Xm = np.array([mf[:, i:i + step].mean(1) for i in range(0, mf.shape[1] - step, step)])
    Xn = Xm / (np.linalg.norm(Xm, axis=1, keepdims=True) + 1e-9)
    Sm = Xn @ Xn.T
    n = len(Xn)
    far = [Sm[i, j] for i in range(n) for j in range(n) if j - i > 15]
    repet = float(np.mean(far)) if far else float("nan")

    # grid-lock: разброс интервалов между битами (inter-onset interval)
    try:
        _, beats = librosa.beat.beat_track(y=y, sr=sr, units="time")
        ioi = np.diff(beats)
        grid = float(np.std(ioi) / (np.mean(ioi) + 1e-9) * 100) if len(ioi) > 3 else float("nan")
    except Exception:
        grid = float("nan")

    # джиттер высоты тона — «идеальность» голоса
    try:
        f0 = librosa.yin(y, fmin=150, fmax=1000, sr=sr)
        f0 = f0[(f0 > 150) & (f0 < 1000)]
        jitt = float(np.mean(np.abs(np.diff(f0)) / (f0[:-1] + 1e-9)) * 100) if len(f0) > 50 else float("nan")
    except Exception:
        jitt = float("nan")

    return dict(HFpct=hfpct, flat=flat, dyn=dyn, crest=crest,
                varC=varC, varR=varR, repet=repet, grid=grid, jitt=jitt)


def collect(dirs, files, recursive=False):
    """Собирает список аудиофайлов из папок и явных путей.

    recursive=True — обходит вложенные подпапки (glob-шаблон '**' + recursive).
    """
    out = []
    # .m4a/.ogg/.opus добавлены: ElevenLabs отдаёт m4a, раньше такие файлы молча пропускались
    for d in dirs or []:
        for ext in ("mp3", "wav", "flac", "m4a", "ogg", "opus"):
            if recursive:
                pat = os.path.join(d, "**", f"*.{ext}")
                out += sorted(glob.glob(pat, recursive=True))
            else:
                out += sorted(glob.glob(os.path.join(d, f"*.{ext}")))
    out += list(files or [])
    # убираем дубликаты, сохраняя порядок (на случай пересечения папок/шаблонов)
    seen, uniq = set(), []
    for p in out:
        ap = os.path.abspath(p)
        if ap not in seen:
            seen.add(ap)
            uniq.append(p)
    return uniq


HEAD = f"{'track':<26}{'HF%':>7}{'crest':>7}{'dyn':>6}{'varC':>7}{'varR':>6}{'repet':>7}{'grid%':>7}{'jitt%':>7}"


def label(path, recursive=False):
    """Имя для таблицы. При обходе подпапок добавляем имя родительской папки,
    иначе одинаковые имена файлов в разных подпапках сольются."""
    stem = os.path.splitext(os.path.basename(path))[0]
    if recursive:
        parent = os.path.basename(os.path.dirname(path))
        if parent:
            return f"{parent}/{stem}"
    return stem


def row(name, m):
    return (f"{name[:25]:<26}{m['HFpct']:>7.2f}{m['crest']:>7.1f}{m['dyn']:>6.1f}"
            f"{m['varC']:>7.1f}{m['varR']:>6.1f}{m['repet']:>7.3f}{m['grid']:>7.1f}{m['jitt']:>7.2f}")


def verdict(m):
    """Вердикт по ИЗМЕРЕННОЙ способности метрик предсказывать «зашло / не зашло».

    Проверено на 13 понравившихся и 11 непонравившихся генерациях (09.07.2026):
        HF%   AUC 0.955, p=0.00009   -> ЕДИНСТВЕННЫЙ надёжный предиктор
        crest AUC 0.685              -> слабый, не решающий
        jitt  AUC 0.552              -> бесполезен (монета)
        НЧ    AUC 0.538              -> бесполезен
        CLAP-близость AUC 0.594, p=0.149 -> НЕ значима
    Порог HF% < 0.16 даёт 23/24 верных решения. Исключение: master 7 (0.36) — понравился.
    """
    flags = []
    # ГЛАВНОЕ: цифровой песок в 8-11 кГц
    if m["HFpct"] >= 0.16:
        flags.append(f"ПЕСОК: HF {m['HFpct']:.2f} >= 0.16 — почти всегда означает «не зайдёт»")
    # ниже — слабые сигналы, НЕ основание для отбраковки
    weak = []
    if m["crest"] < 12.5:
        weak.append(f"низкий crest {m['crest']:.1f} (слабый сигнал, AUC 0.685)")
    if m["varC"] > 65:
        weak.append(f"тембр дёргается varC {m['varC']:.0f}")
    if m["dyn"] < 4.8:
        weak.append(f"узкая динамика {m['dyn']:.1f} дБ")
    # джиттер БОЛЬШЕ НЕ ФЛАГ: он не различает (Borderline Glow 29.8 не зашёл, Lumena 6.1 зашла)
    out = "; ".join(flags) if flags else "песка нет (HF < 0.16) — главный фильтр пройден"
    if weak:
        out += "  |  слабые: " + "; ".join(weak)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", action="append", help="папка с аудио (можно несколько раз)")
    ap.add_argument("--files", nargs="*", help="явные пути к файлам")
    ap.add_argument("--ref", action="append", help="папка с РЕАЛЬНЫМИ эталонами для коридора")
    ap.add_argument("-r", "--recursive", action="store_true",
                    help="обходить вложенные подпапки внутри --dir и --ref")
    ap.add_argument("--offset", type=float, default=30.0)
    ap.add_argument("--duration", type=float, default=60.0)
    a = ap.parse_args()

    tests = collect(a.dir, a.files, a.recursive)
    refs = collect(a.ref, None, a.recursive)
    if not tests:
        raise SystemExit("Нечего анализировать: укажи --dir или --files")

    print(f"файлов на анализ: {len(tests)}" + (f" | эталонов: {len(refs)}" if refs else ""))
    print(HEAD)
    res = []
    for f in tests:
        nm = label(f, a.recursive)
        try:
            m = analyze(f, a.offset, a.duration)
        except Exception as e:
            print(f"{nm[:25]:<26} ОШИБКА: {e}")
            continue
        res.append((nm, m))
        print(row(nm, m), flush=True)

    if refs:
        print("\n--- РЕАЛЬНЫЕ ЭТАЛОНЫ (коридор) ---")
        print(HEAD)
        for f in refs:
            nm = label(f, a.recursive)
            try:
                m = analyze(f, a.offset, a.duration)
                print(row(nm, m), flush=True)
            except Exception as e:
                print(f"{nm[:25]:<26} ОШИБКА: {e}")

    print("\n=== ВЕРДИКТ (по коридорам реальной музыки) ===")
    for name, m in res:
        print(f"  {name[:32]:<34} {verdict(m)}")


if __name__ == "__main__":
    main()
