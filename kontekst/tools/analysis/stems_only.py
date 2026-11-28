# -*- coding: utf-8 -*-
"""
stems_only.py — блоки «стемы» и «вокал_стем» ТЕМ ЖЕ кодом, что и full_analysis.py,
но без повторного прогона остальных движков.

Зачем. full_analysis.py считает стемы только если они уже лежат в его рабочей папке
(WORK/demucs_out/htdemucs/<база>/ и WORK/sep/*(Vocals)*.wav). Если разделение сделано
после прогона, весь анализ пришлось бы гнать заново — а вместе с ним ушёл бы ещё один
вызов Flamingo, которого по суточной квоте ZeroGPU примерно один (POL005, мануал §4.12).

Почему импортом, а не копией кода: закон Л9 — эталон и дубли обязаны считаться ОДНИМ
кодом в ОДНОМ окне. Здесь используются те же STEM_CODE/VOCAL_CODE/find_stems/run из
full_analysis.py, поэтому числа сопоставимы с числами основного прогона побайтно.

    FULL_ANALYSIS_WORK=per_track/<трек>/_tmp/full_analysis \
    python3 tools/analysis/stems_only.py <исходный файл> --out <json>

Выход: {"стемы": {...}, "вокал_стем": {...}, "_файлы": {...}} — те же ключи, что
в full_analysis.py, чтобы блок можно было положить в его JSON без переименований.
"""
import os, sys, json, argparse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import full_analysis as FA


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("target")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    stems = FA.find_stems(a.target)
    if not stems:
        print("стемов не найдено. Где искались:", file=sys.stderr)
        print("  4 стема: %s" % os.path.join(FA.WORK, "demucs_out", "htdemucs",
                                             os.path.splitext(os.path.basename(a.target))[0]),
              file=sys.stderr)
        print("  2 стема: %s/*(Vocals|Instrumental)*.wav" % FA.SEPDIR, file=sys.stderr)
        sys.exit(1)

    res = {"стемы": {}, "вокал_стем": {}}
    for name, f in stems.items():
        res["стемы"][name] = FA.run(FA.STEM_CODE % {"path": f}, "stem-" + name)
    res["стемы"]["_файлы"] = stems
    for k in ("2stem_vocals", "4stem_vocals"):
        if k in stems:
            res["вокал_стем"][k] = FA.run(FA.VOCAL_CODE % {"path": stems[k]}, "vocal-" + k)
    if not res["вокал_стем"]:
        res["вокал_стем"] = {"НЕТ": "вокал-стема нет — f0/регистр/вибрато/полифония по голосу не посчитаны"}
    res["_чем_посчитано"] = {
        "код": "full_analysis.py STEM_CODE / VOCAL_CODE (импорт, не копия)",
        "рабочая_папка": FA.WORK,
        "правило": "тот же код и то же окно, что у основного прогона (Л9)",
    }

    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    print("записано:", a.out)
    for name in res["стемы"]:
        if name == "_файлы":
            continue
        v = res["стемы"][name]
        print("  %-28s %s" % (name, "ошибка" if "ошибка" in v else "ok"))


if __name__ == "__main__":
    main()
