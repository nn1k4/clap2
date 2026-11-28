#!/usr/bin/env python3
# Разбор текстов Flamingo (2 модели) и Gemini в таблицу признаков -> flam.pkl
import pickle,re,collections as C
D=pickle.load(open('syr.pkl','rb'))
NOTE=r'([A-G](?:♯|#|♭|b|-sharp|-flat| sharp| flat)?)'
def key(tx):
    m=re.search(NOTE+r'[\s‑-]*(major|minor|maj|min|Dorian|Mixolydian|Phrygian|Lydian|Aeolian)\b',tx)
    if not m: return None
    n=m.group(1).replace('♯','#').replace('♭','b').replace('-sharp','#').replace(' sharp','#').replace('-flat','b').replace(' flat','b')
    md=m.group(2).lower(); md={'maj':'major','min':'minor'}.get(md,md)
    return n,md
INS={'piano':r'\bpiano|grand piano|rhodes|electric piano|keys\b','guitar':r'guitar','drums':r'\bdrum|percussion|kick|snare|hi-?hat','bass':r'\bbass','synth':r'synth|pad\b|pads\b','strings':r'\bstrings?\b|violin|cello|orchestr','brass':r'brass|trumpet|horn|sax','choir':r'choir|choral|chorus of voices|SATB','organ':r'\borgan','harp':r'\bharp\b|harpsichord','flute':r'flute|woodwind|clarinet|oboe','bells':r'\bbell|glockenspiel|chime|vibraphone|mallet'}
LANG=['English','French','German','Italian','Spanish','Latin','Russian','Latvian','Portuguese','Japanese','Swedish','Norwegian','Icelandic','Hebrew','Arabic','Hindi','Greek','Polish','Dutch','Gaelic','Irish','Sanskrit','Korean','Chinese','Turkish','Finnish','Danish','Czech','Bulgarian','Romanian','Ukrainian']
def razbor(tx):
    r={}
    r['len']=len(tx)
    r['first']=re.split(r'(?<=[a-z\)])\.\s',tx,1)[0][:300]
    m=re.search(r'This (?:piece|track|song) is an? (.+?) (?:composition|work|track|piece|song|that|with|,)',tx)
    r['genre']=m.group(1).strip() if m else None
    b=[float(x) for x in re.findall(r'(\d{2,3}(?:\.\d+)?)\s*(?:BPM|bpm|beats per minute)',tx)]
    r['bpm']=b[0] if b else None; r['bpm_all']=b
    r['key']=key(tx)
    m=re.search(r'\b(\d{1,2})/(\d{1,2})\b(?=\s*(?:time|meter|metre|feel|signature|groove|\)|,|\.))',tx)
    r['metr']=m.group(0) if m else None
    r['metr_free']=bool(re.search(r'no (?:fixed |strict |clear |discernible )?(?:time signature|meter|metre)|free[\s‑-]?meter|free[\s‑-]?form|no time signature',tx,re.I))
    m=re.search(r'duration of the piece is ([\d.]+) seconds',tx)
    r['dur']=float(m.group(1)) if m else None
    r['no_vocal']=bool(re.search(r'no vocals?|there are no vocal|purely instrumental|entirely instrumental|vocals? (?:are|is) absent|without (?:any )?vocals|instrumental (?:track|piece|composition) (?:with no|without)|No lead vocal|no sung',tx,re.I))
    low=tx.lower()
    r['female']=bool(re.search(r'\bfemale|\bwoman|\bwomen|soprano|mezzo|\balto\b|\bher voice|\bshe\b',low))
    r['male']=bool(re.search(r'\bmale\b|\bman\b|\bmen\b|tenor|baritone|\bbass voice|\bhis voice|\bhe\b',low))
    r['child']=bool(re.search(r'child|boy|treble|kids',low))
    r['choir']=bool(re.search(INS['choir'],tx,re.I))
    r['ins']={k for k,p in INS.items() if re.search(p,tx,re.I)}
    r['lang']=[l for l in LANG if re.search(r'\b'+l+r'\b',tx)]
    r['wordless']=bool(re.search(r'wordless|non[\s‑-]?lexical|vocalise',low))
    r['mmss']=len(re.findall(r'\b\d{1,2}:\d{2}\b',tx))
    r['metadata']=bool(re.search(r'supplied metadata|provided metadata|according to the (?:supplied|provided|given)|as given|metadata',low))
    r['chords']=len(set(re.findall(r'\b[A-G](?:#|b|♯|♭)?(?:maj7|m7♭5|m7b5|m7|maj|min|m|7|6|dim|aug|sus\d?)\b(?:/[A-G][#b♭♯]?)?',tx)))
    r['N_silence']=bool(re.search(r'[“"(\s]N[”")\s].{0,20}silence|silence \(“?N|unresolved N\b|“N”',tx))
    r['sections']=len(re.findall(r'\b(Intro|Verse|Chorus|Bridge|Outro|Pre[\s‑-]?Chorus|Interlude|Climax|Finale|Development|Breakdown|Coda)\b',tx))
    return r
F={}
for pk,t in D.items():
    F[pk]={'MF':razbor(t['flam']['standart_music_flamingo.json']['trek']),'AFN':razbor(t['flam']['standart_audio_flamingo_next.json']['trek'])}
    g={}
    for n in ['out_t0.txt','out_t0.5.txt']:
        s=t['gem'][n]
        if not s: g[n]=None; continue
        tip=re.search(r'^ТИП:\s*(.*)',s,re.M); yz=re.search(r'^ЯЗЫК:\s*(.*)',s,re.M)
        fr=[(int(a)*60+int(b),c,d.strip()) for a,b,c,d in re.findall(r'^-?\s*\[(\d+):(\d+)\]\s*([A-Z]+):\s*(.*)',s,re.M)]
        g[n]={'tip':tip.group(1).strip() if tip else None,'yaz':yz.group(1).strip() if yz else None,'fr':fr}
    F[pk]['gem']=g
pickle.dump(F,open('flam.pkl','wb'))
n=len(F)
for m in ['MF','AFN']:
    print('==',m)
    for k in ['genre','bpm','key','metr','dur']: print(k,'разобрано',sum(1 for v in F.values() if v[m][k] is not None))
    for k in ['metr_free','no_vocal','female','male','child','choir','wordless','metadata','N_silence']: print(k,sum(1 for v in F.values() if v[m][k]))
    print(C.Counter(v[m]['genre'] for v in F.values()).most_common(15))
    print(C.Counter(v[m]['metr'] for v in F.values()).most_common(8))
    print([pk for pk,v in F.items() if v[m]['bpm'] is None][:5],[pk for pk,v in F.items() if v[m]['key'] is None][:5])
