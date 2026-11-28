#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Большой пересчёт ремонта конвейера (REMONT_KONVEYERA.md, «После ремонта»): новые замеры для описания по частям.

    python3 sobrat.py <имя ноутбука> --uchetka ealexina --dataset ealexina/<датасет> \
        --treki <файл json: [папка, ...]> [--tyazh <файл json: папки для тяжёлой модели голоса>]
    KAGGLE_CONFIG_DIR=acc3 kaggle kernels push -p pereschet<имя>

По каждому треку (решение Laimis 21.11.2026: тяжёлая модель голоса — только хоровые и любимые):
  все:      htdemucs_6s + UVR Voc_FT → sloi.py (слои, провалы голоса) и manera_golosa.py (SwiftF0); SongFormer (части);
  тяжёлые:  BS-Roformer 1297 (голос) → karaoke becruily (солист / хор) → razdel.json (громкость окнами 1 с),
            ключи как в пилоте pilot-002: golos_bs1297__vocals, solist_hor__vocals, solist_hor__instrumental.
Звук назад не идёт — только JSON/NPZ. Две T4 — два рабочих процесса (CUDA_VISIBLE_DEVICES 0 и 1).
Аудио в датасете: <папка>.<ext> или r<ранг 4 цифры>.<ext> (датасет пилота baza-flamingo-001).
Выход: working<папка>/{sloi.json, manera_golosa.json, f0_swift.npz, songformer.json, pilot/razdel/razdel.json}, SVOD.json.
"""
import argparse, base64, json, os

KOREN = 'clap2'
MODELI = {'golos_bs1297': 'model_bs_roformer_ep_317_sdr_12.9755.ckpt', 'solist_hor': 'mel_band_roformer_karaoke_becruily.ckpt'}

RABOCHIJ = r'''# рабочий процесс одного GPU: python3 rab.py <номер 0|1>
import subprocess, os, sys, time, json, glob, shutil, traceback
N = int(sys.argv[1]); Z = json.load(open('zadanie.json')); W = 'working'; C = '<путь>'; MD = 'modeli'
ENV = dict(os.environ, CUDA_VISIBLE_DEVICES=str(N)); ENV_UVR = dict(ENV, LD_LIBRARY_PATH=Z['libs'])
LOG = open('rab%d.log' % N, 'a')
def sh(c, ok=False, env=ENV):
    t = time.time(); LOG.write('\n$ %s\n' % c); LOG.flush()
    r = subprocess.run(['bash', '-o', 'pipefail', '-c', c], text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env)
    LOG.write(r.stdout[-2500:] + '\n[код %d, %.0f с]\n' % (r.returncode, time.time() - t)); LOG.flush()
    if r.returncode and not ok: raise SystemExit('ОШИБКА: ' + c[:200])
    return r.returncode, r.stdout
def razdelit(vhod, model, vyh):
    os.makedirs(vyh, exist_ok=True)
    sh('audio-separator "%s" -m %s --output_dir "%s" --output_format WAV --model_file_dir %s 2>&1 | grep -v -i "it/s" | tail -6' % (vhod, model, vyh, MD), ok=True, env=ENV_UVR)
    return sorted(glob.glob(vyh + '/*.wav'))
for i, (papka, src, tyazh) in enumerate(Z['treki']):
    if i % 2 != N: continue
    d = W + '/' + papka; tmp = '<путь>' + papka; os.makedirs(d, exist_ok=True); os.makedirs(tmp, exist_ok=True)
    zap = {'papka': papka, 'gpu': N, 'tyazh': tyazh, 'sek_po_shagam': {}}; t = time.time()
    def shag(imya, t1): zap['sek_po_shagam'][imya] = round(time.time() - t1)
    try:
        wav = tmp + '/trek.wav'
        sh('ffmpeg -v error -y -i "%s" -vn -ac 2 -ar 44100 "%s"' % (src, wav))
        sh('ffmpeg -v error -y -i "%s" -vn -ac 1 -ar 24000 "%s/sf_in/%s.wav"' % (src, W, papka))
        t1 = time.time(); sh('python -m demucs -n htdemucs_6s -o %s/d6 "%s" 2>&1 | tail -2' % (tmp, wav)); shag('demucs6', t1)
        t1 = time.time(); fs = razdelit(wav, 'UVR-MDX-NET-Voc_FT.onnx', tmp + '/sep'); shag('uvr', t1)
        vok = next((f for f in fs if '(Vocals)' in f), None)
        st = tmp + '/d6/htdemucs_6s/trek'
        t1 = time.time(); sh('python %s/sloi.py %s --out %s/sloi.json %s' % (C, st, d, ('--uvr "%s"' % vok) if vok else '')); shag('sloi', t1)
        if vok:
            t1 = time.time()
            sh('python %s/manera_golosa.py "%s" --out %s/manera_golosa.json --krivaya %s/f0_swift.npz' % (C, vok, d, d)); shag('manera', t1)
        if tyazh:
            fajly = {}
            t1 = time.time()
            for f in razdelit(wav, Z['modeli']['golos_bs1297'], tmp + '/bs'):
                fajly['golos_bs1297__' + os.path.basename(f).split('_(')[-1].split(')')[0].lower()] = f
            shag('bs1297', t1)
            golos = fajly.get('golos_bs1297__vocals')
            if golos:
                t1 = time.time()
                for f in razdelit(golos, Z['modeli']['solist_hor'], tmp + '/sh'):
                    fajly['solist_hor__' + os.path.basename(f).split('_(')[-1].split(')')[0].lower()] = f
                shag('solist_hor', t1)
            if 'golos_bs1297__vocals' not in fajly: raise RuntimeError('BS-1297 не дал голос: ' + str(sorted(fajly)))
            sh('python gromk.py %s/gromk.json %s' % (tmp, ' '.join('"%s"' % f for f in fajly.values())))
            g = json.load(open(tmp + '/gromk.json')); os.makedirs(d + '/pilot/razdel', exist_ok=True)
            json.dump({'status': 'gotovo', 'modeli': Z['modeli'], 'dorozhki': sorted(fajly),
                       'gromkost_db_1s': {k: g[os.path.basename(f)] for k, f in fajly.items()}, 'istochnik': 'pereschet ' + Z['imya']},
                      open(d + '/pilot/razdel/razdel.json', 'w'), ensure_ascii=False)
        zap['status'] = 'gotovo'
    except BaseException:
        zap['status'] = 'oshibka'; zap['oshibka'] = traceback.format_exc()[-1500:]
    zap['sek'] = round(time.time() - t)
    json.dump(zap, open(d + '/_zap.json', 'w'), ensure_ascii=False)
    shutil.rmtree(tmp, ignore_errors=True)
'''

KOD = r'''# Kaggle: большой пересчёт ремонта конвейера clap2. Сгенерировано env/kaggle/pereschet/sobrat.py.
import subprocess, os, base64, time, json, glob, shutil
T0 = time.time()
def sh(c, ok=False, tail=3000, env=None, cwd=None):
    t = time.time(); print('\n$ ' + c, flush=True)
    r = subprocess.run(['bash', '-o', 'pipefail', '-c', c], text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env, cwd=cwd)
    print(r.stdout[-tail:], flush=True); print('[код %d, %.0f с]' % (r.returncode, time.time() - t), flush=True)
    if r.returncode and not ok: raise SystemExit('ОШИБКА: ' + c)
    return r.returncode, r.stdout
W = 'working'; C = '<путь>'; os.makedirs(C, exist_ok=True); os.makedirs('modeli', exist_ok=True)
for imya, b64 in SKRIPTY.items(): open(C + '/' + imya, 'wb').write(base64.b64decode(b64))
open('rab.py', 'w').write(RABOCHIJ)
open('gromk.py', 'w').write(r"""
import sys, json, numpy as np, soundfile as sf
out = {}
for p in sys.argv[2:]:
    x, sr = sf.read(p, dtype='float32', always_2d=True); m = x.mean(1); n = sr
    k = max(1, len(m) // n); e = (m[:k * n].reshape(k, n) ** 2).mean(1)
    out[p.split('/')[-1]] = [int(round(max(-90.0, v))) for v in 10 * np.log10(e + 1e-12)]
json.dump(out, open(sys.argv[1], 'w'))
""")
SVOD = {'imya': IMYA, 'ustanovka_s': {}, 'treki': {}}
sh('nvidia-smi --query-gpu=name,memory.total --format=csv; nproc; free -g | head -2; df -h <путь> | tail -1')
sh('pip -q install uv 2>&1 | tail -1'); UVP = 'uv pip install -q -p '
t = time.time()
sh('uv venv -q -p 3.10 vm')
sh(UVP + 'python torch==2.8.0 torchaudio==2.8.0 numpy==2.2.6 scipy==1.15.3 demucs==4.0.1 dora_search==0.1.12 '
   'julius==0.2.7 openunmix==1.3.0 lameenc einops==0.8.1 soundfile==0.12.1 swift-f0==0.3.0 onnxruntime==1.22.0 setuptools==78.1.1 2>&1 | tail -3')
sh('python -c "import torch,demucs,swift_f0; print(torch.__version__, torch.cuda.is_available())"')
SVOD['ustanovka_s']['osnovnaya'] = round(time.time() - t); t = time.time()
sh('uv venv -q -p 3.10 vu')
sh(UVP + 'python "audio-separator[gpu]==0.47.0" soundfile setuptools==78.1.1 2>&1 | tail -3')
sh(UVP + 'python "nvidia-cudnn-cu12==9.*" "nvidia-cublas-cu12==12.*" "nvidia-cufft-cu12==11.*" "nvidia-cuda-runtime-cu12==12.*" "nvidia-curand-cu12==10.*" 2>&1 | tail -3', ok=True)
_, libs = sh('ls -d nvidia*/lib 2>/dev/null | tr "\\n" ":"', ok=True)
libs = libs.strip().rstrip(':') + ':' + os.environ.get('LD_LIBRARY_PATH', '')
sh('python -c "import onnxruntime as o; print(o.__version__, o.get_available_providers())"', ok=True, env=dict(os.environ, LD_LIBRARY_PATH=libs))
sh('ffmpeg -v error -y -f lavfi -i anoisesrc=d=4:a=0.01 -ac 2 -ar 44100 tishina.wav')
# v2: модели качаются ОДИН раз до рабочих процессов (проба v1: два процесса качали BS-1297 разом → битый файл у Divano)
for m in ['UVR-MDX-NET-Voc_FT.onnx'] + list(MODELI.values()):
    sh('audio-separator tishina.wav -m %s --output_dir proba_sep --output_format WAV --model_file_dir modeli 2>&1 | tail -2' % m, ok=True, env=dict(os.environ, LD_LIBRARY_PATH=libs))
sh('ls -la modeli')
SVOD['ustanovka_s']['uvr'] = round(time.time() - t); t = time.time(); SF_OK = True
try:
    sh('git clone -q https://github.com/ASLP-lab/SongFormer.git sf && cd sf && git submodule update --init --recursive 2>&1 | tail -3')
    sh('uv venv -q -p 3.10 vf')
    sh(UVP + 'python -r requirements.txt 2>&1 | tail -5', ok=True)
    sh(UVP + 'python torch==2.4.0 torchaudio==2.4.0 setuptools==78.1.1 2>&1 | tail -2', ok=True)
    sh("sed -i 's/S = torch.load(model_path)\\[\"state_dict\"\\]/S = torch.load(model_path, weights_only=False)[\"state_dict\"]/' "
       "musicfm_25hz.py", ok=True)
    sh('cd SongFormer && python utils/fetch_pretrained.py 2>&1 | tail -5')
except SystemExit as e:
    SF_OK = False; print('SongFormer НЕ установлен:', e, flush=True)
SVOD['ustanovka_s']['songformer'] = round(time.time() - t); SVOD['songformer_ustanovlen'] = SF_OK

# аудио: <папка>.<ext> или r<ранг>.<ext>
VSE = [p for p in glob.glob('input**/*', recursive=True) if p.lower().endswith(('.mp3', '.m4a', '.flac', '.wav', '.ogg', '.opus', '.aac', '.wma'))]
def najti(papka):
    for p in VSE:
        b = os.path.splitext(os.path.basename(p))[0]
        if b == papka or b == 'r%04d' % int(papka[:4]): return p
treki = []
for papka in TREKI:
    src = najti(papka)
    if src: treki.append([papka, src, papka in TYAZH])
    else: SVOD['treki'][papka] = {'status': 'net_audio'}
os.makedirs(W + '/sf_in', exist_ok=True)
json.dump({'treki': treki, 'libs': libs, 'modeli': MODELI, 'imya': IMYA}, open('zadanie.json', 'w'))
print('треков с аудио:', len(treki), 'из', len(TREKI), flush=True)
t = time.time()
pr = [subprocess.Popen(['python3', 'rab.py', str(n)]) for n in (0, 1)]
for p in pr: p.wait()
SVOD['rabota_s'] = round(time.time() - t)
for papka, _, _ in treki:
    f = '%s/%s/_zap.json' % (W, papka)
    SVOD['treki'][papka] = json.load(open(f)) if os.path.exists(f) else {'status': 'ne_doshlo'}
    if os.path.exists(f): os.remove(f)
json.dump(SVOD, open(W + '/SVOD.json', 'w'), ensure_ascii=False, indent=1)
if SF_OK:
    spisok = sorted(glob.glob(W + '/sf_in/*.wav'))
    open('sf_list.scp', 'w').write('\n'.join(spisok) + '\n')
    env = dict(os.environ, CUDA_VISIBLE_DEVICES='0', PYTHONPATH='.:../third_party', OMP_NUM_THREADS='1', HF_HOME='hf')
    t = time.time()
    kod, _ = sh('python infer/infer.py -i sf_list.scp -o %s/songformer --model SongFormer '
                '--checkpoint SongFormer.safetensors --config_path SongFormer.yaml -gn 1 -tn 1 2>&1 | tail -30' % W,
                ok=True, env=env, cwd='SongFormer')
    SVOD['songformer_s'] = round(time.time() - t); SVOD['songformer_kod'] = kod
    for papka, _, _ in treki:
        f = '%s/songformer/%s.json' % (W, papka)
        if os.path.exists(f): shutil.move(f, '%s/%s/songformer.json' % (W, papka))
shutil.rmtree(W + '/sf_in', ignore_errors=True); shutil.rmtree(W + '/songformer', ignore_errors=True)
SVOD['vsego_s'] = round(time.time() - T0)
json.dump(SVOD, open(W + '/SVOD.json', 'w'), ensure_ascii=False, indent=1)
print('ГОТОВО', json.dumps({k: v for k, v in SVOD.items() if k != 'treki'}, ensure_ascii=False), flush=True)
print('статусы:', {s: sum(1 for z in SVOD['treki'].values() if z.get('status') == s) for s in set(z.get('status') for z in SVOD['treki'].values())}, flush=True)
'''


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('imya'); ap.add_argument('--uchetka', required=True); ap.add_argument('--dataset', required=True)
    ap.add_argument('--treki', required=True); ap.add_argument('--tyazh')
    a = ap.parse_args()
    treki = json.load(open(a.treki)); tyazh = json.load(open(a.tyazh)) if a.tyazh else []
    out = os.path.join(KOREN, 'env', 'kaggle', 'pereschet', a.imya); os.makedirs(out, exist_ok=True)
    skripty = {f: base64.b64encode(open(os.path.join(KOREN, 'tools', 'analysis', f), 'rb').read()).decode()
               for f in ('sloi.py', 'manera_golosa.py')}
    open(os.path.join(out, 'run.py'), 'w', encoding='utf-8').write(
        'IMYA = %r\nTREKI = %r\nTYAZH = %r\nMODELI = %r\nSKRIPTY = %r\nRABOCHIJ = %r\n' % (
            a.imya, treki, [t for t in tyazh if t in treki], MODELI, skripty, RABOCHIJ) + KOD)
    json.dump({'id': a.uchetka + '/' + a.imya, 'title': a.imya, 'code_file': 'run.py', 'language': 'python',
               'kernel_type': 'script', 'is_private': True, 'enable_gpu': True, 'enable_internet': True,
               'dataset_sources': [a.dataset], 'competition_sources': [], 'kernel_sources': [], 'machine_shape': 'NvidiaTeslaT4'},
              open(os.path.join(out, 'kernel-metadata.json'), 'w'), indent=1)
    print('готово', out, 'треков', len(treki), 'тяжёлых', len([t for t in tyazh if t in treki]))


if __name__ == '__main__':
    main()
