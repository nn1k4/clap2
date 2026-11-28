# -*- coding: utf-8 -*-
r"""
sheetsage2.py — лид-шит трека моделью m-a-p/SheetSage2: мелодия, аккорды, доли, тональность, структура.

Зачем отдельно от MuScriptor. MuScriptor пишет ВСЕ ноты всех голосов (и выдумывает инструменты),
а SheetSage2 отвечает на другой вопрос: какая здесь мелодия и какие под ней аккорды. Для нас это
второй источник к аккордам Essentia (своего у нас не было вовсе) и к тональности.

Запуск — ТОЛЬКО через своё окружение (жёсткие пины: torch 2.8.0, transformers 4.45.2, numpy 1.24.3),
рабочий venv не трогается:
    python tools/analysis/sheetsage2.py <аудио> --out <папка>

Почему звук читается нами, а не моделью: карточка требует FFmpeg 6.1 с разделяемыми библиотеками,
в WSL стоит 4.4.2 — torchaudio на нём не декодирует. Поэтому файл читается soundfile/librosa
(как во всех наших приборах) и передаётся моделью как волна с частотой дискретизации.

Лицензия весов CC BY-NC 4.0 — только некоммерческое использование (как и MuScriptor).
Закон №7: это ещё одна голова; её аккорды и тональность сверяются с Essentia, а не заменяют их.
"""
import argparse
import json
import os
import sys
import time

РЕПО = os.environ.get("SS2_REPO", "repo")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("audio")
    ap.add_argument("--out", required=True, help="папка для score.abc, transcription.mid, events.json, *.lab")
    ap.add_argument("--melody-only", action="store_true", help="только мелодия (режим для каверов)")
    ap.add_argument("--sr", type=int, default=24000, help="частота, к которой приводится звук перед моделью")
    а = ap.parse_args()

    if not os.path.exists(а.audio):
        sys.exit("нет файла: %s" % а.audio)
    os.makedirs(а.out, exist_ok=True)

    import numpy as np
    import soundfile as sf
    import librosa
    import torch
    from transformers import AutoModel

    t0 = time.time()
    x, sr = sf.read(а.audio, dtype="float32", always_2d=True)
    x = x.mean(axis=1)
    if sr != а.sr:
        x = librosa.resample(x, orig_sr=sr, target_sr=а.sr)
    длительность = len(x) / а.sr
    print("звук: %.1f с, %d Гц (декод soundfile, не ffmpeg)" % (длительность, а.sr), flush=True)

    модель = AutoModel.from_pretrained(РЕПО, trust_remote_code=True).eval().to(os.environ.get("SS2_DEVICE", "cpu"))
    print("модель загружена: %.0f с" % (time.time() - t0), flush=True)

    t1 = time.time()
    параметры = {"sampling_rate": а.sr, "output_dir": а.out}
    if а.melody_only:
        параметры["melody_only"] = True
    with torch.no_grad():
        итог = модель.transcribe(torch.from_numpy(np.ascontiguousarray(x)), **параметры)
    обрезано = 0.0
    # 06.11.2026: на 3 из 120 треков ABC не собирался из-за крошечного события в последние ~30 мс
    # («…cannot be represented on the decoded subbeat grid» / «shorter than the ABC subbeat grid»).
    # Транскрипция при этом цела. Отрезаем последнюю секунду и пересчитываем один раз.
    ошибка = итог.get("abc_error") if hasattr(итог, "get") else None
    if ошибка and not итог.get("abc") and "subbeat grid" in str(ошибка):
        обрезано = 1.0
        x = x[: max(0, len(x) - int(обрезано * а.sr))]
        print("ABC не собрался (%s) — отрезаю %.1f с с конца и пересчитываю" % (str(ошибка)[:120], обрезано), flush=True)
        with torch.no_grad():
            итог = модель.transcribe(torch.from_numpy(np.ascontiguousarray(x)), **параметры)
    счёт = time.time() - t1
    print("транскрипция: %.0f с (%.1fx от длительности)" % (счёт, счёт / длительность), flush=True)

    сводка = {"audio": os.path.abspath(а.audio), "длительность_с": round(длительность, 2),
              "секунд_счёта": round(счёт, 1), "ключи_результата": sorted(итог.keys()) if hasattr(итог, "keys") else str(type(итог)),
              "файлы": sorted(os.listdir(а.out)), "обрезано_с_конца_с": обрезано,
              "abc_error": (итог.get("abc_error") if hasattr(итог, "get") else None)}
    события = итог.get("events") if hasattr(итог, "get") else None
    if события:
        сводка["событий"] = len(события)
        сводка["первые_события"] = события[:5]
    json.dump(сводка, open(os.path.join(а.out, "SVODKA.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    print(json.dumps(сводка, ensure_ascii=False, indent=1, default=str)[:1200])


if __name__ == "__main__":
    main()
