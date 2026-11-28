# -*- coding: utf-8 -*-
"""
ПОДХОД, КОТОРЫЙ Я ДОЛЖЕН БЫЛ ВЗЯТЬ С САМОГО НАЧАЛА: автотеггинг.

Вместо того чтобы изобретать приборы под каждое понятие Laimis, беру готовые модели
Essentia, обученные на сотнях тысяч треков, и прошу их описать трек тегами с
вероятностями. Один проход по аудио даёт эмбеддинг discogs-effnet, дальше десяток
голов читают его почти мгновенно.

ЧТО СЧИТАЕТСЯ:
  genre_discogs400  — 400 стилей Discogs (Classical---Choral, Electronic---New Age ...)
  mtg_jamendo_instrument — 40 инструментов
  mtt               — 50 тегов MagnaTagATune, самая надёжная голова (PR-AUC 0.37)
  mtg_jamendo_moodtheme — 56 настроений, самая СЛАБАЯ голова (PR-AUC 0.14)
  voice_instrumental, gender, mood_* , danceability

ПРОФИЛЬ ДОВЕРИЯ, установленный ЗАРАНЕЕ по официальным метрикам и по независимому
замеру на хоре Libera:
  жанр и стиль          — верить (ROC-AUC 0.95, на Libera дал Classical---Choral 0.59)
  теги mtt              — верить умеренно (PR-AUC 0.37)
  инструменты           — ПРОВЕРЯТЬ (PR-AUC 0.20; на a cappella хоре выдал piano 0.24)
  настроение            — слабый сигнал (PR-AUC 0.14)
  gender                — НЕ ВЕРИТЬ (на хоре мальчиков говорит female 0.64)

Последнее совпало с тем, что мы уже намерили сами: мой классификатор детского тембра
провалился ровно на этом же, а Suno на женском голосе говорил male tenor. Это системная
дыра всей области, а не мой частный промах.

ПРОВЕРКА: прогоняю на двух эталонах Laimis и восьми дублях и смотрю, воспроизводят ли
теги его вердикты — прежде всего про рояль в d1, d3, d7, где у меня уже есть работающий
прибор для сверки.
"""
import glob, json, os, warnings
import numpy as np
warnings.filterwarnings("ignore")
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "3"
import essentia.standard as es

# B-2 15.09.2026: входы — аргументами, выход — --out; контейнерные пути user-data, work убраны.
М = os.environ.get("CLAP2_MODELS") or (r"models" if os.name == "nt" else "models")
import sys
ГОЛОВЫ = [
    ("genre_discogs400", "serving_default_model_Placeholder", "PartitionedCall:0", 6),
    ("mtg_jamendo_instrument", "model/Placeholder", "model/Sigmoid", 8),
    ("mtt", "model/Placeholder", "model/Sigmoid", 8),
    ("mtg_jamendo_moodtheme", "model/Placeholder", "model/Sigmoid", 5),
]
ДВОЙНЫЕ = ["voice_instrumental", "gender", "mood_acoustic", "mood_relaxed",
           "mood_sad", "mood_happy", "mood_aggressive", "danceability"]

def классы(имя):
    p = os.path.join(М, имя + "-discogs-effnet-1.json")
    if not os.path.exists(p):
        return None
    return json.load(open(p, encoding="utf-8")).get("classes")

def _загрузить(путь):
    """Essentia MonoLoader падает на .ogg/.opus/.m4a («Unsupported codec») — известная ловушка;
    такие файлы сначала декодируются ffmpeg в wav 16 кГц моно во временный файл (B-2 15.09.2026)."""
    if путь.lower().endswith((".wav", ".mp3", ".flac")):
        return es.MonoLoader(filename=путь, sampleRate=16000, resampleQuality=4)()
    import subprocess, tempfile
    with tempfile.TemporaryDirectory() as tmp:
        w = os.path.join(tmp, "x.wav")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", путь, "-ac", "1", "-ar", "16000", w], check=True)
        return es.MonoLoader(filename=w, sampleRate=16000, resampleQuality=4)()

def описать(путь):
    audio = _загрузить(путь)
    emb = es.TensorflowPredictEffnetDiscogs(
        graphFilename=os.path.join(М, "discogs-effnet-bs64-1.pb"),
        output="PartitionedCall:1")(audio)
    из = {}
    for имя, вх, вых, топ in ГОЛОВЫ:
        pb = os.path.join(М, имя + "-discogs-effnet-1.pb")
        if not os.path.exists(pb): continue
        кл = классы(имя)
        p = es.TensorflowPredict2D(graphFilename=pb, input=вх, output=вых)(emb).mean(axis=0)
        if кл is None or len(кл) != len(p): continue
        порядок = np.argsort(-p)[:топ]
        из[имя] = [(кл[i], round(float(p[i]), 3)) for i in порядок]
    for имя in ДВОЙНЫЕ:
        pb = os.path.join(М, имя + "-discogs-effnet-1.pb")
        if not os.path.exists(pb): continue
        кл = классы(имя)
        p = es.TensorflowPredict2D(graphFilename=pb, input="model/Placeholder",
                                   output="model/Softmax")(emb).mean(axis=0)
        if кл is None or len(кл) != len(p): continue
        i = int(np.argmax(p))
        из[имя] = (кл[i], round(float(p[i]), 3))
    return из

if __name__ == "__main__":
    # запуск (WSL python3 — essentia): python3 opisanie.py --out <файл.json> <аудио> [...]
    if "--out" not in sys.argv: sys.exit("запуск: opisanie.py --out <файл.json> <аудио> [...]")
    i = sys.argv.index("--out"); вых = sys.argv[i+1]; арг = sys.argv[1:i] + sys.argv[i+2:]
    файлы = sorted(p for a in арг for p in (glob.glob(a) or [a]))
    рез = {}
    for p in файлы:
        имя = os.path.basename(p).replace(".mp3","").replace(".ogg","")
        try:
            рез[имя] = описать(p)
        except Exception as e:
            print("ошибка на", имя, e); continue
        r = рез[имя]
        print("=== %s ===" % имя)
        for k in ("genre_discogs400","mtg_jamendo_instrument","mtt"):
            if k in r:
                print("  %-24s %s" % (k, ", ".join("%s %.2f"%(a,b) for a,b in r[k][:6])))
        for k in ("voice_instrumental","gender"):
            if k in r: print("  %-24s %s %.2f" % (k, r[k][0], r[k][1]))
        print(flush=True)
    json.dump(рез, open(вых,"w",
                        encoding="utf-8"), ensure_ascii=False, indent=1)
