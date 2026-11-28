#!/usr/bin/env python3
# Разногласия приборов: темп, тональность, метр, голос, пол, инструменты, длительность, язык, структура.
import pickle,re,collections as C,statistics as S,csv,json
D=pickle.load(open('syr.pkl','rb')); F=pickle.load(open('flam.pkl','rb')); N=len(D)
B='baza'
PC={'C':0,'C#':1,'Db':1,'D':2,'D#':3,'Eb':3,'E':4,'Fb':4,'E#':5,'F':5,'F#':6,'Gb':6,'G':7,'G#':8,'Ab':8,'A':9,'A#':10,'Bb':10,'B':11,'Cb':11,'B#':0}
def nk(t,m):
    if t is None: return None
    m=m.lower(); m='minor' if m in('minor','min','dorian','aeolian','phrygian') else 'major'
    return (PC[t],m)
def krel(a,b):
    if a is None or b is None: return None
    if a==b: return 'то же'
    if a[1]!=b[1]:
        if a[0]==b[0]: return 'одноимённые (лад)'
        mj,mn=(a,b) if a[1]=='major' else (b,a)
        if (mj[0]-mn[0])%12==3: return 'параллельные (относит.)'
    d=(a[0]-b[0])%12
    if d in(5,7): return 'квинта/кварта'
    return 'другое'
def trel(a,b,tol=0.04):
    if not a or not b: return None
    r=a/b
    for nm,x in [('то же',1),('×2',2),('×2',0.5),('×3',3),('×3',1/3),('×1.5',1.5),('×1.5',2/3),('×4/3',4/3),('×4/3',0.75),('×4',4),('×4',.25)]:
        if abs(r/x-1)<=tol: return nm
    return 'другое'
