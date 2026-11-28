# -*- coding: utf-8 -*-
"""
ПРИБОР №4: ПЕРЕКЛИЧКА ГОЛОСОВ (call-and-response) против ПЛОСКОГО ХОРА.

Ядро CORE1_sacred_heart_v3 прямо называет слоёную перекличку «единственным стабильным
источником полного зашло». Значит её надо уметь мерить.

КАК УСТРОЕН. Беру стем vocals (демукс уже отделил), режу на окна по 1.5 с, считаю в каждом
окне тембровый портрет — 20 MFCC плюс их разброс. Кластеризую окна на ДВА класса. Дальше
смотрю не на сами кластеры, а на то, КАК ОНИ ЧЕРЕДУЮТСЯ во времени:

  разделимость   — силуэт кластеризации. Если он низкий, значит двух разных голосов в
                   записи нет вовсе, и остальные числа читать бессмысленно. Это ворота.
  переключений   — сколько раз за минуту голос сменяется на другой.
  длина_хода     — средняя длина непрерывного куска одного голоса. У настоящей переклички
                   это единицы секунд; у плоского хора кластеры либо не разделяются, либо
                   сидят длинными кусками (куплет одним тембром, припев другим).
  P_смены        — вероятность, что следующее окно окажется другого класса. У настоящей
                   антифонии она высокая; у случайного дрожания около 0.5; у монолитного
                   хора близка к нулю.

ЧЕСТНО О ГРАНИЦАХ. Кластеризация на два класса не знает, что такое «голос». Она разделит
что угодно, что различается по тембру: куплет и припев, сухой и реверберированный участок,
вокал и его отсутствие. Поэтому силуэт — обязательные ворота, а не украшение. И поэтому
проверка ниже решает всё.

ПРОВЕРКА, БЕЗ КОТОРОЙ ПРИБОР НЕ ПРИНИМАЕТСЯ: «Sacred Heart v3» сделан по ядру, требовавшему
call-and-response, а «Libera style» — эталон желаемого. Оба обязаны показать перекличку
ВЫШЕ, чем дубли, забракованные ухом. Не покажут — прибор негодный, и я это скажу.
"""
import glob, json, os, warnings
import numpy as np
warnings.filterwarnings("ignore")
os.environ["NUMBA_CPU_NAME"] = "generic"
import librosa
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

# B-2 15.09.2026: входы — аргументами, выход — --out; контейнерные пути work убраны.
import sys
# запуск: python3 pereklichka.py --stems <папка htdemucs_6s> --out <файл.json> <имя> [<имя> ...]  (<папка>/<имя>/vocals.wav)
if "--stems" not in sys.argv or "--out" not in sys.argv:
    sys.exit("запуск: pereklichka.py --stems <папка htdemucs_6s> --out <файл.json> <имя> [...]")
КОРЕНЬ = sys.argv[sys.argv.index("--stems")+1]
ОКНО = 1.5

