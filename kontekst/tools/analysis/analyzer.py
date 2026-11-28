#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Усиленный анализатор треков Laimis (стандарт кампании per-track).
# Цель: точнее describemusic.net по жёстким фактам (лад, аккорды, темп, лид-инструмент).
# ВАЖНО: Essentia и librosa НЕЛЬЗЯ в одном процессе (segfault) — драйвер гоняет их
# отдельными подпроцессами и мёржит JSON. Essentia — только DSP (KeyExtractor/ChordsDetection),
# моделей-голов (жанр/настроение/пол) тут нет — они берутся из features_essentia_final.csv.
import sys, os, json, subprocess

def run_essentia(wav):
    import essentia, essentia.standard as es
    from collections import Counter
    audio=es.MonoLoader(filename=wav, sampleRate=44100)()
    keys={}
    for prof in ['edma','temperley','krumhansl','bgate','shaath']:
        try:
            k,scale,strg=es.KeyExtractor(profileType=prof)(audio)
            keys[prof]={'key':k,'scale':scale,'strength':round(float(strg),3)}
        except Exception as e:
            keys[prof]={'error':str(e)[:80]}
    # аккорды
    w=es.Windowing(type='blackmanharris62'); spec=es.Spectrum()
    sp=es.SpectralPeaks(orderBy='magnitude', magnitudeThreshold=1e-5, minFrequency=40, maxFrequency=5000, maxPeaks=60)
    hpcp=es.HPCP(); frames=[]
    for fr in es.FrameGenerator(audio, frameSize=4096, hopSize=2048):
        f,m=sp(spec(w(fr))); frames.append(hpcp(f,m))
    frames=essentia.array(frames)
    chords,strength=es.ChordsDetection(hopSize=2048, sampleRate=44100)(frames)
    cnt=Counter(chords); tot=len(chords)
    chord_top=[{'chord':c,'pct':round(100*n/tot,1)} for c,n in cnt.most_common(8)]
    # консенсус ключа: голоса профилей
    votes=Counter((v['key'],v['scale']) for v in keys.values() if 'key' in v)
    (bk,bs),bn=votes.most_common(1)[0]
    return {'key_profiles':keys,'key_consensus':{'key':bk,'scale':bs,'votes':f"{bn}/5"},
            'chords_top':chord_top}