rows=[]
for pk,t in D.items():
    p=t['SVODKA']['priznaki']; fa=t['full_analysis']['trek.wav']; f=F[pk]; r={'papka':pk}
    # --- темп
    bl=[l.split('\t') for l in t['ss2_beat.lab'].strip().split('\n') if l]
    bt=[float(x[0]) for x in bl]; iv=[b-a for a,b in zip(bt,bt[1:]) if b>a]
    r['t_ss2']=round(60/S.median(iv),1) if iv else None
    r['t_bt']=fa['метр_beat_this']['bpm_сетки']; r['t_allin1']=fa['структура_allin1'].get('bpm')
    r['t_ess']=fa['тональность_5_профилей']['dsp_essentia']['rhythm2013']['bpm']; r['t_ess_conf']=fa['тональность_5_профилей']['dsp_essentia']['rhythm2013']['уверенность_0_5']
    r['t_lib']=fa['темп_и_krumhansl']['темп'].get('grid_librosa_догадка'); r['t_felt']=p['fa_bpm_felt']
    m=re.search(r'= ([\d.]+) в минуту',t['puls'] or ''); r['t_puls']=float(m.group(1)) if m else None
    m=re.search(r'разброс периода ([\d.]+)%',t['puls'] or ''); r['puls_razbros']=float(m.group(1)) if m else None
    r['t_MF']=f['MF']['bpm']; r['t_AFN']=f['AFN']['bpm']; r['t_params']=(t['params'] or {}).get('temp')
    # --- тональность
    pr=fa['тональность_5_профилей']['профили']
    ks={k:nk(v['тоника'],v['лад']) for k,v in pr.items()}
    r['k_prof']=ks; r['k_prof_raznyh']=len(set(ks.values()))
    r['k_fa']=nk(p['fa_tonika'],p['fa_lad'])
    kl=[l.split('\t') for l in t['ss2_key.lab'].strip().split('\n') if l]
    dur=C.Counter()
    for a,b,k in kl: dur[k]+=float(b)-float(a)
    kk=dur.most_common(1)[0][0].split(':'); r['k_ss2']=nk(kk[0],kk[1]); r['k_ss2_n']=len(dur)
    lk=fa['темп_и_krumhansl']['librosa_krumhansl'][0]; r['k_lib']=nk(lk['тоника'],lk['лад'])
    for m_ in ['MF','AFN']:
        k=f[m_]['key']; r['k_'+m_]=nk(k[0],k[1]) if k and k[0] in PC else None
    # --- метр
    r['m_bt']=p['fa_dolej_v_takte']; r['m_allin1']=fa['структура_allin1'].get('max_beat_pos')
    mm=C.Counter((x[2],x[3]) for x in bl if len(x)>=4); r['m_ss2']='/'.join(mm.most_common(1)[0][0]) if mm else None; r['m_ss2_raznyh']=len(mm)
    r['m_ss2_dolya_glavnogo']=round(mm.most_common(1)[0][1]/sum(mm.values()),2) if mm else None
    r['m_MF']=f['MF']['metr']; r['m_AFN']=f['AFN']['metr']; r['m_params']=(t['params'] or {}).get('metr')
    # --- голос
    r['g_uvr']=p['est_golos']; r['g_uvr_proc']=p['st_vokal_uvr']; r['g_ess']=p['ess_voice_instrumental']; r['g_st6']=p['st6_vocals']
    op=t['opisanie']['trek.wav']; r['g_op']=op['voice_instrumental'][0]; r['g_op_p']=op['voice_instrumental'][1]
    r['g_MF']=not f['MF']['no_vocal']; r['g_AFN']=not f['AFN']['no_vocal']
    g0=f['gem']['out_t0.txt']; r['g_gem_tip']=g0['tip'] if g0 else None; r['g_gem_fraz']=len(g0['fr']) if g0 else None
    # --- пол
    r['p_ess_female']=fa['головы_essentia']['gender']['female']; r['p_op']=op['gender'][0]; r['p_op_p']=op['gender'][1]
    r['p_registr']=p.get('voc_registr'); r['p_f0']=p.get('voc_f0_mediana_Gc')
    for m_ in ['MF','AFN']: r['p_'+m_]=('F' if f[m_]['female'] else '')+('M' if f[m_]['male'] else '')+('C' if f[m_]['child'] else '')
    # --- инструменты
    for m_ in ['MF','AFN']: r['i_'+m_]=f[m_]['ins']
    r['i_ess']=[x[0] for x in p['ess_instrumenty']]; r['i_ess_p']=dict(p['ess_instrumenty'])
    for k in ['piano','guitar','drums','bass','other','vocals']: r['st6_'+k]=p['st6_'+k]
    r['mus_udarnyh']=p['mus_udarnyh']; r['mus_prog']=p['mus_programmy']; r['ps_piano']=p['ps_piano_доля_%']
    # --- длительность
    r['d_ist']=p['dlitelnost_s']; r['d_dv']=t['dvizhenie']['dlit_s']; r['d_ss2']=t['ss2_svodka'].get('длительность_с'); r['d_fl']=t['flam']['standart_music_flamingo.json'].get('dlit_s')
    r['d_MF']=f['MF']['dur']; r['d_AFN']=f['AFN']['dur']
    r['d_gem_last']=max((x[0] for x in g0['fr']),default=None) if g0 else None
    # --- язык
    g5=f['gem']['out_t0.5.txt']
    r['y_g0']=g0['yaz'] if g0 else None; r['y_g5']=g5['yaz'] if g5 else None; r['tip_g0']=g0['tip'] if g0 else None; r['tip_g5']=g5['tip'] if g5 else None
    r['y_MF']=f['MF']['lang']; r['y_AFN']=f['AFN']['lang']
    r['fr_g0']=len(g0['fr']) if g0 else None; r['fr_g5']=len(g5['fr']) if g5 else None
    # --- структура
    a=[s for s in fa['структура_allin1']['segments'] if s['end']-s['start']>1]
    s2=[l.split('\t') for l in t['ss2_structure.lab'].strip().split('\n') if l]; s2=[(float(x),float(y),z) for x,y,z in s2]
    ba=[s['start'] for s in a[1:]]; b2=[x[0] for x in s2[1:]]
    hit=lambda X,Y,tol=3:(sum(1 for x in X if any(abs(x-y)<=tol for y in Y))/len(X)) if X else None
    r['s_n_allin1']=len(a); r['s_n_ss2']=len(s2); r['s_ss2_v_allin1']=hit(b2,ba); r['s_allin1_v_ss2']=hit(ba,b2)
    nl=lambda l:{'inst':'instrumental','interlude':'instrumental','solo':'instrumental','break':'instrumental','start':'intro','end':'outro','pre-chorus':'verse','prechorus':'verse'}.get(l,l)
    la=lambda segs,x:next((nl(l) for s,e,l in segs if s<=x<e),None)
    A=[(s['start'],s['end'],s['label']) for s in a]
    pts=range(0,int(r['d_ist']),2); pp=[(la(A,x),la(s2,x)) for x in pts]; pp=[q for q in pp if q[0] and q[1]]
    r['s_metki_sovp']=sum(1 for x,y in pp if x==y)/len(pp) if pp else None
    r['s_lab_a']=C.Counter(nl(s['label']) for s in a); r['s_lab_2']=C.Counter(nl(x[2]) for x in s2)
    r['s_fl_MF']=f['MF']['sections']; r['s_fl_AFN']=f['AFN']['sections']
    rows.append(r)
