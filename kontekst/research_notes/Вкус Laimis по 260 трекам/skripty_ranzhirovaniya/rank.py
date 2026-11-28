import pickle, json, numpy as np, collections
from scipy.stats import spearmanr, rankdata
B='baza'
c=pickle.load(open('cap.pkl','rb')); T,D,H,R,DV=c['T'],c['D'],c['H'],c['R'],c['DV']
S=json.load(open(B+'/SPISOK.json'))[:260]; P=[s['papka'] for s in S]; Sd={s['papka']:s for s in S}
Tp={p['_papka']:p for p in T}
flag=lambda r,pole,x: float(x in r.get('music',{}).get(pole,[]))+float(x in r.get('next',{}).get(pole,[]))
vflag=lambda r,x: float(r.get('music',{}).get('vok',{}).get(x,False))+float(r.get('next',{}).get('vok',{}).get(x,False))
rows=[]
for k in P:
    p=Tp[k]; r=R.get(k,{}); h=H.get(k,{}); d=D.get(k); dv=DV.get(k)
    v={'fl_синти-поп/нью-вейв/диско':max(flag(r,'zhanry','synth-pop'),flag(r,'zhanry','new wave'),flag(r,'zhanry','disco/italo')),
     'fl_хор/сакральное':flag(r,'zhanry','choral/sacred'),'fl_эмбиент':max(flag(r,'zhanry','ambient'),flag(r,'zhanry','dark ambient')),
     'fl_неокласс/классика/кино':max(flag(r,'zhanry','neoclassical'),flag(r,'zhanry','classical'),flag(r,'zhanry','cinematic/soundtrack')),
     'fl_трип-хоп/даунтемпо':flag(r,'zhanry','trip-hop/downtempo'),'fl_хаус/техно/edm':max(flag(r,'zhanry','house'),flag(r,'zhanry','techno'),flag(r,'zhanry','electronic/edm')),
     'fl_хор_голоса':vflag(r,'хор'),'fl_собор/церковь':flag(r,'prod','cathedral/church/chapel'),
     'fl_драм-машина':flag(r,'instr','драм-машина/электронные ударные'),'fl_струнные/оркестр':max(flag(r,'instr','струнные'),flag(r,'instr','оркестр')),
     'fl_тьма':flag(r,'nastr','тьма/мрак'),'fl_радость':flag(r,'nastr','радость/подъём'),
     'минор':float(h.get('lad')=='minor') if h else np.nan,'bVII':h.get('bVII',np.nan) if h else np.nan,'круг':(h.get('krug_pokrytie') or 0) if h else np.nan,
     'темп':(p.get('fa_bpm_setki') or 115)/120,'голос':float(p['est_golos']),'вокал_стем':(p.get('st6_vocals') or 0)/50,
     'ударные_стем':(p.get('st6_drums') or 0)/30,'повторы_нот':d['povtor'] if d else np.nan,'шаги':d['shag_1_2'] if d else np.nan,
     'танцевальность':p.get('ess_danceability') or 0,'электронность':p.get('ess_mood_electronic') or 0,
     'атаки_гарм':dv['ataki_garm']/5 if dv else np.nan,'размах_дБ':dv['razmah']/10 if dv else np.nan,'пик_громкости':dv['pik'] if dv else np.nan,
     'оживление':dv['ozhivlenie'] if dv else np.nan,'ударная_доля':dv['udarnaya']*3 if dv else np.nan}
    rows.append(v)
