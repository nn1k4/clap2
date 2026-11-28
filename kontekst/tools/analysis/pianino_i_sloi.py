# -*- coding: utf-8 -*-
"""
ПРИБОР №2: ФОРТЕПИАНО НА ПЕРЕДНЕМ ПЛАНЕ (исполнение POL007).
ПРИБОР №3: СЛОЁНОСТЬ ВОКАЛА.

Оба строятся на 6-стемной модели htdemucs_6s, у которой есть ОТДЕЛЬНЫЙ стем piano —
это единственный доступный способ спросить у машины «сколько тут рояля» напрямую,
а не гадать по спектру.

ПРИБОР №2 даёт три числа:
  piano_к_вокалу  — отношение энергии стема piano к энергии стема vocals (в дБ).
                    Положительное = рояль громче голосов. Ровно то, на что жалуется Laimis.
  piano_доля      — доля энергии рояля во всём миксе.
  piano_пик       — 90-й перцентиль громкости рояля к медиане микса: ловит случай,
                    когда рояль тихий в среднем, но выпирает в проигрышах.

ПРИБОР №3 даёт четыре числа по стему vocals:
  многоголосие    — среднее число одновременных высот (essentia MultiPitchKlapuri).
                    ВАЖНО И ЧЕСТНО: унисон тридцати человек даст 1, как и соло. Прибор
                    меряет число РАЗНЫХ ВЫСОТ, а не число певцов. Это не то же самое,
                    что «слоёность», но ближайшее, что вообще существует.
  доля_3плюс      — доля кадров, где звучит 3+ разных высот. Плоский унисонный хор
                    сюда почти не попадает, слоёный SATB попадает часто.
  энтропия_хромы_вокала — гармоническая плотность именно голосов, без инструментов.
  ширина_стерео   — отношение боковой составляющей к средней в полосе 200-2000 Гц.
                    Слоёные дубли обычно разводят по панораме. ОГОВОРКА: это меряет работу
                    звукорежиссёра, а не музыку, и на моно-записи бесполезно.

ПРОВЕРКА ПРИБОРА №2 (жёсткая): Laimis назвал рояль на переднем плане в d1, d3 и d7 и не
назвал в остальных. Прибор обязан отделить эти три от пяти других. Не отделит — негодный.
ПРОВЕРКА ПРИБОРА №3: эталоны Laimis должны показать слоёность выше, чем дубли, про
которые он сказал «голос хора не очень разнообразный».
"""
import glob, json, os, warnings
import numpy as np
warnings.filterwarnings("ignore")
os.environ["NUMBA_CPU_NAME"] = "generic"
import librosa
import essentia.standard as es

# B-2 15.09.2026: входы — аргументами, выход — --out; контейнерные пути user-data, work убраны.
import sys
# запуск (WSL python3 — essentia+librosa):
#   python3 pianino_i_sloi.py --stems <папка htdemucs_6s> --out <файл.json> <имя>=<исходник> [...]
#   <папка>/<имя>/{piano,vocals,drums,bass,other,guitar}.wav — стемы: python3 -m demucs -n htdemucs_6s -o <tmp> <исходник>
if "--stems" not in sys.argv or "--out" not in sys.argv:
    sys.exit("запуск: pianino_i_sloi.py --stems <папка htdemucs_6s> --out <файл.json> <имя>=<исходник> [...]")
КОРЕНЬ = sys.argv[sys.argv.index("--stems")+1]

def дб(a, b):
    return 20*np.log10((a+1e-9)/(b+1e-9))

def рояль(папка):
    def rms(имя):
        p = os.path.join(папка, имя + ".wav")
        if not os.path.exists(p): return None, None
        y, sr = librosa.load(p, sr=44100, mono=True)
        env = librosa.feature.rms(y=y, hop_length=512)[0]
        return float(np.sqrt(np.mean(y**2))), env
    п, п_env = rms("piano"); в, _ = rms("vocals")
    части = {}
    полн = 0.0
    for имя in ("drums","bass","other","vocals","guitar","piano"):
        r, _ = rms(имя)
        if r is not None: части[имя] = r; полн += r**2
    полн = np.sqrt(полн)
    пик = np.percentile(п_env, 90) if п_env is not None else 0.0
    return {"piano_к_вокалу_дБ": round(float(дб(п, в)),1),
            "piano_доля_%": round(float(100*(п**2)/(полн**2+1e-12)),1),
            "piano_пик_к_миксу_дБ": round(float(дб(пик, полн)),1),
            "энергии_стемов": {k: round(v,4) for k,v in части.items()}}

