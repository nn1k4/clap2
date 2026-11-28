"""Separate three recordings with the already-cached htdemucs, without network."""
import os
os.environ.setdefault('OMP_NUM_THREADS', '4')
from pathlib import Path
import json
import torch
import soundfile as sf
import numpy as np
import librosa
from demucs.pretrained import get_model
from demucs.apply import apply_model
from analyze_audio import TRACKS, BASE

torch.set_num_threads(4)
cache = Path('955717e8-8726e21a.th')
if not cache.exists():
    raise SystemExit('Expected cached model missing; no download attempted.')
model = get_model('htdemucs').cpu().eval()
results = {}
for key, path in TRACKS.items():
    outdir = BASE / 'stems' / key
    outdir.mkdir(parents=True, exist_ok=True)
    summary = outdir / 'summary.json'
    if summary.exists():
        print(key, 'cached', flush=True)
        continue
    print(key, 'separating whole track', flush=True)
    y, sr = librosa.load(path, sr=model.samplerate, mono=False)
    if y.ndim == 1:
        y = np.stack([y, y])
    mix = torch.from_numpy(y)
    ref = mix.mean(0)
    scale = ref.std()
    standardized = (mix - ref.mean()) / scale
    with torch.no_grad():
        sources = apply_model(model, standardized[None], shifts=0, split=True,
                              overlap=0.25, progress=False, device='cpu', num_workers=0)[0]
    sources = (sources * scale + ref.mean()).numpy()
    energy = {}
    for name, data in zip(model.sources, sources):
        sf.write(str(outdir / (name + '.wav')), data.T, sr, subtype='PCM_16')
        energy[name] = float(np.mean(data ** 2))
    total = sum(energy.values())
    result = {'source': str(path), 'model': 'htdemucs (4 stems)', 'scope': 'full track',
              'duration_s': y.shape[-1] / sr,
              'sum_stem_energy_shares_percent': {k: round(100*v/total, 2) for k,v in energy.items()},
              'limitations': 'Model-separated stem energies are not literal original mixing levels; leakage is possible. Other is not an identified instrument.'}
    summary.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(key, json.dumps(result, ensure_ascii=False), flush=True)