pickle.dump(rows,open('razn.pkl','wb'))
R=rows
def pr(title): print('\n=== '+title)
def tab(cnt,n=None):
    n=n or sum(cnt.values())
    for k,v in cnt.most_common(): print(f'  {v}\t{100*v/n:.1f}%\t{k}')
# ---------------- ТЕМП
pr('ТЕМП: пары приборов')
src=['t_bt','t_allin1','t_ess','t_ss2','t_lib','t_puls','t_felt','t_MF','t_AFN']
for i,a in enumerate(src):
    for b in src[i+1:]:
        c=C.Counter(trel(r[a],r[b]) for r in R if r[a] and r[b]); n=sum(c.values())
        print(f'{a} <путь> {b}: n={n} '+' | '.join(f'{k} {v} ({100*v/n:.0f}%)' for k,v in c.most_common()))
mach=['t_bt','t_allin1','t_ess','t_ss2']
def cls(r,keys):
    v=[r[k] for k in keys if r[k]]; g=[]
    for x in v:
        for q in g:
            if abs(x/q[0]-1)<=0.04: q.append(x);break
        else: g.append([x])
    return g
c=C.Counter(len(cls(r,mach)) for r in R); print('число разных темпов среди 4 машинных (bt, allin1, essentia, ss2):'); tab(c)
okt=[r for r in R if len(cls(r,mach))>1 and all(trel(a[0],b[0]) in('×2','×4','×3','×1.5','×4/3') for a in cls(r,mach) for b in cls(r,mach) if a is not b)]
print('из них только кратные расхождения (×2,×3,×1.5,×4/3):',len(okt))
print('MF = bt (±4%):',sum(1 for r in R if trel(r['t_MF'],r['t_bt'])=='то же'),' MF = ess:',sum(1 for r in R if trel(r['t_MF'],r['t_ess'])=='то же'),'MF=AFN',sum(1 for r in R if trel(r['t_MF'],r['t_AFN'])=='то же'))
print('Flamingo BPM не совпал НИ с одним машинным (ни напрямую, ни кратно): MF',sum(1 for r in R if r['t_MF'] and all(trel(r['t_MF'],r[k])=='другое' for k in mach)),'AFN',sum(1 for r in R if r['t_AFN'] and all(trel(r['t_AFN'],r[k])=='другое' for k in mach)))
print('дробных BPM у Flamingo (с десятичной частью): MF',sum(1 for r in R if r['t_MF'] and r['t_MF']%1),'AFN',sum(1 for r in R if r['t_AFN'] and r['t_AFN']%1))
print('топ значений MF',C.Counter(r['t_MF'] for r in R).most_common(8),'AFN',C.Counter(r['t_AFN'] for r in R).most_common(8))
print('топ bt',C.Counter(r['t_bt'] for r in R).most_common(8),'уникальных bt',len(set(r['t_bt'] for r in R)),'felt',C.Counter(r['t_felt'] for r in R).most_common(6))
print('felt/bt отношения',C.Counter(round(r['t_bt']/r['t_felt'],1) for r in R).most_common(8))
print('puls: разброс>5%',sum(1 for r in R if r['puls_razbros'] and r['puls_razbros']>5),' puls нет',sum(1 for r in R if r['t_puls'] is None), 'puls bpm <40:',sum(1 for r in R if r['t_puls'] and r['t_puls']<40))
print('PARAMS флаг СПОРНО темп:',sum(1 for t in D.values() if any('СПОРНО темп' in x for x in (t['params'] or {}).get('flagi',[]))),'СПОРНО ключ/тональн:',sum(1 for t in D.values() if any(re.search('СПОРНО.*(ключ|тональ)',x) for x in (t['params'] or {}).get('flagi',[]))))
print(C.Counter(re.sub(r'[\d.]+','N',x)[:60] for t in D.values() for x in (t['params'] or {}).get('flagi',[])).most_common(12))
print('худшие по темпу (≥3 разных машинных):')
for r in sorted(R,key=lambda r:-len(cls(r,mach)))[:10]: print('  ',B+r['papka'],{k:r[k] for k in src})
# ---------------- ТОНАЛЬНОСТЬ
pr('ТОНАЛЬНОСТЬ')
tab(C.Counter(r['k_prof_raznyh'] for r in R)); 
print('пары:')
ksrc=['k_fa','k_ss2','k_lib','k_MF','k_AFN']
for i,a in enumerate(ksrc):
    for b in ksrc[i+1:]:
        c=C.Counter(krel(r[a],r[b]) for r in R if r[a] and r[b]); n=sum(c.values())
        print(f'{a} <путь> {b}: n={n} '+' | '.join(f'{k} {v} ({100*v/n:.0f}%)' for k,v in c.most_common()))
