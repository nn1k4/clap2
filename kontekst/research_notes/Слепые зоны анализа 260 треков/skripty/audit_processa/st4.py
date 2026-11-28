import json,re,collections,statistics as st
P=json.load(open('P.json'))
C=collections.Counter
d=json.load(open('0048_era_divano/stemy.json')); print('_golos',d.get('_golos'))
d=json.load(open('1797_my_army_of_lovers/stemy.json')); print('_golos army',d.get('_golos'))
print('mauriat ess_voice',dict(P)['1287_paul_mauriat_alla_figaro']['ess_voice_instrumental'],'army',dict(P)['1797_my_army_of_lovers']['ess_voice_instrumental'],'divano',dict(P)['0048_era_divano']['ess_voice_instrumental'])
nv=[(p,r) for p,r in P if not r['est_golos']]
print('noVoice n',len(nv),'ess_voice>0.5:',sum(r['ess_voice_instrumental']>0.5 for p,r in nv),'>0.8:',sum(r['ess_voice_instrumental']>0.8 for p,r in nv),'uvr>=2%:',sum(r['st_vokal_uvr']>=2 for p,r in nv),'uvr>=3:',sum(r['st_vokal_uvr']>=3 for p,r in nv),'st6voc>=5:',sum(r['st6_vocals']>=5 for p,r in nv),'pk_vokala notnull:',sum(r.get('pk_вокала_%') is not None for p,r in nv))
# flamingo says vocals for no-voice
def ftxt(p,m):
    try: return json.dumps(json.load(open(f'{p}/flamingo/standart_{m}.json')),ensure_ascii=False)
    except: return ''
both=0;one=0;lst=[]
for p,r in nv:
    a=ftxt(p,'audio_flamingo_next'); b=ftxt(p,'music_flamingo')
    na=bool(re.search(r'[Nn]o vocals|instrumental \(no|[Ii]nstrumental piece|no vocal',a)); nb=bool(re.search(r'[Nn]o vocals|no vocal|[Ii]nstrumental piece',b))
    if not na and not nb: both+=1; lst.append(p)
    elif not na or not nb: one+=1
print('noVoice: both Flamingo describe vocals (no "no vocals" phrase):',both,'one:',one); print(lst)
# voiced with low ess voice
vo=[(p,r) for p,r in P if r['est_golos']]
print('voiced: uvr<8:',sum(r['st_vokal_uvr']<8 for p,r in vo),'ess_voice<0.5:',sum(r['ess_voice_instrumental']<0.5 for p,r in vo))
# flamingo duration & tempo
rat={'audio_flamingo_next':[], 'music_flamingo':[]}; tm={'audio_flamingo_next':C(), 'music_flamingo':C()}; nodur=C()
for p,r in P:
    for m in rat:
        t=ftxt(p,m)
        mm=re.search(r'duration of the (?:piece|track|song) is ([\d.]+) seconds',t)
        if mm: rat[m].append(float(mm.group(1))/r['dlitelnost_s'])
        else: nodur[m]+=1
        b=re.search(r'≈\s?([\d.]+)\s?BPM',t)
        if b:
            x=float(b.group(1)); g=r['fa_bpm_setki']
            k='=setka' if abs(x-g)/g<0.04 else ('=felt' if abs(x-r['fa_bpm_felt'])/r['fa_bpm_felt']<0.04 else ('x2/x0.5' if min(abs(x-2*g),abs(x-g/2))/g<0.05 else 'other'))
            tm[m][k]+=1
        else: tm[m]['none']+=1
for m in rat:
    x=sorted(rat[m]); print(m,'dur ratio n',len(x),'median',round(st.median(x),2) if x else None,'<0.6:',sum(a<0.6 for a in x),'0.9-1.1:',sum(0.9<=a<=1.1 for a in x),'nodur',nodur[m],'tempo',dict(tm[m]))
# puls verdicts
pv=C(); rv=C(); half=0
for p,r in P:
    t=open(p+'/puls_i_roli.txt').read()
    pv['plyvet' if 'темп плывёт' in t else ('rovnyj' if 'пульс РОВНЫЙ' in t else ('pochti' if 'почти ровный' in t else 'other'))]+=1
    rv['roli NE opredelyayutsya' if 'НЕ определяются' in t else 'roli est']+=1
    m=re.search(r'по кускам 30 с: ([\d. ]+)',t)
    if m:
        v=[float(x) for x in m.group(1).split()]
        md=st.median(v)
        if any(abs(a/md-2)<0.08 or abs(a/md-0.5)<0.04 or abs(a/md-1.5)<0.05 or abs(a/md-0.667)<0.04 or abs(a/md-0.75)<0.03 for a in v): half+=1
    mm=re.search(r'= ([\d.]+) в минуту',t)
    if mm:
        q=r['fa_bpm_setki']/float(mm.group(1)); pv['puls_vs_setka_'+str(round(q) if abs(q-round(q))<0.1 else 'drob')]+=1
print(pv,rv,'chunks with x2/x0.5/x1.5 period jumps:',half)
# dvizhenie stemy
ds=C()
for p,r in P:
    d=json.load(open(p+'/dvizhenie.json')); ds[tuple(sorted((d.get('stemy') or {}).keys()))]+=1
print('dvizhenie stemy',ds)
# gender vs flamingo male mention
gm=0;tot=0;ex=[]
for p,r in vo:
    if r['ess_gender'] is None: continue
    t=(ftxt(p,'audio_flamingo_next')+ftxt(p,'music_flamingo')).lower()
    male=bool(re.search(r'\bmale (voice|vocal|singer|tenor|baritone|lead)|baritone',t)); fem=bool(re.search(r'female',t))
    if r['ess_gender']>0.7 and male and not fem: gm+=1; ex.append((p,round(r['ess_gender'],2),r['voc_registr']))
print('ess_gender>0.7 (female) but Flamingo only male:',gm,ex[:12])
print('registr bas/bariton',[(p,r['voc_f0_mediana_Gc']) for p,r in vo if r['voc_registr']=='бас/баритон'])
print('gender<0.3',sum(r['ess_gender']<0.3 for p,r in vo),'f0<165Hz',sum(r['voc_f0_mediana_Gc']<165 for p,r in vo))
print('vib dolya<0.1',sum(r['voc_vibrato_dolya_not']<0.1 for p,r in vo),'ps_mnogogolosie<1.3',sum(r['ps_многоголосие']<1.3 for p,r in vo),'voc_polifoniya>=2',sum(r['voc_polifoniya']>=2 for p,r in vo))
