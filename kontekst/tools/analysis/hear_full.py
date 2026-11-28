# -*- coding: utf-8 -*-
# ПОЛНЫЙ музыкальный разбор трека целиком (без окна).
import os, sys, json, glob, warnings, numpy as np
warnings.filterwarnings("ignore"); os.environ["NUMBA_CPU_NAME"]="generic"
import librosa
NOTES=['C','C#','D','D#','E','F','F#','G','G#','A','A#','B']
_maj=np.array([1,0,0,0,1,0,0,1,0,0,0,0],float); _min=np.array([1,0,0,1,0,0,0,1,0,0,0,0],float)
_T=[];_N=[]
for r in range(12):
    _T.append(np.roll(_maj,r)); _N.append(NOTES[r]); _T.append(np.roll(_min,r)); _N.append(NOTES[r]+'m')
_T=np.array(_T); _T=_T/np.linalg.norm(_T,axis=1,keepdims=True)
def analyze(p, _y=None, _sr=None):
    if _y is None:
        y,sr=librosa.load(p,sr=22050,mono=True)      # ВЕСЬ трек
    else:
        y,sr=_y,_sr
    dur=len(y)/sr; hop=512; fps=sr/hop
    # ДЛИННЫЕ полотна (сборники, DJ-миксы > 20 мин): считаем по 10-минутным кускам
    # и усредняем. Трек всё равно разбирается ЦЕЛИКОМ, просто по частям —
    # иначе yin на 2-часовом файле встаёт колом и блокирует всю партию.
    if _y is None and dur > 1200:
        seg = 600 * sr
        parts = [analyze(p, y[i:i+seg], sr) for i in range(0, len(y), seg) if (len(y)-i) >= 30*sr]
        if len(parts) > 1:
            def avg(k): return round(float(np.mean([q[k] for q in parts])), 2)
            from collections import Counter as _C
            cc = _C()
            # ВРЕМЯ, а не счёт: раньше здесь стоял cc.most_common(4) по счёту частей,
            # а chords_all_проц_времени наследовался от parts[0], то есть от первых
            # десяти минут. На первом же сборнике пойманный баг вернулся бы молча.
            ca = {}
            for q in parts:
                for c, pr in q.get("chords_all_проц_времени", {}).items():
                    ca[c] = ca.get(c, 0.0) + pr
            s_ = sum(ca.values()) + 1e-9
            ca = {c: round(100*v/s_, 1) for c, v in sorted(ca.items(), key=lambda kv: -kv[1])}
            for q in parts: cc.update(q["chords"])
            out = dict(parts[0])
            out.update(dur=round(dur,1), harm_rate=avg("harm_rate"),
                       chords=list(ca.keys())[:4], chords_all_проц_времени=ca,
                       n_chords=int(round(np.mean([q["n_chords"] for q in parts]))),
                       theme=avg("theme"), theme_lag=int(round(np.mean([q["theme_lag"] for q in parts]))),
                       amb=avg("amb"), leap=avg("leap"), vib_hz=avg("vib_hz"), vib_depth=avg("vib_depth"),
                       pitch_med=avg("pitch_med"), voiced=avg("voiced"), peak_at=avg("peak_at"),
                       dense=avg("dense"), act=avg("act"), chunked=len(parts))
            return out
    ch=librosa.feature.chroma_stft(y=y,sr=sr,hop_length=hop,n_fft=4096)
    C=ch/(np.linalg.norm(ch,axis=0,keepdims=True)+1e-9); idx=(_T@C).argmax(0)
    seq=[]
    for i in idx:
        if not seq or seq[-1][0]!=i: seq.append([i,1])
        else: seq[-1][1]+=1
    seq=[(_N[i],n/fps) for i,n in seq if n/fps>=0.8]
    from collections import Counter; cc=Counter(c for c,_ in seq)
    harm_rate=len(seq)/(dur/60)
    chm=ch-ch.mean(1,keepdims=True)
    L=[l for l in range(int(4*fps),int(min(45,dur/2)*fps),int(fps))]
    ac=[float(np.corrcoef(chm[:,:-l].ravel(),chm[:,l:].ravel())[0,1]) for l in L] or [0]
    theme=round(float(np.nanmax(ac)),3); lag=4+int(np.nanargmax(ac))
    # fmin=165, а не 110: мануал §4.6 — на 110 в анализ лезет суб-бас и тянет медиану
    # высоты вниз. На d6 расхождение медианы было 15 полутонов, амбитуса — 6.
    f0=librosa.yin(y,fmin=165,fmax=900,sr=sr,frame_length=2048,hop_length=hop)
    rms=librosa.feature.rms(y=y,hop_length=hop)[0][:len(f0)]
    ok=(f0>170)&(f0<880)&(rms>0.25*np.max(rms)); v=f0[ok]
    if len(v)>50:
        midi=librosa.hz_to_midi(v)
        amb=float(np.percentile(midi,95)-np.percentile(midi,5))
        d=np.diff(midi); d=d[np.abs(d)<12]; leap=float(np.mean(np.abs(d)>=4))*100
        seg=midi-np.convolve(midi,np.ones(21)/21,mode='same')
        sp=np.abs(np.fft.rfft(seg-seg.mean())); fr=np.fft.rfftfreq(len(seg),d=hop/sr)
        m=(fr>3)&(fr<9); vib=float(fr[m][np.argmax(sp[m])]) if m.sum()>5 else 0
        vdep=float(np.std(seg)); pit=float(np.median(midi))
    else: amb=leap=vib=vdep=pit=0
    voiced=100*float(ok.mean())
    r2=librosa.feature.rms(y=y,hop_length=hop)[0]
    k=max(1,len(r2)//40); env=np.array([r2[i*k:(i+1)*k].mean() for i in range(40)]); env=env/(env.max()+1e-9)
    flat=librosa.feature.spectral_flatness(y=y,hop_length=hop)[0]
    act=r2>0.10*np.max(r2)
    # ВСЕ найденные аккорды с долей времени, а не только четыре самых частых.
    # Контролёр справедливо поймал расхождение «chords 4 против n_chords 6»:
    # два аккорда просто не показывались, и по ним нельзя было судить о ладе.
    tot_t = sum(t for _, t in seq) + 1e-9
    ct = {}
    for c, t in seq: ct[c] = ct.get(c, 0.0) + t
    chords_all = {c: round(100*t/tot_t, 1) for c, t in sorted(ct.items(), key=lambda kv: -kv[1])}
    # ВАЖНО: раньше `chords` строился по most_common СЧЁТУ отрезков, а chords_all —
    # по ВРЕМЕНИ. Два разных порядка в одном словаре: в четвёрку попадал B (3.4% времени),
    # а Am (5.4%) и D (4.5%) выпадали. Теперь оба поля упорядочены по времени.
    return dict(dur=round(dur,1),harm_rate=round(harm_rate,1),
        chords=list(chords_all.keys())[:4],
        chords_all_проц_времени=chords_all,
        n_chords=len(cc),theme=theme,theme_lag=lag,amb=round(amb,1),leap=round(leap,1),
        vib_hz=round(vib,2),vib_depth=round(vdep,3),pitch_med=round(pit,1),voiced=round(voiced,1),
        peak_at=round(float(np.argmax(env))/40,2),dense=round(100*float(np.mean(flat<0.01)),1),
        act=round(100*float(act.mean()),1))
if __name__=="__main__":
    import time; t0=time.time(); out={}
    fs=sorted(glob.glob(sys.argv[1]))
    for p in fs:
        try: out[os.path.basename(p)]=analyze(p); print(".",end="",flush=True)
        except Exception as e: print("E",end="",flush=True)
    print(f"\n{len(out)} за {time.time()-t0:.0f}c ({(time.time()-t0)/max(1,len(out)):.1f} c/трек)")
    json.dump(out,open(sys.argv[2],"w"),ensure_ascii=False,indent=1)