IM=list(rows[0]); X=np.array([[r[i] for i in IM] for r in rows],float)
nmiss=int(np.isnan(X).any(1).sum())
X=np.where(np.isnan(X),np.nanmedian(X,0),X); Z=(X-X.mean(0))/(X.std(0)+1e-9)
L=np.array([Sd[k]['ball_pleylistov'] for k in P]); BOB=np.array(['best_of_the_best' in Sd[k]['pozicii'] for k in P])
NPL=np.array([Sd[k]['pleylistov'] for k in P])
# --- копии одной записи / одной песни
sha={k:json.load(open(f'{B}/{k}/istochnik.json')).get('sha256') for k in P}
GR=[('0001_libera_orinoco_flow','0071_enya_libera_fiona_pears_the_city_of_prague_philharmonic_orch'),
 ('0179_vanessa_mae_royal_philharmonic_orchestra_mike_batt_widescree','1037_vanessa_mae_widescreen'),
 ('0571_romano_musumarra_il_canto','0051_luciano_pavarotti_il_canto'),
 ('0006_robert_prizeman_stay_with_me','0002_libera_stay_with_me'),
 ('0249_eurythmics_annie_lennox_dave_stewart_i_saved_the_world_today','0636_eurythmics_i_saved_the_world_today'),
 ('2825_slove_flash','1748_slove_sarah_rebecca_flash_radio_edit'),
 ('1961_orchestral_manoeuvres_in_the_dark_enola_gay_remastered_2003','2780_orchestral_manoeuvres_in_the_dark_enola_gay'),
 ('2441_eolika_gundega_kļaviņa_smaidiet_un_labi_būs','1693_eolika_smaidiet_un_labi_būs'),
 ('0468_janis_sprogis_pērļu_zvejnieks','1329_janis_sprogis_zēnu_koris_filharmonijas_kamerorķestris_raimon'),
 ('1107_blondie_heart_of_glass','2682_blondie_once_i_had_a_love_1975_version_remastered_2001'),
 ('2193_fpu_crockett_s_theme','1966_jan_hammer_crockett_s_theme')]
# CLAP
f=json.load(open('files_okna.json')); fi={q.lower():i for i,q in enumerate(f)}
E=np.load('embeddings_okna.npy')[[fi[Sd[k]['put'].lower()] for k in P]].astype(float)
en=np.linalg.norm(E,axis=1); okE=en>1e-6; E[okE]/=en[okE,None]
core=np.load('taste_core_center.npy').astype(float); core/=np.linalg.norm(core)
dur={k:json.load(open(f'{B}/{k}/istochnik.json')).get('dlitelnost_s') for k in P}
ix={k:i for i,k in enumerate(P)}
pairinfo=[]
for a,b in GR:
    i,j=ix[a],ix[b]
    cs=float(E[i]@E[j]) if okE[i] and okE[j] else None
    zd=float(np.linalg.norm(Z[i]-Z[j]))
    pairinfo.append((a,b,cs,zd,dur[a],dur[b],Sd[a]['pozicii'],Sd[b]['pozicii'],sha[a]==sha[b]))
# same recording: durations within 3 s (manual list checked below); others = версия/кавер
copy_of={}  # младшая копия -> главная
for a,b,cs,zd,da,db,pa,pb,_ in pairinfo:
    same = abs(da-db)<3 or (cs is not None and cs>0.97)
    if same:
        main_,minor=(a,b) if L[ix[a]]>=L[ix[b]] else (b,a); copy_of[minor]=main_
# mask "other copies" for LOO: exclude a track's twin (any GR pair) when scoring it
twin=collections.defaultdict(set)
for a,b in GR: twin[a].add(b); twin[b].add(a)
def excl(i):
    m=np.ones(len(P),bool); m[i]=False
    for t in twin[P[i]]: m[ix[t]]=False
    return m
def auc(s,y):
    r=rankdata(s); n1=y.sum(); n0=len(y)-n1; return (r[y].sum()-n1*(n1+1)/2)/(n1*n0)
def pct(x): return (rankdata(x)-1)/(len(x)-1)
W=L.copy()
def central_w(F,w,dist='euc'):
    out=np.zeros(len(P))
    for i in range(len(P)):
        m=excl(i); mu=(w[m,None]*F[m]).sum(0)/w[m].sum()
        out[i]=-np.linalg.norm(F[i]-mu) if dist=='euc' else float(F[i]@mu/np.linalg.norm(mu))
    return out
def knn_love(F,k=10,cos=False,valid=None):
    out=np.full(len(P),np.nan)
    for i in range(len(P)):
        if valid is not None and not valid[i]: continue
        m=excl(i)
        if valid is not None: m&=valid
        d=-(F@F[i]) if cos else np.linalg.norm(F-F[i],axis=1)
        idx=np.where(m)[0]; nn=idx[np.argsort(d[idx])[:k]]; out[i]=np.log1p(L[nn]).mean()
    return out
def dens_top(F,top=50,cos=False,valid=None):
    out=np.full(len(P),np.nan); 
    for i in range(len(P)):
        if valid is not None and not valid[i]: continue
        m=excl(i)
        if valid is not None: m&=valid
        idx=np.where(m)[0]; topi=idx[np.argsort(-L[idx])[:top]]
        out[i]=(F[topi]@F[i]).mean() if cos else -np.linalg.norm(F[topi]-F[i],axis=1).mean()
    return out
