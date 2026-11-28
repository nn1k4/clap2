# -*- coding: utf-8 -*-
"""
complexity.py — СТРУКТУРНЫЕ метрики трека (новый слой анализатора, 09.08.2026).
Перенос двух инструментов из работы о нормальности π (Laimis ↔ Claude, авг. 2026):

1. БЛОЧНАЯ СЛОЖНОСТЬ p(k) + теорема Морса–Хедлунд (теорема 21 работы):
   p(k) ≤ k хотя бы для одного k  ⟹  последовательность финально периодична.
   Нормальность даёт p(k) = |A|^k (максимум). Значит осмысленная музыка живёт
   МЕЖДУ периодичностью (p ограничена = тупой луп) и нормальностью (p = |A|^k =
   рваная бессвязица). Мера — энтропийная ставка h = lim log p(k)/k, нормируем
   на log|A|: h_norm ∈ [0,1]. 0 = луп, 1 = «нормальное»/случайное.

2. РАВНОРАСПРЕДЕЛЁННОСТЬ (критерий Вейля, теорема 1) + ОГРАНИЧЕННАЯ КОНЦЕНТРАЦИЯ
   (теорема о горячих точках, теорема 9): равнораспределённость ⟺ зануление всех
   коэффициентов Фурье; ненормальность ⟺ существует дуга с концентрацией > C.
   В музыке две окружности:
     - высотная (Z/12): |a_h| = насколько высотный класс сконцентрирован (тональность/
       модальность) против равнораспределённого (атональность/хроматика);
     - метрическая фаза (позиция онсета внутри такта): концентрация = где «горячие
       точки» ритма (акценты на 1 и 3 и т.п.), равнораспределённость = свободный дрейф.

ЧЕСТНЫЙ КОНТРОЛЬ: конечная выборка сама по себе завышает p(k). Поэтому каждая
величина считается ТАКЖЕ на перемешанном слове (shuffle), и сигналом структуры
считается РАЗНИЦА measured − shuffled, а не абсолютное значение.

Запускать отдельным процессом (librosa; без essentia в том же интерпретаторе).
CLI: python3 complexity.py <audio> [--stem vocals.wav] [--bpm 79]
"""
import os, sys, json, math
os.environ.setdefault('NUMBA_CPU_NAME', 'generic')
import numpy as np


# ---------- блочная сложность ----------

def block_complexity(word, kmax=8):
    """p(k) = число различных блоков длины k. Возвращает список p(1..kmax)."""
    n = len(word)
    out = []
    for k in range(1, kmax + 1):
        if n - k + 1 < 2:
            out.append(0)
            continue
        blocks = {tuple(word[i:i + k]) for i in range(n - k + 1)}
        out.append(len(blocks))
    return out


def entropy_rate(p, alphabet_size):
    """h_norm = наклон log p(k) по k, нормированный на log|A|.
    0 → периодика (Морс–Хедлунд), 1 → «нормальное» слово (максимум сложности)."""
    ks = [k for k in range(1, len(p) + 1) if p[k - 1] > 0]
    if len(ks) < 3 or alphabet_size < 2:
        return None
    y = [math.log(p[k - 1]) for k in ks]
    x = list(map(float, ks))
    xm, ym = sum(x) / len(x), sum(y) / len(y)
    den = sum((xi - xm) ** 2 for xi in x)
    slope = sum((xi - xm) * (yi - ym) for xi, yi in zip(x, y)) / den if den else 0.0
    return round(float(slope / math.log(alphabet_size)), 3)


def morse_hedlund_periodic(p):
    """Теорема 21: если p(k) ≤ k хотя бы для одного k — слово финально периодично."""
    for k in range(1, len(p) + 1):
        if 0 < p[k - 1] <= k:
            return True, k
    return False, None


