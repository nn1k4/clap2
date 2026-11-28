import pickle,json,re,numpy as np
from scipy.stats import spearmanr, rankdata
exec(open('rank.py').read().split('res={}')[0])
def artist(n):
    n=n.replace('_-_',' - ').replace('_',' ').lower()
    a=re.split(r'\s[-–]\s|-', n)[0].strip()
    return a.split(',')[0].split(' feat')[0].split('&')[0].strip()
A=[artist(Sd[k]['nazvanie']) for k in P]
def knn_love_na(F,k=10,cos=False,valid=None,noart=True):
    out=np.full(len(P),np.nan)
    for i in range(len(P)):
        if valid is not None and not valid[i]: continue
        m=excl(i)
        if noart: m&=np.array([a!=A[i] for a in A])
        if valid is not None: m&=valid
        d=-(F@F[i]) if cos else np.linalg.norm(F-F[i],axis=1)
        idx=np.where(m)[0]; nn=idx[np.argsort(d[idx])[:k]]; out[i]=np.log1p(L[nn]).mean()
    return out
logL=np.log1p(L)
for nm,F,cos,v in [('Z',Z,False,None),('CLAP',E,True,okE)]:
  for k in (5,10,20):
    for na in (False,True):
      s=knn_love_na(F,k,cos,v,na); m=~np.isnan(s); r=spearmanr(s[m],logL[m])[0]
      print(nm,k,'без_артиста' if na else 'с_артистом',round(r,3),round(auc(s[m],BOB[m]),3))
import collections; c=collections.Counter(A); print(c.most_common(15))
# perm null for spearman of kNN CLAP k10 noart: shuffle love labels
rng=np.random.default_rng(1); s0=knn_love_na(E,10,True,okE,True); m=~np.isnan(s0)