for pn in ['edma','temperley','krumhansl','bgate','shaath']:
    c=C.Counter(krel(r['k_prof'][pn],r['k_fa']) for r in R); print('профиль',pn,'<путь> k_fa:',dict(c))
print('лад: fa minor',sum(1 for r in R if r['k_fa'][1]=='minor'),'ss2 minor',sum(1 for r in R if r['k_ss2'][1]=='minor'),'MF minor',sum(1 for r in R if r['k_MF'] and r['k_MF'][1]=='minor'),'AFN minor',sum(1 for r in R if r['k_AFN'] and r['k_AFN'][1]=='minor'))
print('лад расходится fa~ss2:',sum(1 for r in R if r['k_fa'][1]!=r['k_ss2'][1]))
al=lambda r:[r[k] for k in ['k_fa','k_ss2','k_MF','k_AFN'] if r[k]]
print('все 4 (fa, ss2, MF, AFN) назвали одну тональность:',sum(1 for r in R if len(set(al(r)))==1 and len(al(r))==4),'; 4 разных:',sum(1 for r in R if len(set(al(r)))==4),'; 3 разных',sum(1 for r in R if len(set(al(r)))==3))
print('fa и ss2 (два независимых машинных) согласны, а обе Flamingo — нет:',sum(1 for r in R if r['k_fa']==r['k_ss2'] and r['k_MF'] and r['k_AFN'] and r['k_MF']!=r['k_fa'] and r['k_AFN']!=r['k_fa']))
print('ss2 смен тональности >0:',sum(1 for r in R if r['k_ss2_n']>1))
print('C major у Flamingo: MF',sum(1 for r in R if r['k_MF']==(0,'major')),'AFN',sum(1 for r in R if r['k_AFN']==(0,'major')),'fa',sum(1 for r in R if r['k_fa']==(0,'major')),'ss2',sum(1 for r in R if r['k_ss2']==(0,'major')))
print('худшие (4 разных тональности):')
for r in [r for r in R if len(set(al(r)))==4][:10]: print('  ',B+r['papka'],{k:r[k] for k in ksrc},'профилей разных',r['k_prof_raznyh'])
# ---------------- МЕТР
pr('МЕТР')
print('beat_this долей_в_такте:',C.Counter(round(r['m_bt']) for r in R).most_common(), 'нецелых (|x-round|>0.15):',sum(1 for r in R if abs(r['m_bt']-round(r['m_bt']))>0.15),'<2 или >6:',[(r['papka'],r['m_bt']) for r in R if r['m_bt']<2 or r['m_bt']>6])
print('allin1 max позиция доли:',C.Counter(r['m_allin1'] for r in R).most_common())
print('ss2 главный метр:',C.Counter(r['m_ss2'] for r in R).most_common(),'треков с >1 метром в ss2:',sum(1 for r in R if r['m_ss2_raznyh']>1),'главный метр <90% долей:',sum(1 for r in R if r['m_ss2_dolya_glavnogo']<0.9))
print('MF:',C.Counter(r['m_MF'] for r in R).most_common(),'AFN:',C.Counter(r['m_AFN'] for r in R).most_common(),'PARAMS:',C.Counter(r['m_params'] for r in R).most_common())
tri=lambda r:[round(r['m_bt'])==3 or round(r['m_bt'])==6, r['m_allin1']==3, r['m_ss2'] in('3/4','6/8','12/8','9/8')]
print('трёхдольность: bt',sum(tri(r)[0] for r in R),'allin1',sum(tri(r)[1] for r in R),'ss2',sum(tri(r)[2] for r in R),'хоть один',sum(any(tri(r)) for r in R),'все три',sum(all(tri(r)) for r in R))
print('метр расходится между bt(окр.), allin1, ss2(числитель):',sum(1 for r in R if len({round(r['m_bt']),r['m_allin1'],int(r['m_ss2'].split('/')[0])})>1))
for r in [r for r in R if any(tri(r)) and not all(tri(r))][:10]: print('  ',B+r['papka'],r['m_bt'],r['m_allin1'],r['m_ss2'],r['m_MF'],r['m_AFN'])
# ---------------- ГОЛОС
pr('ГОЛОС ЕСТЬ/НЕТ')
c=C.Counter((r['g_uvr'],r['g_ess']>0.5,r['g_MF'],r['g_AFN']) for r in R)
print('(UVR≥5%, Essentia voice>0.5, MF, AFN):'); tab(c)
print('UVR да, ess<0.5:',sum(1 for r in R if r['g_uvr'] and r['g_ess']<0.5),'UVR нет, ess>0.5:',sum(1 for r in R if not r['g_uvr'] and r['g_ess']>0.5))
print('UVR да, MF «нет вокала»:',sum(1 for r in R if r['g_uvr'] and not r['g_MF']),'UVR да, AFN «нет вокала»:',sum(1 for r in R if r['g_uvr'] and not r['g_AFN']),'UVR нет, MF описал вокал:',sum(1 for r in R if not r['g_uvr'] and r['g_MF']),'UVR нет, AFN описал вокал:',sum(1 for r in R if not r['g_uvr'] and r['g_AFN']))
print('MF≠AFN по наличию голоса:',sum(1 for r in R if r['g_MF']!=r['g_AFN']))
print('opisanie voice/instr vs full_analysis ess (метка расходится):',sum(1 for r in R if (r['g_op']=='voice')!=(r['g_ess']>0.5)),'|Δp|>0.1:',sum(1 for r in R if abs((r['g_op_p'] if r['g_op']=='voice' else 1-r['g_op_p'])-r['g_ess'])>0.1))
print('UVR доля 3..8% (у порога 5%):',sum(1 for r in R if 3<=r['g_uvr_proc']<=8),'; без голоса, но UVR 2..5%:',[(r['papka'],r['g_uvr_proc'],r['g_ess']) for r in R if not r['g_uvr'] and r['g_uvr_proc']>=2])
print('Gemini тип (t0):',C.Counter(r['g_gem_tip'] for r in R).most_common())
print('все согласны «есть голос»:',sum(1 for r in R if r['g_uvr'] and r['g_ess']>0.5 and r['g_MF'] and r['g_AFN']),'все «нет»:',sum(1 for r in R if not r['g_uvr'] and r['g_ess']<=0.5 and not r['g_MF'] and not r['g_AFN']))
print('примеры: UVR нет голоса, но Essentia>0.5 и обе Flamingo описали вокал:')
for r in [r for r in R if not r['g_uvr'] and r['g_ess']>0.5 and r['g_MF'] and r['g_AFN']][:10]: print('  ',B+r['papka'],'uvr%',r['g_uvr_proc'],'ess',r['g_ess'],'st6',r['g_st6'])
print('примеры: UVR голос есть, обе Flamingo — «нет вокала»:')
for r in [r for r in R if r['g_uvr'] and not r['g_MF'] and not r['g_AFN']][:10]: print('  ',B+r['papka'],'uvr%',r['g_uvr_proc'],'ess',r['g_ess'],'gem',r['g_gem_tip'],r['g_gem_fraz'])
# ---------------- ПОЛ
pr('ПОЛ / ТИП ГОЛОСА (только 208 с голосом)')
G=[r for r in R if r['g_uvr']]
print('Essentia female>0.5:',sum(1 for r in G if r['p_ess_female']>0.5),'из',len(G),'; регистр:',C.Counter(r['p_registr'] for r in G).most_common())
print('MF:',C.Counter(r['p_MF'] for r in G).most_common(),'AFN:',C.Counter(r['p_AFN'] for r in G).most_common())
def fl(r,m): 
    s=r['p_'+m]; return 'F' if s in('F','FC') else 'M' if s in('M','MC') else None
