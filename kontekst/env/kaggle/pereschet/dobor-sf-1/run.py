IMYA = 'dobor-sf-1'
TREKI = ['0297_iamamiwhoami_o', '2776_massive_attack_teardrop_feat_elizabeth_fraser', '0258_bj_rk_come_to_me', '0422_iamamiwhoami_drops', '2752_r_is_n_murphy_ten_miles_high', '0671_kate_bush_wild_man', '1455_r_yksopp_keyboard_milk', '2407_asa_moto_make_me_prada', '1842_polo_pan_plage_isol_e_tim_paris_remix', '0336_dead_can_dance_opium', '2261_heart_magic_man', '0341_morcheeba_recipe_for_disaster', '0325_morcheeba_self_made_man', '0674_austra_i_love_you_more_than_you_love_yourself', '1898_alphaville_sounds_like_a_melody']
# Kaggle: добор SongFormer. Сгенерировано env/kaggle/pereschet/sobrat_sf.py.
import subprocess, os, time, json, glob, shutil, threading
T0 = time.time()
def sh(c, ok=False, tail=3000, env=None, cwd=None):
    t = time.time(); print('\n$ ' + c, flush=True)
    r = subprocess.run(['bash', '-o', 'pipefail', '-c', c], text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env, cwd=cwd)
    print(r.stdout[-tail:], flush=True); print('[код %d, %.0f с]' % (r.returncode, time.time() - t), flush=True)
    if r.returncode and not ok: raise SystemExit('ОШИБКА: ' + c)
    return r.returncode, r.stdout
W = 'working'
SVOD = {'imya': IMYA, 'treki': {}}
sh('nvidia-smi --query-gpu=name,memory.total --format=csv; nproc; free -g | head -2')
sh('pip -q install uv 2>&1 | tail -1'); UVP = 'uv pip install -q -p '
t = time.time()
sh('git clone -q https://github.com/ASLP-lab/SongFormer.git sf && cd sf && git submodule update --init --recursive 2>&1 | tail -3')
sh('uv venv -q -p 3.10 vf')
sh(UVP + 'python -r requirements.txt 2>&1 | tail -5', ok=True)
sh(UVP + 'python torch==2.4.0 torchaudio==2.4.0 setuptools==78.1.1 2>&1 | tail -2', ok=True)
sh("sed -i 's/S = torch.load(model_path)\\[\"state_dict\"\\]/S = torch.load(model_path, weights_only=False)[\"state_dict\"]/' "
   "musicfm_25hz.py", ok=True)
sh('cd SongFormer && python utils/fetch_pretrained.py 2>&1 | tail -5')
SVOD['ustanovka_s'] = round(time.time() - t)

VSE = [p for p in glob.glob('input**/*', recursive=True) if p.lower().endswith(('.mp3', '.m4a', '.flac', '.wav', '.ogg', '.opus', '.aac', '.wma'))]
def najti(papka):
    for p in VSE:
        b = os.path.splitext(os.path.basename(p))[0]
        if b == papka or b == 'r%04d' % int(papka[:4]): return p
os.makedirs('sf_in', exist_ok=True)
ochered = []
for papka in TREKI:
    src = najti(papka)
    if not src: SVOD['treki'][papka] = {'status': 'net_audio'}; continue
    sh('ffmpeg -v error -y -i "%s" -vn -ac 1 -ar 24000 "%s.wav"' % (src, papka))
    ochered.append(papka)

KUSOK, PEREKR = 180.0, 40.0   # до ~240 с трек целиком помещался в 15 ГБ T4
def dlit(wav):
    return float(sh('ffprobe -v error -show_entries format=duration -of csv=p=0 "%s"' % wav)[1].strip().splitlines()[-1])
def zapusk(wav, imya, gpu):
    scp = 'sf_%s.scp' % imya; open(scp, 'w').write(wav + '\n')
    out = 'sf_out_%s' % imya
    env = dict(os.environ, CUDA_VISIBLE_DEVICES=str(gpu), PYTHONPATH='.:../third_party', OMP_NUM_THREADS='2',
               HF_HOME='hf', PYTORCH_CUDA_ALLOC_CONF='expandable_segments:True')
    kod, txt = sh('timeout 900 python infer/infer.py -i %s -o %s --model SongFormer --checkpoint SongFormer.safetensors '
                  '--config_path SongFormer.yaml -gn 1 -tn 1 2>&1 | tail -6' % (scp, out), ok=True, env=env, cwd='SongFormer')
    f = '%s/%s.json' % (out, os.path.splitext(os.path.basename(wav))[0])
    return (json.load(open(f)), '') if os.path.exists(f) else (None, txt[-400:])
def sshit(kuski):
    """kuski: [(offset, segs)]; шов — середина перекрытия; одинаковые метки на шве склеиваются."""
    res = []
    for i, (o, segs) in enumerate(kuski):
        lo = 0.0 if i == 0 else o + PEREKR / 2
        hi = float('inf') if i == len(kuski) - 1 else kuski[i + 1][0] + PEREKR / 2
        for z in segs:
            a, b = z['start'] + o, z['end'] + o
            if z['label'] == 'end': a = b = max(a, lo)
            a, b = max(a, lo), min(b, hi)
            if b < a or (b == a and z['label'] != 'end'): continue
            if z['label'] == 'end' and i != len(kuski) - 1: continue
            if res and res[-1]['label'] == z['label'] and abs(res[-1]['end'] - a) < 0.5: res[-1]['end'] = b
            else: res.append({'label': z['label'], 'start': a, 'end': b})
    return res
lock = threading.Lock()
def odin(papka, gpu):
    wav = '%s.wav' % papka
    t = time.time(); D = dlit(wav)
    if D <= 230:
        segs, err = zapusk(wav, papka, gpu); kuski = [(0.0, segs)] if segs is not None else None
    else:
        kuski, err, o, k = [], '', 0.0, 0
        while True:
            w = '%s__k%d.wav' % (papka, k)
            sh('ffmpeg -v error -y -ss %.2f -t %.2f -i "%s" "%s"' % (o, KUSOK, wav, w))
            segs, err = zapusk(w, '%s__k%d' % (papka, k), gpu)
            if segs is None: kuski = None; break
            kuski.append((o, segs))
            if o + KUSOK >= D - 0.5: break
            o += KUSOK - PEREKR; k += 1
    if kuski is None:
        with lock: SVOD['treki'][papka] = {'status': 'sboj', 'dlit': round(D), 'hvost': err}
        return
    os.makedirs('%s/%s' % (W, papka), exist_ok=True)
    json.dump(sshit(kuski), open('%s/%s/songformer.json' % (W, papka), 'w'), indent=1)
    json.dump([{'offset': o, 'segs': s} for o, s in kuski], open('%s/%s/songformer_kuski.json' % (W, papka), 'w'), indent=1)
    with lock: SVOD['treki'][papka] = {'status': 'gotovo', 'kuskov': len(kuski), 'dlit': round(D), 'sek': round(time.time() - t)}
def potok(gpu):
    while True:
        with lock:
            if not ochered: return
            papka = ochered.pop(0)
        odin(papka, gpu)
pt = [threading.Thread(target=potok, args=(g,)) for g in (0, 1)]
for p in pt: p.start()
for p in pt: p.join()
SVOD['vsego_s'] = round(time.time() - T0)
json.dump(SVOD, open(W + '/SVOD_SF.json', 'w'), ensure_ascii=False, indent=1)
print('ГОТОВО', {s: sum(1 for z in SVOD['treki'].values() if z['status'] == s) for s in set(z['status'] for z in SVOD['treki'].values())}, SVOD['vsego_s'], flush=True)
