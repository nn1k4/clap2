# -*- coding: utf-8 -*-
"""
ПРИБОР №5: ДЕТСКИЙ ТЕМБР (boys treble) против взрослого голоса.

Считаю СНАЧАЛА на исходных миксах, без отделения вокала. Причина прагматичная и честная:
демукс на корпусе идёт четыре минуты на файл, это пять часов на 83 фрагмента. Если признаки
разделяют классы уже на миксе — пять часов не нужны вовсе. Если не разделяют — тогда и
только тогда есть смысл платить за отделение вокала.

ПРИЗНАКИ. Взяты те, что физически связаны с возрастом и манерой, а не с продакшеном:
  f0_медиана, f0_разброс   — высота. Сама по себе НЕ различает мальчика и сопрано,
                             диапазоны пересекаются, но входит как один из признаков.
  вибрато_Гц, вибрато_центы — у детского хорового straight tone размах близок к нулю,
                             у обученного сопрано заметен. Считаю по контуру f0.
  певческая_форманта       — энергия 2.6-3.4 кГц к энергии до 2 кГц.
  наклон_спектра           — dB на октаву по логарифмическому спектру.
  центроид, полосы         — общая яркость и распределение энергии.
  MFCC 1-13                — тембровый портрет.

ГЛАВНАЯ ЗАЩИТА ОТ САМООБМАНА: кросс-валидация LEAVE-ONE-ARTIST-OUT. Ни один исполнитель
не попадает одновременно в обучение и проверку. Без этого модель выучит, как звучит запись
Libera, покажет прекрасную точность и будет бесполезна на треке от Treblo.

ИЗВЕСТНАЯ СЛАБОСТЬ, названная ДО счёта: в детском классе четыре коллектива, 16 треков из 21 —
Libera. Даже при честной группировке это проверка на четырёх точках. Любой результат идёт
с этой оговоркой.
"""
import glob, json, os, re, sys, warnings
import numpy as np
warnings.filterwarnings("ignore")
os.environ["NUMBA_CPU_NAME"] = "generic"
import librosa
import essentia.standard as es
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.model_selection import LeaveOneGroupOut

def признаки(путь):
    y, sr = librosa.load(путь, sr=44100, mono=True)
    if len(y) < sr: return None
    audio = y.astype(np.float32)
    # контур f0 ведущей линии
    pitch, conf = es.PredominantPitchMelodia(frameSize=2048, hopSize=512)(audio)
    зв = pitch[pitch > 0]
    f0м = float(np.median(зв)) if len(зв) else 0.0
    f0р = float(np.std(зв)) if len(зв) else 0.0
    # вибрато по контуру
    try:
        вч, вр = es.Vibrato(sampleRate=sr/512.0)(pitch.astype(np.float32))
        вч_з = вч[вч > 0]; вр_з = вр[вр > 0]
        виб_гц = float(np.median(вч_з)) if len(вч_з) else 0.0
        виб_ц = float(np.median(вр_з)) if len(вр_з) else 0.0
        виб_доля = float(len(вч_з)/max(len(вч),1))
    except Exception:
        виб_гц = виб_ц = виб_доля = 0.0
    S = np.abs(librosa.stft(y, n_fft=4096, hop_length=1024))**2
    f = librosa.fft_frequencies(sr=sr, n_fft=4096)
    полн = S.sum() + 1e-12
    певч = S[(f>=2600)&(f<=3400)].sum() / (S[f<2000].sum()+1e-12)
    полосы = [float(100*S[(f>=a)&(f<b)].sum()/полн) for a,b in
              ((0,200),(200,500),(500,1000),(1000,2000),(2000,4000),(4000,8000))]
    лог = np.log10(S.mean(axis=1)+1e-12); окт = np.log2(f+1e-6)
    м = (f>=100)&(f<=8000)
    наклон = float(np.polyfit(окт[м], 10*лог[м], 1)[0])
    cen = float(np.mean(librosa.feature.spectral_centroid(y=y, sr=sr)))
    mf = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=13).mean(axis=1)
    return ([f0м, f0р, виб_гц, виб_ц, виб_доля, float(певч), наклон, cen] + полосы + list(mf))