for m in ['MF','AFN']:
    X=[r for r in G if fl(r,m)]
    print(m,'однозначный пол назван у',len(X),'; расходится с Essentia:',sum(1 for r in X if (fl(r,m)=='F')!=(r['p_ess_female']>0.5)))
X=[r for r in G if fl(r,'MF') and fl(r,'AFN')]; print('MF≠AFN (оба однозначны, n=%d):'%len(X),sum(1 for r in X if fl(r,'MF')!=fl(r,'AFN')))
print('Essentia female>0.5 при медиане f0<165 Гц:',sum(1 for r in G if r['p_ess_female']>0.5 and r['p_f0'] and r['p_f0']<165),'; male при f0>330:',sum(1 for r in G if r['p_ess_female']<0.5 and r['p_f0'] and r['p_f0']>330))
print('f0 медиана мин',min(r['p_f0'] for r in G if r['p_f0']),'; f0<200 Гц:',sum(1 for r in G if r['p_f0'] and r['p_f0']<200),'; регистр бас/баритон:',sum(1 for r in G if r['p_registr'] and 'бас' in r['p_registr'] or r['p_registr'] and 'барит' in r['p_registr']))
print('opisanie gender ≠ full_analysis gender:',sum(1 for r in G if (r['p_op']=='female')!=(r['p_ess_female']>0.5)))
print('оба Flamingo M, Essentia F>0.5, регистр:')
for r in [r for r in G if fl(r,'MF')=='M' and fl(r,'AFN')=='M' and r['p_ess_female']>0.5][:10]: print('  ',B+r['papka'],r['p_ess_female'],r['p_registr'],r['p_f0'])
print('  всего таких',sum(1 for r in G if fl(r,'MF')=='M' and fl(r,'AFN')=='M' and r['p_ess_female']>0.5),'; обратных (обе F, Essentia M):',sum(1 for r in G if fl(r,'MF')=='F' and fl(r,'AFN')=='F' and r['p_ess_female']<0.5))
print('дети названы хоть одной Flamingo:',sum(1 for r in G if 'C' in r['p_MF'] or 'C' in r['p_AFN']),'обеими:',sum(1 for r in G if 'C' in r['p_MF'] and 'C' in r['p_AFN']),'; хор: MF',sum(1 for r in G if 'choir' in r['i_MF']),'AFN',sum(1 for r in G if 'choir' in r['i_AFN']),'обе',sum(1 for r in G if 'choir' in r['i_MF'] and 'choir' in r['i_AFN']))
# ---------------- ИНСТРУМЕНТЫ
pr('ИНСТРУМЕНТЫ')
for ins in ['piano','guitar','drums','bass','synth','strings','brass','choir','organ','harp','flute','bells']:
    a=sum(1 for r in R if ins in r['i_MF']); b=sum(1 for r in R if ins in r['i_AFN']); ab=sum(1 for r in R if ins in r['i_MF'] and ins in r['i_AFN'])
    print(f'{ins}: MF {a} AFN {b} обе {ab} Жаккар {ab/max(1,a+b-ab):.2f}')
