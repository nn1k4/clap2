import csv,re,numpy as np,pickle,collections
from scipy.stats import spearmanr, rankdata, norm
exec(open('knn2.py').read().split('logL=np.log1p(L)')[0])
ND='Вкус Laimis по 260 трекам/'
# --- проверка формулы старого балла
LEN={'best_of_the_best':34,'best':97,'all_time_top':120,'p3359':417,'recently_liked':38}
sc=lambda pl,pos: 1-(pos-1)/LEN[pl]
rec=np.array([sum(sc(k,v) for k,v in Sd[p]['pozicii'].items()) for p in P])
print('old ball reconstruct: max abs err', np.abs(rec-L).max(), 'spearman', spearmanr(rec,L)[0])
WPL={'best_of_the_best':1.5,'best':1.0,'all_time_top':1.0,'recently_liked':0.5}
def love2(pz):
    return sum(WPL[k]*sc(k,v) for k,v in pz.items() if k in WPL) + (0.25 if 'p3359' in pz else 0)
L2=np.array([love2(Sd[p]['pozicii']) for p in P])
ONLY=np.array([list(Sd[p]['pozicii'])==['p3359'] for p in P])
MAN=~ONLY
print('only3359',ONLY.sum(),'old ball of only3359: median',np.median(L[ONLY]),'max',L[ONLY].max())
print('rho old vs new love',spearmanr(L,L2)[0])
# merge copies
SAME={'0051_luciano_pavarotti_il_canto':'0571_romano_musumarra_il_canto','0002_libera_stay_with_me':'0006_robert_prizeman_stay_with_me',
      '2780_orchestral_manoeuvres_in_the_dark_enola_gay':'1961_orchestral_manoeuvres_in_the_dark_enola_gay_remastered_2003'}
def merge(v):
    v=v.copy()
    for mn,mj in SAME.items(): v[ix[mj]]=max(v[ix[mj]],0)+v[ix[mn]] - (0.25 if (('p3359' in Sd[mn]['pozicii']) and ('p3359' in Sd[mj]['pozicii'])) else 0)
    return v
L2m=merge(L2); BOBm=BOB.copy(); ONLYm=ONLY.copy()
for mn,mj in SAME.items(): BOBm[ix[mj]]|=BOB[ix[mn]]; ONLYm[ix[mj]]&=ONLY[ix[mn]]
keep=np.array([k not in SAME for k in P])
# --- kNN соседей по новой любви
def knn(F,Lv,k=10,cos=False,valid=None):
    out=np.full(len(P),np.nan)
    for i in range(len(P)):
        if valid is not None and not valid[i]: continue
        m=excl(i)&np.array([a!=A[i] for a in A])
        if valid is not None: m&=valid
        d=-(F@F[i]) if cos else np.linalg.norm(F-F[i],axis=1)
        idx=np.where(m)[0]; nn=idx[np.argsort(d[idx])[:k]]; out[i]=np.log1p(Lv[nn]).mean()
    return out
kc_old=knn(E,L,10,True,okE); kc=knn(E,L2,10,True,okE); kz=knn(Z,L2,10,False,None)
def rep(name,s,target,y,mask=None):
    m=~np.isnan(s)
    if mask is not None: m&=mask
    return f'{name}: n={m.sum()} rho={spearmanr(s[m],target[m])[0]:.3f} p={spearmanr(s[m],target[m])[1]:.4f} AUC_BoB={auc(s[m],y[m]):.3f}'
