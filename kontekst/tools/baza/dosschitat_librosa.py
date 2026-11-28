#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Досчитать ОДИН блок librosa («слух / живость / брак / математика») full_analysis дома, не трогая остальные.
Ремонт 13.11.2026 (REMONT_KONVEYERA.md, сбой №16): у 12 треков партии Kaggle analiz-025 блок пуст —
подпроцесс убит снаружи (пустые stdout и stderr), в первые ~4 ч сессии; дома тот же код проходит за ~8 с.

    python3 dosschitat_librosa.py baza<трек> [...]   # только пустые
    python3 dosschitat_librosa.py --vse-pustye

Сетка — из уже записанного блока beat_this того же full_analysis.json (как в самом full_analysis).
Прежний full_analysis.json копируется в .
"""
import glob, json, os, re, shutil, subprocess, sys, tempfile

KOREN = 'clap2'; AN = KOREN + '/tools/analysis'; BAK = KOREN + '/_to_delete/bak_131126/full_analysis_librosa'
sys.path.insert(0, AN)


def wsl(p):
    return '<путь>' + p[0].lower() + p[2:].replace('\\', '/') if re.match(r'^[A-Za-z]:\\', p) else p


def blok_pust(fa):
    try: b = next(iter(fa.values())).get('librosa_слух_живость_брак_математика') or {}
    except (AttributeError, StopIteration): return False          # не тот формат файла — не трогать
    return isinstance(b, dict) and not (b.get('слух') or {})


def odin(d):
    f = os.path.join(d, 'full_analysis.json'); fa = json.load(open(f, encoding='utf-8'))
    if not blok_pust(fa): return 'уже есть'
    a = next(iter(fa.values()))
    bt = a.get('метр_beat_this') or {}
    bpm, bpb = bt.get('bpm_сетки'), bt.get('долей_в_такте')
    bpb = int(round(bpb)) if isinstance(bpb, (int, float)) and bpb else 4
    src = wsl(json.load(open(os.path.join(d, 'istochnik.json'), encoding='utf-8'))['put'])
    kod = re.search(r"LIBROSA_CODE = r'''(.*?)'''", open(AN + '/full_analysis.py', encoding='utf-8').read(), re.S).group(1)
    with tempfile.TemporaryDirectory() as tmp:
        w = os.path.join(tmp, 't44.wav')
        # тот же путь, что canon_audio: ffmpeg → 44.1 кГц моно
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-ac', '1', '-ar', '44100', w], check=True)
        py = os.path.join(tmp, 'lib.py')
        open(py, 'w', encoding='utf-8').write(kod % {'here': AN, 'path': w, 'bpm': repr(float(bpm)) if bpm else 'None', 'bpb': bpb})
        r = subprocess.run([sys.executable, py], capture_output=True, text=True, timeout=1800)
    out = r.stdout.strip(); i = out.rfind('@@JSON@@')
    try: blok = json.loads(out[i + 8:].strip() if i >= 0 else out)
    except Exception: return 'ОШИБКА код %s: %s' % (r.returncode, r.stderr[-300:])
    os.makedirs(BAK, exist_ok=True); shutil.copy2(f, os.path.join(BAK, os.path.basename(d) + '.json'))
    blok['_dosschitano'] = 'дома 13.11.2026 (tools/baza/dosschitat_librosa.py); на Kaggle analiz-025 блок был убит'
    a['librosa_слух_живость_брак_математика'] = blok
    json.dump(fa, open(f, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return 'досчитано'


if __name__ == '__main__':
    papki = sys.argv[1:]
    if papki == ['--vse-pustye']:
        papki = [os.path.dirname(f) for f in sorted(glob.glob(KOREN + '/baza/*/full_analysis.json'))
                 if blok_pust(json.load(open(f, encoding='utf-8')))]
    sys.path.insert(0, KOREN + '/tools/baza'); import svodka_treka
    for d in papki:
        try: st = odin(d)
        except Exception as e: st = 'ОШИБКА %r' % e
        if st == 'досчитано' and os.path.exists(os.path.join(d, 'SVODKA.json')): svodka_treka.sobrat(d)
        print(os.path.basename(d), st, flush=True)