jac=[len(r['i_MF']&r['i_AFN'])/max(1,len(r['i_MF']|r['i_AFN'])) for r in R]; print('Жаккар наборов инструментов MF~AFN: медиана',round(S.median(jac),2),'<0.5 у',sum(1 for j in jac if j<0.5))
for ins,th in [('piano',0.5),('guitar',1.0),('drums',2.0),('bass',2.0)]:
    for m in ['MF','AFN']:
        cl=[r for r in R if ins in r['i_'+m]]; z=[r for r in cl if r['st6_'+ins]<th]
        nc=[r for r in R if ins not in r['i_'+m] and r['st6_'+ins]>=10]
        print(f'{m} назвал {ins}: {len(cl)}; из них стем {ins} <{th}% энергии: {len(z)} ({100*len(z)/max(1,len(cl)):.0f}%); не назвал при стеме ≥10%: {len(nc)}')
print('piano: Essentia в топе инструментов (p≥0.15):',sum(1 for r in R if r['i_ess_p'].get('piano',0)>=0.15),'; из них стем piano<0.5%:',sum(1 for r in R if r['i_ess_p'].get('piano',0)>=0.15 and r['st6_piano']<0.5))
print('стем piano ≥5%:',sum(1 for r in R if r['st6_piano']>=5),'; ≥1%:',sum(1 for r in R if r['st6_piano']>=1),'; =0.0:',sum(1 for r in R if r['st6_piano']==0))
print('ударные: Flamingo(обе) назвали, MuScriptor ударных нот 0:',sum(1 for r in R if 'drums' in r['i_MF'] and 'drums' in r['i_AFN'] and r['mus_udarnyh']==0),'; mus_udarnyh=0 всего',sum(1 for r in R if r['mus_udarnyh']==0),'; стем drums<2% всего',sum(1 for r in R if r['st6_drums']<2),'; стем drums<2%, а MuScriptor ударных >200:',sum(1 for r in R if r['st6_drums']<2 and r['mus_udarnyh']>200))
print('Essentia топ-1 инструмент:',C.Counter(r['i_ess'][0] for r in R).most_common(8))
print('MuScriptor программы GM (частота):',C.Counter(x for r in R for x in r['mus_prog']).most_common(12))
print('примеры: обе Flamingo назвали piano, стем piano <0.5%:')
for r in sorted([r for r in R if 'piano' in r['i_MF'] and 'piano' in r['i_AFN'] and r['st6_piano']<0.5],key=lambda r:r['st6_piano'])[:10]: print('  ',B+r['papka'],'st6_piano',r['st6_piano'],'ess piano',r['i_ess_p'].get('piano'))
print('  всего',sum(1 for r in R if 'piano' in r['i_MF'] and 'piano' in r['i_AFN'] and r['st6_piano']<0.5))
# ---------------- ДЛИТЕЛЬНОСТЬ
pr('ДЛИТЕЛЬНОСТЬ')
print('|ist-dv|>1с:',sum(1 for r in R if abs(r['d_ist']-r['d_dv'])>1),'|ist-ss2|>1с:',sum(1 for r in R if r['d_ss2'] and abs(r['d_ist']-r['d_ss2'])>1),'|ist-flam dlit_s|>1с:',sum(1 for r in R if r['d_fl'] and abs(r['d_ist']-r['d_fl'])>1))
for m in ['MF','AFN']:
    X=[r for r in R if r['d_'+m]]; e=[r['d_'+m]/r['d_ist'] for r in X]
    print(m,'заявил длительность:',len(X),'; в пределах ±5%:',sum(1 for x in e if abs(x-1)<=0.05),'; занижена >20%:',sum(1 for x in e if x<0.8),'; завышена >20%:',sum(1 for x in e if x>1.2),'; медиана отношения',round(S.median(e),2),'; заявлено <125 с:',sum(1 for r in X if r['d_'+m]<125),'; медиана заявл.',S.median(r['d_'+m] for r in X))
