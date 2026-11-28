import pickle,json,re,csv,os,numpy as np
from scipy.stats import spearmanr, rankdata
exec(open('knn2.py').read().split('logL=np.log1p(L)')[0])
logL=np.log1p(L)
SAME={'0051_luciano_pavarotti_il_canto':'0571_romano_musumarra_il_canto','0002_libera_stay_with_me':'0006_robert_prizeman_stay_with_me',
      '2780_orchestral_manoeuvres_in_the_dark_enola_gay':'1961_orchestral_manoeuvres_in_the_dark_enola_gay_remastered_2003'}
Lm=L.copy()
for mn,mj in SAME.items(): Lm[ix[mj]]+=L[ix[mn]]
keep=np.array([k not in SAME for k in P])
BOBm=BOB.copy()
for mn,mj in SAME.items(): BOBm[ix[mj]]|=BOB[ix[mn]]
kc=knn_love_na(E,10,True,okE,True); kz=knn_love_na(Z,10,False,None,True)
# island typicality
lab_=lab
def island_typ():
    out=np.zeros(len(P))
    for i in range(len(P)):
        m=excl(i)&(lab==lab[i]); mu=Z[m].mean(0); sd=Z[m].std(0)+0.3
        out[i]=-np.linalg.norm((Z[i]-mu)/sd)
    return out
ty=island_typ()
glob_c=np.zeros(len(P))
for i in range(len(P)):
    m=excl(i); mu=(L[m,None]*Z[m]).sum(0)/L[m].sum(); glob_c[i]=-np.linalg.norm(Z[i]-mu)
idx=np.where(keep)[0]; n=len(idx)
def pc(x): return (rankdata(x)-1)/(len(x)-1)
lp=pc(Lm[idx]+1e-4*NPL[idx])
kcz=np.where(np.isnan(kc),np.nan,kc)
pk_c=np.full(n,np.nan); m=~np.isnan(kc[idx]); pk_c[m]=pc(kc[idx][m]); pk_z=pc(kz[idx]); pk=np.where(np.isnan(pk_c),pk_z,pk_c)
pt=pc(ty[idx])
fin=0.60*lp+0.25*pk+0.15*pt
order=idx[np.argsort(-fin)]; fin_of={i:f for i,f in zip(idx,fin)}; lp_of=dict(zip(idx,lp)); pk_of=dict(zip(idx,pk)); pt_of=dict(zip(idx,pt))
# variants for robustness
def top_overlap(a,b,N=30): return len(set(idx[np.argsort(-a)][:N])&set(idx[np.argsort(-b)][:N]))
var={'только любовь':lp,'0.5/0.3/0.2':0.5*lp+0.3*pk+0.2*pt,'0.7/0.2/0.1':0.7*lp+0.2*pk+0.1*pt,'0.6/0.4/0 (без типичности)':0.6*lp+0.4*pk}
print('robust: spearman with final, top30 overlap, top1')
for k,v in var.items(): print(k, round(spearmanr(v,fin)[0],3), top_overlap(v,fin), P[idx[np.argmax(v)]])
print('validation within kept (merged love): kNN CLAP rho', spearmanr(kc[idx][m],np.log1p(Lm[idx][m])))
print('island typ rho',spearmanr(ty[idx],np.log1p(Lm[idx])),'auc',auc(ty[idx],BOBm[idx]),'glob_c auc',auc(glob_c[idx],BOBm[idx]))
print('bob in CLAP ok', (BOB&okE).sum())
# neighbours for reasons
Am=np.array(A)
def nbrs(i,k=3):
    mm=excl(i)&(Am!=A[i])&keep
    if okE[i]: mm&=okE; d=-(E@E[i])
    else: d=np.linalg.norm(Z-Z[i],axis=1)
    j=np.where(mm)[0]; return [P[x] for x in j[np.argsort(d[j])[:k]]]
def nice(k): return Sd[k]['nazvanie'].replace('_-_',' – ').replace('_',' ')
OUT='Вкус Laimis по 260 трекам'; os.makedirs(OUT,exist_ok=True)
rows=[]
for r,i in enumerate(order,1):
    k=P[i]; s=Sd[k]
    rows.append(dict(mesto=r,papka=k,trek=nice(k),ball_lyubvi=round(float(L[i]),4),ball_s_kopiyami=round(float(Lm[i]),4),pleylistov=s['pleylistov'],
      best_of_the_best=int(BOBm[i]),ostrov=IMENA[lab[i]]+(' (назначен по близости)' if i in lab_assigned else ''),
      pct_lyubov=round(float(lp_of[i]),3),pct_sosedi=round(float(pk_of[i]),3),sosedi_po='CLAP' if okE[i] else 'признаки',pct_tipichnost_v_ostrove=round(float(pt_of[i]),3),
      itog=round(float(fin_of[i]),4),kopii=';'.join(mn for mn,mj in SAME.items() if mj==k),
      sosedi=' | '.join(nice(x) for x in nbrs(i))))
for mn,mj in SAME.items():
    i=ix[mn]; rows.append(dict(mesto='копия → '+str(next(r['mesto'] for r in rows if r['papka']==mj)),papka=mn,trek=nice(mn),ball_lyubvi=round(float(L[i]),4),ball_s_kopiyami='',pleylistov=Sd[mn]['pleylistov'],best_of_the_best=int(BOB[i]),ostrov=IMENA[lab[i]],pct_lyubov='',pct_sosedi='',sosedi_po='',pct_tipichnost_v_ostrove='',itog='',kopii='та же запись, что '+mj,sosedi=''))
with open(OUT+'/ranking_260.csv','w',newline='',encoding='utf-8-sig') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
pickle.dump(rows,open('rows.pkl','wb'))
for r in rows[:30]+rows[247:257]: print(r['mesto'],r['trek'][:55],r['ball_s_kopiyami'],r['pleylistov'],r['best_of_the_best'],r['ostrov'][:3],r['pct_lyubov'],r['pct_sosedi'],r['pct_tipichnost_v_ostrove'],r['itog'],'||',r['sosedi'][:110])
print(len(rows))