def слои(папка, исходник):
    p = os.path.join(папка, "vocals.wav")
    y, sr = librosa.load(p, sr=44100, mono=True)
    audio = y.astype(np.float32)
    C = librosa.feature.chroma_cqt(y=y, sr=sr, hop_length=512)
    ch = C.mean(axis=1); ch = ch/(ch.sum()+1e-12)
    энтр = float(-(ch[ch>0]*np.log2(ch[ch>0])).sum())
    # стерео берём из ИСХОДНОГО файла: демукс пишет стемы в стерео, но панорама голосов
    # интереснее в оригинале, где её задавал сервис
    yl, _ = librosa.load(исходник, sr=44100, mono=False)
    шир = None
    if yl.ndim == 2 and yl.shape[0] == 2:
        M = (yl[0]+yl[1])/2; S = (yl[0]-yl[1])/2
        b, a = None, None
        Ms = np.abs(librosa.stft(M, n_fft=2048)); Ss = np.abs(librosa.stft(S, n_fft=2048))
        f = librosa.fft_frequencies(sr=44100, n_fft=2048)
        пол = (f>=200)&(f<=2000)
        шир = round(float(20*np.log10((Ss[пол].mean()+1e-9)/(Ms[пол].mean()+1e-9))),1)
    # 04.11.2026: MultiPitchKlapuri НЕГОДЕН — на синтетике 1, 2, 3 и 4 ноты даёт ровно 2 высоты в каждом
    # кадре. MuScriptor на вокальном стеме тоже не годится (Largo: 8 голосов Swingle → одна линия;
    # Churchyard: голос записан «роялем» с аккордами). Теперь — basic-pitch (Spotify, многоголосный):
    # синтетика 1/2/3/4 голоса → 1/2/3/4. Сетка 50 мс, считаются только моменты, где голос звучит.
    from basic_pitch.inference import predict
    from basic_pitch import ICASSP_2022_MODEL_PATH
    _, _, ноты = predict(p, ICASSP_2022_MODEL_PATH)
    мн = None; д2 = None; д3 = None
    if ноты:
        нач = np.array([x[0] for x in ноты]); кон = np.array([x[1] for x in ноты])
        сетка = np.arange(0, кон.max(), 0.05)
        z = np.array([int(((нач <= s) & (кон > s)).sum()) for s in сетка]); z = z[z > 0]
        if len(z):
            мн = round(float(z.mean()), 2); д2 = round(float(100*(z >= 2).mean()), 1); д3 = round(float(100*(z >= 3).mean()), 1)
    return {"многоголосие": мн, "метод_слоёв": "basic-pitch",
            "доля_2плюс_%": д2,
            "доля_3плюс_%": д3,
            "энтропия_хромы_вокала": round(энтр,3),
            "ширина_стерео_дБ": шир}

if __name__ == "__main__":
    служебные = {sys.argv.index("--stems"), sys.argv.index("--stems")+1, sys.argv.index("--out"), sys.argv.index("--out")+1}
    исходники = dict(a.split("=", 1) for k, a in enumerate(sys.argv) if k > 0 and k not in служебные and "=" in a)
    рез = []
    for имя, ист in исходники.items():
        папка = os.path.join(КОРЕНЬ, имя)
        if not os.path.isdir(папка):
            print("НЕТ СТЕМОВ:", имя); continue
        r = {"файл": имя.replace("_cut","")}
        r.update(рояль(папка)); r.update(слои(папка, ист))
        рез.append(r); print("посчитан:", имя, flush=True)
    json.dump(рез, open(sys.argv[sys.argv.index("--out")+1],"w",
                        encoding="utf-8"), ensure_ascii=False, indent=1)
    поля = ["piano_к_вокалу_дБ","piano_доля_%","piano_пик_к_миксу_дБ",
            "многоголосие","доля_3плюс_%","энтропия_хромы_вокала","ширина_стерео_дБ"]
    print()
    print("| файл | " + " | ".join(поля) + " |")
    print("|" + "---|"*(len(поля)+1))
    for r in рез:
        print("| %s | %s |" % (r["файл"], " | ".join(str(r[k]) for k in поля)))