ИМЕНА = (["f0_медиана","f0_разброс","вибрато_Гц","вибрато_центы","вибрато_доля",
          "певческая_форманта","наклон_спектра","центроид"] +
         ["полоса_%d"%i for i in range(6)] + ["mfcc_%d"%i for i in range(13)])

if __name__ == "__main__":
    # B-2 15.09.2026: входы — аргументами, выход — --out; контейнерные пути user-data, work убраны.
    # запуск: python3 tembr.py --out <файл.json> [--dir <папка фрагментов класс__группа__NNN.mp3>]
    if "--out" not in sys.argv: sys.exit("запуск: tembr.py --out <файл.json> [--dir frag_mp3]")
    вых = sys.argv[sys.argv.index("--out")+1]
    папка = sys.argv[sys.argv.index("--dir")+1] if "--dir" in sys.argv else (r"frag_mp3" if os.name == "nt" else "frag_mp3")
    файлы = sorted(glob.glob(os.path.join(папка, "*.mp3")))
    X, y, гр, имена = [], [], [], []
    for p in файлы:
        if os.path.getsize(p) < 100_000: continue
        б = os.path.basename(p)
        кл, группа = б.split("__")[0], б.split("__")[1]
        в = признаки(p)
        if в is None: continue
        X.append(в); y.append(кл); гр.append(группа); имена.append(б)
    X = np.array(X); y = np.array(y); гр = np.array(гр)
    print("посчитано фрагментов:", len(X), dict(zip(*np.unique(y, return_counts=True))), flush=True)

    # --- задача: детский против ВСЕХ взрослых
    yb = (y == "детский").astype(int)
    logo = LeaveOneGroupOut()
    мод = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, class_weight="balanced"))
    верно = всего = 0
    попал_дет = всего_дет = 0
    ложных = всего_взр = 0
    по_группам = {}
    for обуч, тест in logo.split(X, yb, groups=гр):
        г = гр[тест][0]
        мод.fit(X[обуч], yb[обуч])
        п = мод.predict(X[тест])
        верно += int((п == yb[тест]).sum()); всего += len(тест)
        if yb[тест][0] == 1:
            попал_дет += int(п.sum()); всего_дет += len(тест)
        else:
            ложных += int(п.sum()); всего_взр += len(тест)
        по_группам[г] = "%d/%d верно" % (int((п==yb[тест]).sum()), len(тест))
    print()
    print("=== LEAVE-ONE-ARTIST-OUT (ни один артист не в обучении и проверке одновременно) ===")
    print("  общая точность: %.1f%% (%d из %d)" % (100*верно/всего, верно, всего))
    print("  детских пойманo: %d из %d" % (попал_дет, всего_дет))
    print("  ложных тревог на взрослых: %d из %d" % (ложных, всего_взр))
    print()
    print("  по группам детского класса:")
    for г in ("libera","prizeman","agnew","all_angels"):
        if г in по_группам: print("    %-12s %s" % (г, по_группам[г]))
    print()
    # какие признаки вообще разделяют — считаем разрыв в сигмах на всём наборе
    print("=== РАЗРЫВ ПО ОТДЕЛЬНЫМ ПРИЗНАКАМ (детский против взрослых) ===")
    ряды = []
    for i, имя in enumerate(ИМЕНА):
        a, b = X[yb==1, i], X[yb==0, i]
        с = np.sqrt((a.var()+b.var())/2) + 1e-9
        ряды.append((abs(a.mean()-b.mean())/с, имя, a.mean(), b.mean()))
    ряды.sort(reverse=True)
    for д, имя, am, bm in ряды[:8]:
        print("  %-20s разрыв %.2fσ   детский %.3f | взрослый %.3f" % (имя, д, am, bm))

    json.dump({"признаки": ИМЕНА, "X": X.tolist(), "класс": y.tolist(),
               "группа": гр.tolist(), "файлы": имена},
              open(вых,"w",encoding="utf-8"),
              ensure_ascii=False)
