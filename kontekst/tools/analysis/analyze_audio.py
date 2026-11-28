"""Read-only audio measurements and blind Music Flamingo descriptions.

Results are saved to --out (B-2 15.09.2026: was "beside this script"); source audio and the project database are not changed.

Usage (clap2):
  python tools/analysis/analyze_audio.py measure  --src <audio> --key <name> --out per_track/<track>/analysis
  python tools/analysis/analyze_audio.py describe --src <audio> --key <name> --out per_track/<track>/analysis/flamingo [--simple|--focus]
  (legacy keys suno_enae / treblo_saremi / divano still work without --src)
HF token: .hf_token (never printed). Flamingo = third voice only, check timestamps.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import time

KOREN = Path(__file__).resolve().parents[2]
BASE = Path(__file__).resolve().parent  # переопределяется --out
TRACKS = {
    'suno_enae': Path('Enae Volare/SUNO/Enae_Volare_2.mp3'),
    'treblo_saremi': Path('Enae Volare/treblo/Saremi Valora.mp3'),
    'divano': Path('era_-_divano.mp3'),
}
QUESTION = (
    'Describe only the sounds actually audible in this recording. Do not infer from the filename. '
    'Give a concise listening description: the opening; which sounds carry the foreground; '
    'vocal register, solo versus ensemble, and how vocal lines interact; whether percussion '
    'is prominent or understated; sustained versus plucked accompaniment; changes through '
    'the recording; the ending; and the overall emotional and production character. '
    'Distinguish clear observations from uncertain instrument guesses. Do not invent lyrics, '
    'artist identities, exact voice counts, or precise timestamps. If uncertain, say so.'
)

def save(name, value):
    (BASE / name).write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')

def describe(keys, simple=False, focus=False):
    import requests
    session = requests.Session()
    tf = KOREN / 'env' / '.hf_token'
    if tf.exists():
        token = tf.read_text(encoding='utf-8-sig').strip()
        if token:
            session.headers['Authorization'] = 'Bearer ' + token
    url = 'https://nvidia-music-flamingo.hf.space'
    for key in keys:
        suffix = '_flamingo_vocals.json' if focus else ('_flamingo_simple.json' if simple else '_flamingo.json')
        output = BASE / (key + suffix)
        if output.exists():
            print(key, 'cached', flush=True)
            continue
        p = TRACKS[key]
        print(key, 'uploading audio for blind description', flush=True)
        with p.open('rb') as f:
            r = session.post(url + '/gradio_api/upload', files={'files': ('recording.mp3', f, 'audio/mpeg')}, timeout=90)
        r.raise_for_status()
        remote = r.json()[0]
        question = 'Describe the vocals and the accompanying instruments.' if focus else ('Describe the music in detail.' if simple else QUESTION)
        payload = {'data': [{'path': remote, 'orig_name': 'recording.mp3', 'meta': {'_type': 'gradio.FileData'}}, '', question]}
        r = session.post(url + '/gradio_api/call/infer', json=payload, timeout=30)
        r.raise_for_status()
        event_id = r.json()['event_id']
        event = None
        with session.get(url + '/gradio_api/call/infer/' + event_id, stream=True, timeout=(20, 240)) as response:
            response.raise_for_status()
            for line in response.iter_lines(decode_unicode=True):
                if not line:
                    continue
                if line.startswith('event:'):
                    event = line[6:].strip()
                elif line.startswith('data:') and event in ('complete', 'error'):
                    data = json.loads(line[5:].strip())
                    record = {'model': 'nvidia/music-flamingo', 'source': str(p), 'sha256': hashlib.sha256(p.read_bytes()).hexdigest(), 'prompt': question, 'event': event, 'response': data, 'utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}
                    if event == 'complete':
                        save(output.name, record)
                    else:
                        save(key + '_flamingo_error.json', record)
                    print(key, event, json.dumps(data, ensure_ascii=False), flush=True)
                    break

def measure(keys):
    os.environ.setdefault('NUMBA_NUM_THREADS', '4')
    import numpy as np
    import librosa
    from mutagen import File
    for key in keys:
        output = BASE / (key + '_dsp.json')
        if output.exists():
            print(key, 'cached', flush=True)
            continue
        p = TRACKS[key]
        meta = File(str(p))
        print(key, 'measuring full track', flush=True)
        y, sr = librosa.load(p, sr=22050, mono=True)
        hop = 512
        magnitude = np.abs(librosa.stft(y, n_fft=2048, hop_length=hop))
        rms = librosa.feature.rms(S=magnitude)[0]
        db = librosa.amplitude_to_db(rms, ref=np.max)
        onset = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop)
        tempo, beats = librosa.beat.beat_track(onset_envelope=onset, sr=sr, hop_length=hop)
        chroma = librosa.feature.chroma_stft(y=y, sr=sr, n_fft=4096, hop_length=hop).mean(axis=1)
        major = np.array([6.35,2.23,3.48,2.33,4.38,4.09,2.52,5.19,2.39,3.66,2.29,2.88])
        minor = np.array([6.33,2.68,3.52,5.38,2.60,3.53,2.54,4.75,3.98,2.69,3.34,3.17])
        notes = ['C','C#','D','Eb','E','F','F#','G','Ab','A','Bb','B']
        keyscores = sorted([(float(np.corrcoef(chroma,np.roll(profile,i))[0,1]),notes[i]+' '+mode) for mode, profile in [('major',major),('minor',minor)] for i in range(12)],reverse=True)
        active = np.flatnonzero(db > -40)
        thirds = []
        for start in range(0, len(y), sr*30):
            z=y[start:start+sr*30]
            thirds.append({'start_s':start/sr,'end_s':(start+len(z))/sr,'rms_dbfs':round(float(20*np.log10(np.sqrt(np.mean(z*z))+1e-12)),2)})
        result = {'source':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'duration_s':round(len(y)/sr,3),'source_sample_rate':meta.info.sample_rate,'analysis_sample_rate':sr,'channels':meta.info.channels,'full_track':True,'bpm_algorithm_estimate':round(float(np.asarray(tempo).ravel()[0]),2),'beat_times_s':librosa.frames_to_time(beats,sr=sr,hop_length=hop).round(3).tolist(),'key_candidates_not_verified':[{'key':n,'profile_correlation':round(s,3)} for s,n in keyscores[:4]],'spectral_centroid_mean_hz':round(float(librosa.feature.spectral_centroid(S=magnitude,sr=sr).mean())),'crest_db':round(float(20*np.log10(np.max(np.abs(y))/(np.sqrt(np.mean(y*y))+1e-12))),2),'rms_p95_p10_db':round(float(np.percentile(db,95)-np.percentile(db,10)),2),'tail_below_minus40_relative_db_s':round(max(0,len(y)/sr-active[-1]*hop/sr),2) if len(active) else None,'envelope_30s':thirds,'limitations':['Beat tracker has half/double-time ambiguity; estimate is not a verified musical pulse.','Chroma-template key is a hypothesis, not chord or mode ground truth.','No inference of voice age, number of singers, or instrument identity from these metrics.']}
        save(output.name,result)
        print(key,json.dumps({k:v for k,v in result.items() if k not in ['beat_times_s','envelope_30s','limitations']},ensure_ascii=False),flush=True)

if __name__ == '__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('mode',choices=['measure','describe'])
    ap.add_argument('tracks',nargs='*',help='legacy keys: '+', '.join(TRACKS))
    ap.add_argument('--src',help='audio file (with --key)')
    ap.add_argument('--key',help='output name prefix for --src')
    ap.add_argument('--out',required=True,help='output folder (per_track/<track>/analysis)')
    ap.add_argument('--simple',action='store_true')
    ap.add_argument('--focus',action='store_true')
    args=ap.parse_args()
    BASE=Path(args.out).resolve(); BASE.mkdir(parents=True,exist_ok=True)
    if args.src:
        if not args.key: ap.error('--src requires --key')
        TRACKS[args.key]=Path(args.src); args.tracks=list(args.tracks)+[args.key]
    unknown=[t for t in args.tracks if t not in TRACKS]
    if not args.tracks or unknown: ap.error('no tracks / unknown keys: %s' % unknown)
    if args.mode == 'measure':
        measure(args.tracks)
    else:
        describe(args.tracks, args.simple, args.focus)