logL2=np.log1p(L2)
print(rep('CLAP kNN (старая любовь соседей) vs старая любовь',kc_old,np.log1p(L),BOB))
print(rep('CLAP kNN (новая любовь соседей) vs новая любовь',kc,logL2,BOB))
print(rep('  то же только среди ручных (без только-3359)',kc,logL2,BOB,MAN))
print(rep('признаки kNN (новая)',kz,logL2,BOB))
print('CLAP kNN AUC: ручной плейлист vs только 3359 =', round(auc(kc[okE],MAN[okE]),3))
# --- звуковая/голосовая «похожесть на BoB» с перекрёстной проверкой
zr={r['papka']:r for r in csv.DictReader(open(ND+'features_zvuk.csv',encoding='utf-8-sig'))}
gr={r['papka']:r for r in csv.DictReader(open(ND+'features_golos_slova.csv',encoding='utf-8-sig'))}
def num(x):
    try: return float(x)
    except: return np.nan
def tagf(r,t): return float(t in (r.get('slushat_oba','')+'|'+r.get('top_deskriptory','')))
FEAT=['gromk_diff_med','vhod_do_polnoj_s','rost_dB','ess_dance','ess_relaxed','chant','latyn','solemn','cinematic','intimate']
Xb=[]
for p in P:
    z=zr[p]; g=gr[p]
    Xb.append([num(z['gromk_diff_med']),num(z['vhod_do_polnoj_s']),num(z['rost_dB']),num(z['ess_dance']),num(z['ess_relaxed']),
               min(num(g['pod_песнопение/шант']),1) if g['pod_песнопение/шант']!='' else 0, num(g['latyn']) if g['latyn']!='' else 0,
               tagf(g,'solemn'),tagf(g,'cinematic'),tagf(g,'intimate')])
Xb=np.array(Xb); Xb=np.where(np.isnan(Xb),np.nanmedian(Xb,0),Xb); Xbz=(Xb-Xb.mean(0))/(Xb.std(0)+1e-9)
for j,f in enumerate(FEAT): print('  AUC BoB',f,round(auc(Xbz[:,j],BOB),3))
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold
cvs=[]; oof_all=np.zeros(len(P))
for rep_ in range(20):
    oof=np.zeros(len(P))
    for tr,te in StratifiedKFold(5,shuffle=True,random_state=rep_).split(Xbz,BOB):
        m=LogisticRegression(C=0.3,max_iter=1000).fit(Xbz[tr],BOB[tr]); oof[te]=m.decision_function(Xbz[te])
    cvs.append(auc(oof,BOB)); oof_all+=oof/20
print('BoB-похожесть CV AUC: mean %.3f, p10 %.3f, p90 %.3f'%(np.mean(cvs),np.percentile(cvs,10),np.percentile(cvs,90)))
mfull=LogisticRegression(C=0.3,max_iter=1000).fit(Xbz,BOB); print('коэф', dict(zip(FEAT,np.round(mfull.coef_[0],2))))
nb=~BOB
print('BoB-похожесть (oof) среди не-BoB: ручной плейлист vs только 3359 AUC=%.3f; rho с новой любовью=%.3f'%(auc(oof_all[nb],MAN[nb]),spearmanr(oof_all[nb],logL2[nb])[0]))
print('CLAP kNN среди не-BoB: ручной vs только 3359 AUC=%.3f'%auc(kc[nb&okE],MAN[nb&okE]))
# --- итог v2
idx=np.where(keep)[0]
g_=lambda v: norm.ppf((rankdata(v)-0.5)/len(v))
y2=np.log1p(L2m[idx]); zy=(y2-y2.mean())/y2.std()
kk=np.where(np.isnan(kc),np.nan,kc)[idx]; kzz=kz[idx]; m=~np.isnan(kk)
zk=np.zeros(len(idx)); zk[m]=g_(kk[m]); zk[~m]=g_(kzz)[~m]
zb=g_(oof_all[idx])
# island typicality as before
def island_typ():
    out=np.zeros(len(P))
    for i in range(len(P)):
        mm=excl(i)&(lab==lab[i]); mu=Z[mm].mean(0); sd=Z[mm].std(0)+0.3; out[i]=-np.linalg.norm((Z[i]-mu)/sd)
    return out