def мера(папка):
    p = os.path.join(папка, "vocals.wav")
    y, sr = librosa.load(p, sr=22050, mono=True)
    hop = 512
    rms = librosa.feature.rms(y=y, hop_length=hop)[0]
    # ИСПРАВЛЕНО 04.11.2026: раньше порог = 10 % от максимума САМОГО вокального стема, и в
    # инструментальном треке просочившийся оркестр давал «вокала 100 %» (Alla Figaro).
    # Теперь окно — голос, только если стем vocals громок ОТНОСИТЕЛЬНО СМЕСИ (сумма 6 стемов):
    # доля энергии вокала в окне ≥ 15 % и окно не тише 5 % от максимума смеси.
    смесь = np.zeros_like(y)
    for ст in glob.glob(os.path.join(папка, "*.wav")):
        z, _ = librosa.load(ст, sr=sr, mono=True)
        k = min(len(z), len(смесь)); смесь[:k] += z[:k]
    rms_смеси = librosa.feature.rms(y=смесь, hop_length=hop)[0]
    k = min(len(rms), len(rms_смеси)); rms, rms_смеси = rms[:k], rms_смеси[:k]
    доля_вок = rms**2 / np.maximum(rms_смеси**2, 1e-12)
    порог_смеси = 0.05*np.max(rms_смеси)
    кадров = int(ОКНО*sr/hop)
    M = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=20, hop_length=hop)
    X, времена = [], []
    for s in range(0, min(M.shape[1], len(rms))-кадров+1, кадров//2):      # шаг в половину окна
        если_тихо = (доля_вок[s:s+кадров].mean() < 0.15) or (rms_смеси[s:s+кадров].mean() < порог_смеси)
        if если_тихо: continue                               # молчание не голос
        кусок = M[:, s:s+кадров]
        X.append(np.concatenate([кусок.mean(axis=1), кусок.std(axis=1)]))
        времена.append(s*hop/sr)
    if len(X) < 12:
        return {"окон": len(X), "разделимость": None, "переключений_в_мин": None,
                "длина_хода_с": None, "P_смены": None, "вокала_%": None}
    X = StandardScaler().fit_transform(np.array(X))
    km = KMeans(n_clusters=2, n_init=10, random_state=0).fit(X)
    метки = km.labels_
    сил = float(silhouette_score(X, метки)) if len(set(метки)) > 1 else 0.0
    смен = int(np.sum(метки[1:] != метки[:-1]))
    длит = (времена[-1]-времена[0]) if len(времена) > 1 else 1.0
    ходы, тек = [], 1
    for i in range(1, len(метки)):
        if метки[i] == метки[i-1]: тек += 1
        else: ходы.append(тек); тек = 1
    ходы.append(тек)
    return {"окон": len(X), "разделимость": round(сил,3),
            "переключений_в_мин": round(60*смен/max(длит,1e-6),1),
            "длина_хода_с": round(float(np.mean(ходы))*ОКНО/2, 2),
            "P_смены": round(смен/max(len(метки)-1,1), 3),
            "вокала_%": round(min(100.0, 100*len(X)*(ОКНО/2)/ (len(y)/sr)), 1)}

if __name__ == "__main__":
    служебные = {sys.argv.index("--stems"), sys.argv.index("--stems")+1, sys.argv.index("--out"), sys.argv.index("--out")+1}
    имена = [a for k, a in enumerate(sys.argv) if k > 0 and k not in служебные]
    рез = []
    for имя in имена:
        п = os.path.join(КОРЕНЬ, имя)
        if not os.path.isdir(п): print("нет стемов:", имя); continue
        r = {"файл": имя.replace("_cut","")}; r.update(мера(п)); рез.append(r)
    json.dump(рез, open(sys.argv[sys.argv.index("--out")+1],"w",
                        encoding="utf-8"), ensure_ascii=False, indent=1)
    поля = ["окон","вокала_%","разделимость","переключений_в_мин","длина_хода_с","P_смены"]
    print("| файл | " + " | ".join(поля) + " |")
    print("|" + "---|"*(len(поля)+1))
    for r in рез:
        print("| %s | %s |" % (r["файл"], " | ".join(str(r[k]) for k in поля)))

    # --- ПРОВЕРКА
    эт = [r for r in рез if not r["файл"].startswith("b2")]
    дуб = [r for r in рез if r["файл"].startswith("b2")]
    print()
    print("=== ПРОВЕРКА: отделяются ли эталоны от дублей ===")
    for поле in ("разделимость","переключений_в_мин","P_смены","длина_хода_с"):
        э = [r[поле] for r in эт if r[поле] is not None]
        д = [r[поле] for r in дуб if r[поле] is not None]
        if len(э) < 2 or len(д) < 2: continue
        полное = min(э) > max(д) or max(э) < min(д)
        print("  %-20s эталоны %s | дубли мин %s среднее %.2f макс %s | ПОЛНОЕ РАЗДЕЛЕНИЕ: %s"
              % (поле, э, min(д), float(np.mean(д)), max(д), "ДА" if полное else "нет"))
    print()
    print("  Если ни по одному полю полного разделения нет — прибор негодный.")