def word_stats(word, alphabet_size, kmax=8, seed=0):
    """Сложность слова + контроль перемешиванием."""
    if len(word) < 12:
        return None
    p = block_complexity(word, kmax)
    h = entropy_rate(p, alphabet_size)
    per, kper = morse_hedlund_periodic(p)
    rng = np.random.default_rng(seed)
    sh = list(word); rng.shuffle(sh)
    p_sh = block_complexity(sh, kmax)
    h_sh = entropy_rate(p_sh, alphabet_size)
    return {
        'len': len(word), 'alphabet': alphabet_size,
        'p_k': p, 'h_norm': h,
        'h_norm_shuffled': h_sh,
        'structure_gain': (round(h_sh - h, 3) if (h is not None and h_sh is not None) else None),
        'morse_hedlund_periodic': per, 'periodic_at_k': kper,
        'sturmian_excess': ([p[k - 1] - (k + 1) for k in range(1, min(6, len(p)) + 1)]),
    }


# ---------- равнораспределённость: Вейль + горячие точки ----------

def weyl_coeffs(values_on_circle, hmax=6):
    """Критерий Вейля: |(1/N) Σ e(h·u_n)| для h=1..hmax. Все ≈0 ⟺ равнораспределено."""
    u = np.asarray(values_on_circle, dtype=float)
    if len(u) < 8:
        return None
    return [round(float(abs(np.mean(np.exp(2j * np.pi * h * u)))), 3) for h in range(1, hmax + 1)]


def concentration(values_on_circle, m):
    """Дискретная ограниченная концентрация (теорема 9): max по m равным дугам
    от (доля попаданий)·m. 1.0 = равнораспределено, m = всё в одной дуге."""
    u = np.asarray(values_on_circle, dtype=float) % 1.0
    if len(u) < 8:
        return None
    hist, _ = np.histogram(u, bins=m, range=(0.0, 1.0))
    return round(float(hist.max() / len(u) * m), 2)


def star_discrepancy(values_on_circle):
    """D*_N = sup_t |#{u<t}/N − t| — классическая мера отклонения от равномерности."""
    u = np.sort(np.asarray(values_on_circle, dtype=float) % 1.0)
    n = len(u)
    if n < 8:
        return None
    i = np.arange(1, n + 1)
    d = max(np.max(i / n - u), np.max(u - (i - 1) / n))
    return round(float(d), 3)


# ---------- извлечение символьных слов из аудио ----------

def pitch_words(y, sr):
    """Высотное слово из хромы: argmax хромы по кадрам, схлопывание повторов.
    Даёт (слово высотных классов, слово интервалов mod 12, вектор хромы)."""
    import librosa
    ch = librosa.feature.chroma_cqt(y=y, sr=sr, hop_length=512)
    strength = ch.max(axis=0)
    thr = np.percentile(strength, 35)          # отбрасываем неопределённые кадры
    pcs = [int(np.argmax(ch[:, t])) for t in range(ch.shape[1]) if strength[t] >= thr]
    word = [pcs[0]] if pcs else []
    for v in pcs[1:]:                          # схлопывание удержаний
        if v != word[-1]:
            word.append(v)
    iv = [(word[i + 1] - word[i]) % 12 for i in range(len(word) - 1)]
    return word, iv, ch.mean(axis=1)


def melody_word_from_stem(stem_path, sr=22050, dur=90.0, offset=20.0):
    """Мелодическое слово по чистому вокал-стему: pyin → полутона → интервалы."""
    import librosa
    y, sr = librosa.load(stem_path, sr=sr, mono=True, offset=offset, duration=dur)
    f0, vf, vp = librosa.pyin(y, fmin=165, fmax=1200, sr=sr, frame_length=2048)
    m = np.round(69 + 12 * np.log2(f0[np.isfinite(f0)] / 440.0)).astype(int)
    if len(m) < 12:
        return [], []
    notes = [int(m[0])]
    for v in m[1:]:
        if v != notes[-1]:
            notes.append(int(v))
    iv = [max(-12, min(12, notes[i + 1] - notes[i])) for i in range(len(notes) - 1)]
    return notes, iv