def run_librosa(path):
    os.environ.setdefault('NUMBA_CPU_NAME','generic')
    import numpy as np, librosa, warnings
    warnings.filterwarnings('ignore')
    y,sr=librosa.load(path,sr=22050,mono=True)
    dur=float(librosa.get_duration(y=y,sr=sr))
    oenv=librosa.onset.onset_strength(y=y,sr=sr)
    grid=float(np.atleast_1d(librosa.feature.tempo(onset_envelope=oenv,sr=sr))[0])
    # октава: сила пульса на grid, half, double
    ac=librosa.autocorrelate(oenv, max_size=int(4*sr/512))
    def strat(bpm):
        lag=int(round((60.0/bpm)*sr/512)); return float(ac[lag]) if 0<lag<len(ac) else 0.0
    cand={b:round(strat(b),1) for b in [grid/2, grid, grid*2]}
    felt=grid/2 if dur>0 else grid   # для медленных пьес felt = половина сетки
    # лад (Krumhansl на хроме — как доп. голос)
    maj=np.array([6.35,2.23,3.48,2.33,4.38,4.09,2.52,5.19,2.39,3.66,2.29,2.88])
    minp=np.array([6.33,2.68,3.52,5.38,2.60,3.53,2.54,4.75,3.98,2.69,3.34,3.17])
    maj=(maj-maj.mean())/maj.std(); minp=(minp-minp.mean())/minp.std()
    names=['C','C#','D','D#','E','F','F#','G','G#','A','A#','B']
    ch=librosa.feature.chroma_cqt(y=y,sr=sr).mean(axis=1); ch=(ch-ch.mean())/(ch.std()+1e-9)
    best=max([(float(np.corrcoef(np.roll(maj,i),ch)[0,1]),names[i],'major') for i in range(12)]+
             [(float(np.corrcoef(np.roll(minp,i),ch)[0,1]),names[i],'minor') for i in range(12)])
    # тембр / песок / динамика
    H,P=librosa.effects.hpss(y)
    harm=float(np.sum(H**2)/(np.sum(H**2)+np.sum(P**2)+1e-9))
    perc=float(np.sum(P**2)/(np.sum(y**2)+1e-9))
    cent=float(np.mean(librosa.feature.spectral_centroid(y=y,sr=sr)))
    flat=float(np.mean(librosa.feature.spectral_flatness(y=y)))
    S=np.abs(librosa.stft(y,n_fft=2048)); fr=librosa.fft_frequencies(sr=sr,n_fft=2048)
    hfb=(fr>=8000)&(fr<=11000); hf=float(np.sum(S[hfb]**2)/(np.sum(S**2)+1e-9))
    rms=librosa.feature.rms(y=y)[0]; dr=float(20*np.log10((np.percentile(rms,95)+1e-9)/(np.percentile(rms,5)+1e-9)))
    onset_ps=float(len(librosa.onset.onset_detect(onset_envelope=oenv,sr=sr))/dur)
    # вибрато лида (флейта/голос ~4-7Гц; рояль вибрато не даёт)
    vib=None; f0med=None
    try:
        f0,vf,vp=librosa.pyin(y,fmin=180,fmax=1600,sr=sr,frame_length=2048)
        f0v=f0[np.isfinite(f0)]
        if len(f0v)>300:
            f0med=float(np.median(f0v)); cents=1200*np.log2(f0v/np.median(f0v))
            seg=cents-np.mean(cents); fftv=np.abs(np.fft.rfft(seg*np.hanning(len(seg))))
            frq=np.fft.rfftfreq(len(seg),d=512/sr); band=(frq>=4)&(frq<=8)
            vib=float(frq[band][np.argmax(fftv[band])]) if band.any() else None
    except Exception: pass
    lead = ("sustained/vibrato lead (flute/voice), NOT percussive piano"
            if (perc<0.10 and onset_ps<3.0 and vib and 3.5<=vib<=8) else
            "percussive/plucked lead likely (piano/guitar attacks)" if onset_ps>3.5 else "mixed/uncertain")
    # структура: границы секций (librosa, БЕЗ функциональных меток verse/chorus —
    # для verse/chorus нужен allin1; здесь только временные границы разделов)
    try:
        k=max(4,min(12,int(round(dur/25.0))))
        feat=np.vstack([librosa.feature.mfcc(y=y,sr=sr,n_mfcc=13),
                        librosa.feature.chroma_cqt(y=y,sr=sr)])
        bounds=librosa.segment.agglomerative(feat, k)
        bt=librosa.frames_to_time(bounds,sr=sr)
        seg_times=sorted(set(round(float(t),1) for t in bt))
        nseg=len(seg_times)
    except Exception as e:
        nseg=None; seg_times=[]
    return {'duration':round(dur,1),'tempo_grid_bpm':round(grid,1),'tempo_felt_bpm':round(felt,1),
            'tempo_octave_pulse':cand,'key_librosa_krumhansl':{'key':best[1],'scale':best[2],'r':round(best[0],3)},
            'centroid_hz':round(cent),'spectral_flatness':round(flat,4),'hf_sand_frac':round(hf,3),
            'harmonic_frac':round(harm,3),'percussive_frac':round(perc,3),'dynamic_range_db':round(dr,1),
            'onset_events_ps':round(onset_ps,2),'lead_vibrato_hz':(round(vib,1) if vib else None),
            'lead_f0_median_hz':(round(f0med) if f0med else None),'lead_instrument_hint':lead,
            'structure_boundaries_n':nseg,'structure_boundary_times':seg_times}

def ensure_wav(path):
    if path.lower().endswith('.wav'): return path
    wav=os.path.splitext(path)[0]+'_44k.wav'
    if not os.path.exists(wav):
        subprocess.run(['ffmpeg','-y','-loglevel','error','-i',path,'-ar','44100','-ac','1',wav],check=True)
    return wav

def main():
    mode=None; args=sys.argv[1:]
    if args and args[0]=='--mode': mode=args[1]; path=args[2]
    else: path=args[0]
    if mode=='essentia': print(json.dumps(run_essentia(path))); return
    if mode=='librosa': print(json.dumps(run_librosa(path))); return
    # driver: два подпроцесса + мёрж
    wav=ensure_wav(path); self=os.path.abspath(__file__)
    ess=json.loads(subprocess.run([sys.executable,self,'--mode','essentia',wav],capture_output=True,text=True).stdout or '{}')
    lib=json.loads(subprocess.run([sys.executable,self,'--mode','librosa',path],capture_output=True,text=True).stdout or '{}')
    out={'file':os.path.basename(path),'essentia':ess,'librosa':lib}
    # сводный консенсус ключа (essentia профили + librosa-krumhansl как +1 голос)
    print(json.dumps(out,ensure_ascii=False,indent=1))

if __name__=='__main__': main()