zt=g_(island_typ()[idx])
fin=zy+0.2*zk+0.2*zb+0.1*zt
o=np.argsort(-fin)
# artists
def nice(k): return Sd[k]['nazvanie'].replace('_-_',' – ').replace('_',' ')
art=[zr[P[i]]['artist'] or A[i] for i in idx]
v1={}
for r in csv.DictReader(open(ND+'ranking_260_v1.csv',encoding='utf-8-sig')): v1[r['papka']]=r['mesto']
cnt=collections.Counter(); rows=[]
lp_rank={i:r+1 for r,i in enumerate(np.argsort(-(zy+1e-6*np.arange(len(zy)))))}
def plz(p): return ','.join(f'{k}:{v}' for k,v in Sd[p]['pozicii'].items())
for r,j in enumerate(o,1):
    i=idx[j]; p=P[i]; a=art[j]; cnt[a]+=1
    rows.append(dict(mesto=r,trek=nice(p),artist=a,artist_n_v_spiske=cnt[a],lyubov_ruchnaya=round(float(L2m[i]),4),ball_pleylistov_staryj=round(float(L[i]),4),
        doverie_lyubvi='низкое: только 3359 (позиция = дата добавления)' if ONLYm[i] else 'ручные плейлисты',pozicii=plz(p),best_of_the_best=int(BOBm[i]),
        ostrov=IMENA[lab[i]]+(' (назначен)' if i in lab_assigned else ''),z_lyubov=round(float(zy[j]),3),z_sosedi=round(float(zk[j]),3),
        sosedi_po='CLAP' if okE[i] else 'признаки',z_pohozhest_na_BoB=round(float(zb[j]),3),z_tipichnost=round(float(zt[j]),3),itog=round(float(fin[j]),3),
        mesto_tolko_po_lyubvi=lp_rank[j],mesto_v1=v1.get(p,''),papka=p))
pos={x['papka']:x['mesto'] for x in rows}
for mn,mj in SAME.items():
    rows.append(dict(mesto='копия → %d'%pos[mj],trek=nice(mn),artist='',pozicii=plz(mn),best_of_the_best=int(BOB[ix[mn]]),ball_pleylistov_staryj=round(float(L[ix[mn]]),4),papka=mn,doverie_lyubvi='та же запись, что '+mj))
cols=list(rows[0])
with open(ND+'ranking_260.csv','w',newline='',encoding='utf-8-sig') as fh:
    w=csv.DictWriter(fh,fieldnames=cols); w.writeheader(); [w.writerow({k:x.get(k,'') for k in cols}) for x in rows]
pickle.dump(rows,open('rows_v2.pkl','wb'))
print('rho itog vs любовь',spearmanr(fin,zy)[0])
for x in rows[:30]: print(x['mesto'],x['mesto_v1'],'|',x['trek'][:45],'|',x['artist'],x['artist_n_v_spiske'],'|',x['lyubov_ruchnaya'],x['pozicii'],'|',x['ostrov'][:2],x['z_lyubov'],x['z_sosedi'],x['z_pohozhest_na_BoB'],x['z_tipichnost'],x['itog'])
print('...')
for x in rows[247:257]: print(x['mesto'],x['mesto_v1'],'|',x['trek'][:45],'|',x['lyubov_ruchnaya'],x['pozicii'],x['ostrov'][:2],x['itog'])
t30=set(x['papka'] for x in rows[:30]); t30v1=set(k for k,v in v1.items() if v.isdigit() and int(v)<=30); print('top30 overlap v1',len(t30&t30v1))
print('ушли из топ-30:',[k for k in t30v1-t30]); print('пришли:',[k for k in t30-t30v1])
print('artists top30',collections.Counter(x['artist'] for x in rows[:30]).most_common(6))
print('only3359 best place', min(x['mesto'] for x in rows[:257] if x['doverie_lyubvi'].startswith('низк')), 'count only3359 in top100', sum(1 for x in rows[:100] if x['doverie_lyubvi'].startswith('низк')))
