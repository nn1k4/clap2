# -*- coding: utf-8 -*-
"""
ПРИБОР №1: МЕЛОДИЧЕСКАЯ ЛОГИКА.

Laimis давно говорит, что мелодия должна иметь логику, и что я должен научиться её слышать.
Прибор не «слышит», он МЕРЯЕТ четыре вещи, из которых логика складывается:

  1. ВОЗВРАЩАЕТСЯ ЛИ ТЕМА. Строим self-similarity matrix по хроме, транспозиционно-инвариантную
     (12 сдвигов — тема, вернувшаяся в другой тональности, обязана засчитаться), затем fitness
     scape plot Мюллера. Fitness сегмента = гармоническое среднее precision и recall его
     семейства повторов. Берём максимум по сегментам длиной 3-15 с (тема) и 15-45 с (раздел).
     Это Structureness Indicator из Wu & Yang, собранный на libfmp — готового пакета нет.

  2. СКОЛЬКО МУЗЫКИ ВООБЩЕ ПОВТОРЯЕТСЯ. Matrix profile (stumpy) по контуру хромы: доля кадров,
     у которых нашёлся похожий кусок в другом месте трека. Отдельно считаем в двух режимах:
     normalize=False — буквальный повтор, normalize=True — повтор ФОРМЫ при другой высоте.
     Разница между ними и есть «повтор с вариацией», а не тупое копирование.

  3. ДЕРЖИТСЯ ЛИ ТОНАЛЬНЫЙ ЦЕНТР. Скользящее окно 10 с: сколько разных тональностей,
     средняя уверенность, и дрейф по Tonnetz — средняя длина шага в 6-мерном тональном
     пространстве. Блуждание = много центров при низкой уверенности и большом дрейфе.

  4. НЕ ХАОС ЛИ ЭТО. Энтропия хромы: 3.585 бита = все 12 ступеней равновероятны = центра нет.

ЧЕСТНО О ГРАНИЦАХ. Мелодию отдельным голосом из хора вытащить нечем — проверено в
исследовании: multi-f0 на SATB даёт 1-2 голоса из 4. Поэтому меряем по ХРОМЕ всего микса,
то есть по гармоническому контуру, а не по ведущей линии. Это ЗАМЕНИТЕЛЬ, и он может
не совпасть с тем, что Laimis называет мелодией. Именно поэтому прибор проверяется на его
вердиктах, а не объявляется работающим.

ПРОВЕРКА, БЕЗ КОТОРОЙ ПРИБОР НЕ ПРИНИМАЕТСЯ: он обязан отделить два эталона Laimis
(«Libera style», «Sacred Heart v3») от дублей, которые он забраковал, И поставить d1
(«мелодия кажется живой, имеющей какую-то логику») выше d5 («ничем не примечательная»).
Если не отделяет — прибор негодный, и я обязан это сказать, а не подкрутить порог.
"""
import glob, json, os, sys, warnings
import numpy as np
warnings.filterwarnings("ignore")
os.environ["NUMBA_CPU_NAME"] = "generic"
import librosa, libfmp.c3, libfmp.c4, stumpy

def признаки(путь, sr=22050):
    x, _ = librosa.load(путь, sr=sr, mono=True)
    # хрома CQT — гармонический контур, устойчив к тембру
    C = librosa.feature.chroma_cqt(y=x, sr=sr, hop_length=512)
    # давим до ~2 Гц: scape plot растёт как N^3, на 4 Гц уже неприемлемо (замерено в исследовании)
    X, Fs = libfmp.c3.smooth_downsample_feature_sequence(C, sr/512, filt_len=41, down_sampling=21)
    X = libfmp.c3.normalize_feature_sequence(X, norm="2")
    return x, sr, C, X, Fs

def тема_возвращается(X, Fs):
    S, _ = libfmp.c4.compute_sm_ti(X, X, L=8, tempo_rel_set=np.array([1]),
                                   shift_set=np.arange(12))     # 12 сдвигов = транспозиция
    S = libfmp.c4.normalization_properties_ssm(S)
    S = libfmp.c4.threshold_matrix(S, thresh=0.15, strategy="relative", scale=True, penalty=-2)
    SP = libfmp.c4.compute_fitness_scape_plot(S)[0]
    def си(l, u):
        lo, hi = int(l*Fs), min(int(u*Fs), SP.shape[0])
        return float(SP[lo:hi, :].max()) if hi > lo else 0.0
    return {"тема_3_15с": round(си(3,15),3), "раздел_15_45с": round(си(15,45),3),
            "макс_структурность": round(float(SP[int(2*Fs):, :].max()),3)}