# unweighted centrality (taste profile without love)
def central_u(F): return central_w(F,np.ones(len(P)))
# islands
e=json.load(open(B+'/ANALIZ_260_dop.json'))['ostrova_k4']; pk=e['papki']; lab=np.full(len(P),-1)
for n,l in e['metki'].items(): lab[ix[pk[n]]]=l
IMENA={0:'О1 тёмная электроника/эмбиент',2:'О2 светлый синти-поп/диско',1:'О3 голос впереди, акустика/оркестр',3:'О4 сакральный хор'}
cent={g:Z[lab==g].mean(0) for g in range(4)}
for i in np.where(lab<0)[0]: lab[i]=min(cent,key=lambda g:np.linalg.norm(Z[i]-cent[g]))
lab_assigned=set(np.where([P[i] not in pk.values() for i in range(len(P))])[0])
def island_love_loo():
    out=np.zeros(len(P))
    for i in range(len(P)):
        m=excl(i)&(lab==lab[i]); out[i]=np.median(np.log1p(L[m]))
    return out
def island_typ():
    out=np.zeros(len(P))
    for i in range(len(P)):
        m=excl(i)&(lab==lab[i]); mu=Z[m].mean(0); sd=Z[m].std(0)+0.3
        out[i]=-np.linalg.norm((Z[i]-mu)/sd)
    return out
res={}
res['b1_Z_центроид_по_любви']=central_w(Z,W)
res['b0_Z_центроид_без_весов']=central_u(Z)
res['b2_Z_kNN10_любовь_соседей']=knn_love(Z)
res['b3_Z_плотность_к_топ50']=dens_top(Z)
res['c1_остров_медиана_любви_LOO']=island_love_loo()
res['c2_типичность_в_острове']=island_typ()
res['b1_CLAP_центроид_по_любви']=np.where(okE,central_w(E,W*okE,'cos'),np.nan)
res['b2_CLAP_kNN10']=knn_love(E,cos=True,valid=okE)
res['b3_CLAP_плотность_топ50']=dens_top(E,cos=True,valid=okE)
res['CLAP_ядро_center']=np.where(okE,E@core,np.nan)
logL=np.log1p(L)
val={}
for k,s in res.items():
    m=~np.isnan(s); rho,p=spearmanr(s[m],logL[m]); val[k]=(int(m.sum()),round(rho,3),round(p,4),round(auc(s[m],BOB[m]),3))
# perm null for AUC sd
rng=np.random.default_rng(0)
null=[auc(rng.permutation(260).astype(float),BOB) for _ in range(2000)]
val['_null_AUC_95'] = (260,None,None,round(float(np.percentile(null,97.5)),3))
# rho null 95% for n=260: ~0.12
# combined
typ = 0.5*pct(res['c2_типичность_в_острове']) + 0.5*pct(res['b1_Z_центроид_по_любви'])
islw = pct(res['c1_остров_медиана_любви_LOO'])
taste_fit = 0.5*typ + 0.5*islw
res['d_вкусовая_близость(без своей любви)']=taste_fit
m=np.ones(260,bool); rho,p=spearmanr(taste_fit,logL); val['d_вкусовая_близость(без своей любви)']=(260,round(rho,3),round(p,4),round(auc(taste_fit,BOB),3))
loveP=pct(L + 0.0001*NPL)
final = 0.6*loveP + 0.4*taste_fit
pickle.dump(dict(P=P,S=S,L=L,BOB=BOB,NPL=NPL,lab=lab,IMENA=IMENA,res=res,val=val,final=final,loveP=loveP,taste_fit=taste_fit,typ=typ,islw=islw,copy_of=copy_of,pairinfo=pairinfo,Z=Z,IM=IM,nmiss=nmiss,lab_assigned=lab_assigned,okE=okE,Tp=Tp),open('res.pkl','wb'))
print('missing feature rows', nmiss, 'CLAP ok', okE.sum(), 'island assigned', len(lab_assigned))
for k,v in val.items(): print(k,v)
for x in pairinfo: print(x[0][:30],x[1][:30],x[2] and round(x[2],3),round(x[3],2),x[4],x[5],x[6],x[7])
print('copy_of',copy_of)
for g in range(4): mm=lab==g; print(IMENA[g],mm.sum(),'love med',round(np.median(L[mm]),3),'bob',BOB[mm].sum(), 'auc island->bob')
print('isl AUC', auc(islw,BOB), 'love AUC (тавтология)',auc(L,BOB))