print('Gemini последняя метка времени > длительности трека:',sum(1 for r in R if r['d_gem_last'] and r['d_gem_last']>r['d_ist']+2),'; последняя метка <50% длины:',sum(1 for r in R if r['d_gem_last'] and r['d_gem_last']<0.5*r['d_ist']),'; <70%:',sum(1 for r in R if r['d_gem_last'] and r['d_gem_last']<0.7*r['d_ist']))
print('длительность >360 с:',sum(1 for r in R if r['d_ist']>360),'; <120 с:',sum(1 for r in R if r['d_ist']<120))
for r in sorted([r for r in R if r['d_AFN']],key=lambda r:r['d_AFN']/r['d_ist'])[:6]: print('  ',B+r['papka'],'факт',r['d_ist'],'AFN',r['d_AFN'],'MF',r['d_MF'])
# ---------------- ЯЗЫК
pr('ЯЗЫК / ТИП ТЕКСТА')
print('t0 тип:',C.Counter(r['tip_g0'] for r in G).most_common(),'t0.5:',C.Counter(r['tip_g5'] for r in G).most_common())
print('тип расходится t0~t0.5:',sum(1 for r in G if r['tip_g0']!=r['tip_g5']),'; язык расходится:',sum(1 for r in G if r['y_g0']!=r['y_g5']))
print('язык t0:',C.Counter(r['y_g0'] for r in G).most_common(25))
rat=[min(r['fr_g0'],r['fr_g5'])/max(r['fr_g0'],r['fr_g5'],1) for r in G]; print('число фраз t0~t0.5: медиана отношения min/max',round(S.median(rat),2),'; <0.7 у',sum(1 for x in rat if x<0.7),'; <0.5 у',sum(1 for x in rat if x<0.5))
RU={'английский':'English','французский':'French','немецкий':'German','итальянский':'Italian','испанский':'Spanish','латынь':'Latin','русский':'Russian','латышский':'Latvian','португальский':'Portuguese','японский':'Japanese','шведский':'Swedish','норвежский':'Norwegian','исландский':'Icelandic','иврит':'Hebrew','арабский':'Arabic','хинди':'Hindi','греческий':'Greek','польский':'Polish','чешский':'Czech','ирландский':'Irish','гэльский':'Gaelic','санскрит':'Sanskrit','болгарский':'Bulgarian'}
def ge(r): 
    y=(r['y_g0'] or '').lower()
    return [v for k,v in RU.items() if k in y]
X=[r for r in G if ge(r)]
print('Gemini назвал распознаваемый язык:',len(X),'; нераспознано/нет:',C.Counter(r['y_g0'] for r in G if not ge(r)).most_common(8))
for m in ['MF','AFN']:
    nolang=sum(1 for r in X if not r['y_'+m]); bad=sum(1 for r in X if r['y_'+m] and not set(r['y_'+m])&set(ge(r)))
    print(m,'язык не назван:',nolang,'; назван и не пересекается с Gemini:',bad,'; совпал:',len(X)-nolang-bad)