def повторяемость(X, Fs):
    # одномерный ряд из хромы: индекс самой сильной ступени + её сила, склеенные в контур
    ряд = (np.argmax(X, axis=0).astype(float) + np.max(X, axis=0))
    m = max(4, int(4*Fs))                      # окно мотива 4 с
    if len(ряд) < 2*m + 10: return {"повтор_буквальный": None, "повтор_формы": None, "вариация": None}
    # ИСПРАВЛЕНО 04.11.2026: раньше порог = 25-й процентиль самого профиля, и доля ниже порога
    # была ≈0.25 у ЛЮБОГО трека по построению. Порог «случайные пары окон» тоже не годился (Largo 0.97):
    # ближайший сосед всегда ближе случайного куска. Теперь фон — тот же ряд, перемешанный блоками
    # по 1 с (5 перестановок): ступени и их статистика те же, мотивы длиной 4 с разрушены.
    # Порог = 5-й процентиль расстояний «трек → перемешанный трек». Повтор = окно, у которого
    # в самом треке есть сосед ближе, чем почти всё, что даёт случайность.
    # Проверка (10 треков пилота): Divano 0.73, Jane Weaver 0.73 (мантра, повтор слов и ходов) …
    # Largo 0.26 (89 % уникальных мелодических ходов) — порядок совпал с независимыми данными.
    rng = np.random.default_rng(0)
    b = max(1, int(round(Fs)))
    def доля(norm):
        mp = stumpy.stump(ряд, m=m, normalize=norm)[:, 0].astype(float)
        фон = []
        for _ in range(5):
            блоки = [ряд[i:i+b] for i in range(0, len(ряд), b)]; rng.shuffle(блоки)
            s = np.concatenate(блоки)
            фон.append(stumpy.stump(ряд, m=m, T_B=s, ignore_trivial=False, normalize=norm)[:, 0].astype(float))
        порог = np.percentile(np.concatenate(фон), 5)
        return float((mp <= порог).mean())
    б, ф = доля(False), доля(True)
    return {"повтор_буквальный": round(б,3), "повтор_формы": round(ф,3),
            "вариация": round(ф-б,3)}

def тональность(x, sr, C):
    # скользящее окно 10 с с шагом 5 с — свой Krumhansl, чтобы не зависеть от essentia
    KR_dur = np.array([6.35,2.23,3.48,2.33,4.38,4.09,2.52,5.19,2.39,3.66,2.29,2.88])
    KR_mol = np.array([6.33,2.68,3.52,5.38,2.60,3.53,2.54,4.75,3.98,2.69,3.34,3.17])
    hop = 512; кадров_в_окне = int(10*sr/hop); шаг = int(5*sr/hop)
    центры, силы = [], []
    for s in range(0, C.shape[1]-кадров_в_окне+1, шаг):
        ch = C[:, s:s+кадров_в_окне].mean(axis=1)
        if ch.sum() <= 0: continue
        ch = ch/ch.sum()
        лучш, сила = None, -1
        for i in range(12):
            for проф, лад in ((KR_dur,"dur"), (KR_mol,"mol")):
                r = np.corrcoef(ch, np.roll(проф/проф.sum(), i))[0,1]
                if r > сила: сила, лучш = r, (i, лад)
        центры.append(лучш); силы.append(сила)
    tn = librosa.feature.tonnetz(y=x, sr=sr)
    дрейф = float(np.linalg.norm(np.diff(tn, axis=1), axis=0).mean())
    смен = sum(1 for i in range(len(центры)-1) if центры[i] != центры[i+1])
    общ = C.mean(axis=1); общ = общ/общ.sum()
    энтр = float(-(общ[общ>0]*np.log2(общ[общ>0])).sum())
    return {"разных_центров": len(set(центры)), "смен_центра": смен,
            "уверенность": round(float(np.mean(силы)),3) if силы else None,
            "дрейф_tonnetz": round(дрейф,4), "энтропия_хромы": round(энтр,3)}

def мера(путь):
    x, sr, C, X, Fs = признаки(путь)
    r = {"файл": os.path.basename(путь)}
    r.update(тема_возвращается(X, Fs)); r.update(повторяемость(X, Fs)); r.update(тональность(x, sr, C))
    return r

if __name__ == "__main__":
    # B-2 15.09.2026: входы — аргументами, выход — --out; контейнерные пути user-data, work убраны.
    # запуск: python3 melodicheskaya_logika.py --out <файл.json> <аудио> [<аудио> ...]  (глобы допускаются)
    if "--out" not in sys.argv: sys.exit("запуск: melodicheskaya_logika.py --out <файл.json> <аудио> [...]")
    i = sys.argv.index("--out"); вых = sys.argv[i+1]; арг = sys.argv[1:i] + sys.argv[i+2:]
    файлы = sorted(p for a in арг for p in (glob.glob(a) or [a]))
    рез = []
    for p in файлы:
        print("считаю:", os.path.basename(p), flush=True)
        рез.append(мера(p))
    json.dump(рез, open(вых,"w",
                        encoding="utf-8"), ensure_ascii=False, indent=1)
    поля = ["тема_3_15с","раздел_15_45с","макс_структурность","повтор_буквальный",
            "повтор_формы","вариация","разных_центров","смен_центра","уверенность",
            "дрейф_tonnetz","энтропия_хромы"]
    print()
    print("| файл | " + " | ".join(поля) + " |")
    print("|" + "---|"*(len(поля)+1))
    for r in рез:
        print("| %s | %s |" % (r["файл"][:22], " | ".join(str(r[k]) for k in поля)))