def rhythm_phase(y, sr, bpm=None, beats_per_bar=4):
    """Фаза онсетов внутри такта (окружность) + бинарное ритм-слово по 16-м."""
    import librosa
    oenv = librosa.onset.onset_strength(y=y, sr=sr)
    on_f = librosa.onset.onset_detect(onset_envelope=oenv, sr=sr)
    on_t = librosa.frames_to_time(on_f, sr=sr)
    if bpm is None:
        bpm = float(np.atleast_1d(librosa.feature.tempo(onset_envelope=oenv, sr=sr))[0])
    bar = 60.0 / bpm * beats_per_bar
    phase = (on_t % bar) / bar                              # фаза в такте ∈ [0,1)
    steps = beats_per_bar * 4                               # сетка 16-х
    grid = np.floor(phase * steps).astype(int)
    nbars = int(np.ceil(on_t.max() / bar)) if len(on_t) else 0
    binword = []
    if nbars:
        occupied = {(int(t // bar), g) for t, g in zip(on_t, grid)}
        for b in range(nbars):
            for s in range(steps):
                binword.append(1 if (b, s) in occupied else 0)
    return phase, binword, bpm


def analyze(path, stem=None, bpm=None, beats_per_bar=4, sr=22050, dur=120.0, offset=20.0):
    import librosa
    y, sr = librosa.load(path, sr=sr, mono=True, offset=offset, duration=dur)
    res = {'file': os.path.basename(path), 'window': f'{offset}-{offset + dur}s'}

    pc_word, iv_word, chroma_mean = pitch_words(y, sr)
    res['pitch_class_word'] = word_stats(pc_word, 12, seed=1)
    res['interval_word'] = word_stats(iv_word, 12, seed=2)

    # Вейль на высотной окружности Z/12: концентрация высотного содержания
    pc_circle = np.array(pc_word, dtype=float) / 12.0
    res['weyl_pitch'] = weyl_coeffs(pc_circle)
    res['pitch_concentration_12'] = concentration(pc_circle, 12)
    # DFT самой хромы (Lewin/Quinn): |a_5| — «диатоничность», |a_3| — октатоничность
    cm = chroma_mean / (chroma_mean.sum() + 1e-12)
    res['chroma_dft'] = [round(float(abs(np.sum(cm * np.exp(-2j * np.pi * h * np.arange(12) / 12)))), 3)
                         for h in range(1, 7)]

    phase, binword, bpm_used = rhythm_phase(y, sr, bpm, beats_per_bar)
    res['bpm_used'] = round(float(bpm_used), 1)
    res['onsets_n'] = int(len(phase))
    res['weyl_metric'] = weyl_coeffs(phase)
    res['metric_concentration_16'] = concentration(phase, 16)
    res['metric_discrepancy'] = star_discrepancy(phase)
    if len(phase) >= 8:
        hist, _ = np.histogram(phase % 1.0, bins=beats_per_bar * 4, range=(0, 1))
        top = np.argsort(hist)[::-1][:4]
        res['metric_hot_spots'] = [f'{int(t) // 4 + 1}.{int(t) % 4}' for t in top if hist[t] > 0]
    res['rhythm_word'] = word_stats(binword, 2, seed=3)

    if stem and os.path.exists(stem):
        notes, iv = melody_word_from_stem(stem)
        res['melody_notes_word'] = word_stats(notes, 24, seed=4)
        res['melody_interval_word'] = word_stats(iv, 25, seed=5)
    return res


if __name__ == '__main__':
    a = sys.argv[1:]
    path = a[0]
    stem = a[a.index('--stem') + 1] if '--stem' in a else None
    bpm = float(a[a.index('--bpm') + 1]) if '--bpm' in a else None
    bpb = int(a[a.index('--bar') + 1]) if '--bar' in a else 4
    print(json.dumps(analyze(path, stem, bpm, bpb), ensure_ascii=False, indent=1))
