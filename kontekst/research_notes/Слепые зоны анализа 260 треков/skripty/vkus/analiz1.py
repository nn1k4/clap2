# -*- coding: utf-8 -*-
import pandas as pd, numpy as np, warnings
from scipy.stats import mannwhitneyu
warnings.filterwarnings('ignore')
N='Вкус Laimis по 260 трекам/'
d=pd.read_csv('features_new.csv',encoding='utf-8-sig')
z=pd.read_csv(N+'features_zvuk.csv',encoding='utf-8-sig'); g=pd.read_csv(N+'features_golos_slova.csv',encoding='utf-8-sig')
zc=[c for c in z.columns if c not in d.columns and z[c].dtype!=object and c not in('poz','rank','ball_pleylistov','pleylistov','bob','bob_poz')]
gc=[c for c in g.columns if c not in d.columns and c not in zc and g[c].dtype!=object and c not in('poz','rank_bibl','ball_pleylistov','pleylistov','v_best_of_best')]
d=d.merge(z[['papka']+zc].add_prefix('z_').rename(columns={'z_papka':'papka'}),on='papka',how='left').merge(g[['papka']+gc].add_prefix('g_').rename(columns={'g_papka':'papka'}),on='papka',how='left')
d=d[d.gruppa!='dubl'].copy()
d.to_csv('vse_priznaki.csv',index=False,encoding='utf-8-sig')
num=[c for c in d.columns if d[c].dtype!=object and c not in('mesto','bob','lyubov_ruchnaya')]
def cmp(a,b,c,minn=12):
    x=a[c].dropna();y=b[c].dropna()
    if len(x)<minn or len(y)<minn or pd.concat([x,y]).nunique()<3: return None
    u,p=mannwhitneyu(x,y,alternative='two-sided'); return dict(pr=c,nA=len(x),nB=len(y),medA=x.median(),medB=y.median(),auc=u/len(x)/len(y),p=p)
def art(df):  # один артист = одна точка (медиана)
    return df.groupby('artist')[num].median()
def run(name,A,B):
    R=[r for r in (cmp(A,B,c) for c in num) if r]
    R=pd.DataFrame(R); 
    o=np.argsort(R.p.values); m=len(R); q=np.empty(m); pv=R.p.values[o]*m/(np.arange(m)+1); pv=np.minimum.accumulate(pv[::-1])[::-1]; q[o]=np.minimum(pv,1); R['q']=q
    Aa,Ba=art(A),art(B); 
    R['auc_art']=[ (lambda r: r['auc'] if r else np.nan)(cmp(Aa,Ba,c,8)) for c in R.pr]
    R['p_art']=[ (lambda r: r['p'] if r else np.nan)(cmp(Aa,Ba,c,8)) for c in R.pr]
    R=R.sort_values('p'); R.to_csv('cmp_'+name+'.csv',index=False,encoding='utf-8-sig')
    print('=====',name,len(A),len(B),'tests',m,'q<0.1:',(R.q<0.1).sum()); print(R.head(60).round(3).to_string(index=False))
bob=d[d.gruppa=='BoB'];ru=d[d.gruppa=='ruchn'];lo=d[d.gruppa=='tolko3359']
run('BoB_vs_ost',bob,d[d.gruppa!='BoB'])
run('BoB_vs_ruchn',bob,ru)
run('ruchn_vs_3359',pd.concat([bob,ru]),lo)