print('примеры несовпадения языка (обе Flamingo ≠ Gemini):')
for r in [r for r in X if r['y_MF'] and r['y_AFN'] and not set(r['y_MF'])&set(ge(r)) and not set(r['y_AFN'])&set(ge(r))][:10]: print('  ',B+r['papka'],'Gemini',r['y_g0'],'/',r['y_g5'],'MF',r['y_MF'],'AFN',r['y_AFN'])
# ---------------- СТРУКТУРА
pr('СТРУКТУРА')
a=[r['s_ss2_v_allin1'] for r in R if r['s_ss2_v_allin1'] is not None]; b=[r['s_allin1_v_ss2'] for r in R if r['s_allin1_v_ss2'] is not None]; l=[r['s_metki_sovp'] for r in R if r['s_metki_sovp'] is not None]
print('доля границ ss2, у которых есть граница allin1 в ±3 с: медиана',round(S.median(a),2),'; <0.5 у',sum(1 for x in a if x<0.5),'из',len(a))
print('доля границ allin1, найденных в ss2 ±3 с: медиана',round(S.median(b),2),'; <0.5 у',sum(1 for x in b if x<0.5))
print('совпадение меток секций по времени (шаг 2 с, метки сведены): медиана',round(S.median(l),2),'; <0.5 у',sum(1 for x in l if x<0.5),'; <0.3 у',sum(1 for x in l if x<0.3),'; ≥0.8 у',sum(1 for x in l if x>=0.8))
la=C.Counter(); l2=C.Counter()
for r in R: la.update(r['s_lab_a']); l2.update(r['s_lab_2'])
print('метки allin1:',la.most_common(),'\nметки ss2:',l2.most_common())
print('нет chorus: allin1',sum(1 for r in R if not r['s_lab_a'].get('chorus')),'ss2',sum(1 for r in R if not r['s_lab_2'].get('chorus')),'; chorus есть в одном и нет в другом:',sum(1 for r in R if bool(r['s_lab_a'].get('chorus'))!=bool(r['s_lab_2'].get('chorus'))))
print('число секций: allin1 медиана',S.median(r['s_n_allin1'] for r in R),'ss2',S.median(r['s_n_ss2'] for r in R),'; |разница|≥5 у',sum(1 for r in R if abs(r['s_n_allin1']-r['s_n_ss2'])>=5))
print('Flamingo: названий секций в тексте — MF медиана',S.median(r['s_fl_MF'] for r in R),'AFN',S.median(r['s_fl_AFN'] for r in R),'; 0 секций: MF',sum(1 for r in R if r['s_fl_MF']==0),'AFN',sum(1 for r in R if r['s_fl_AFN']==0))
for r in sorted([r for r in R if r['s_metki_sovp'] is not None],key=lambda r:r['s_metki_sovp'])[:8]: print('  ',B+r['papka'],'метки совп.',round(r['s_metki_sovp'],2),'границы',round(r['s_ss2_v_allin1'] or 0,2),'секций',r['s_n_allin1'],r['s_n_ss2'])
# CSV
w=csv.writer(open('raznoglasiya_po_trekam.csv','w',encoding='utf-8-sig',newline=''))
cols=['papka']+src+['k_fa','k_ss2','k_lib','k_MF','k_AFN','k_prof_raznyh','m_bt','m_allin1','m_ss2','m_MF','m_AFN','g_uvr','g_uvr_proc','g_ess','g_MF','g_AFN','g_gem_tip','p_ess_female','p_registr','p_MF','p_AFN','st6_piano','st6_guitar','st6_drums','d_ist','d_MF','d_AFN','y_g0','y_g5','s_n_allin1','s_n_ss2','s_ss2_v_allin1','s_metki_sovp']
NM=['C','C#','D','Eb','E','F','F#','G','Ab','A','Bb','B']
w.writerow(cols+['temp_raznyh_mashinnyh','i_MF','i_AFN'])
for r in R:
    row=[]
    for c in cols:
        v=r[c]
        if c.startswith('k_') and isinstance(v,tuple): v=NM[v[0]]+' '+v[1]
        if isinstance(v,float): v=round(v,3)
        row.append(v)
    w.writerow(row+[len(cls(r,mach)),' '.join(sorted(r['i_MF'])),' '.join(sorted(r['i_AFN']))])
