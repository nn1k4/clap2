# -*- coding: utf-8 -*-
import pandas as pd, numpy as np, warnings, json, re
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import roc_auc_score, silhouette_score, adjusted_rand_score
from sklearn.cluster import KMeans, AgglomerativeClustering
from sklearn.tree import DecisionTreeClassifier, export_text
warnings.filterwarnings('ignore'); pd.set_option('display.width',250); rng=np.random.default_rng(0)
d=pd.read_csv('vse_priznaki.csv',encoding='utf-8-sig').reset_index(drop=True)
g=pd.read_csv('Вкус Laimis по 260 трекам/features_golos_slova.csv',encoding='utf-8-sig').set_index('papka').reindex(d.papka).reset_index()
d['neangl_ili_bez_golosa']=((g.yazyk_gr!='английский')).astype(int).values
d['hor']=g.hor_lyubaya.values; d['yazyk']=g.yazyk_gr.fillna('—').values
y=(d.gruppa=='BoB').astype(int).values
def loao(cols,mask=None,C=0.5,ret=False):
    X=d[cols].copy(); X=X.fillna(X.median()); m=np.ones(len(d),bool) if mask is None else mask
    Xv=X.values[m]; yv=y[m]; ar=d.artist.values[m]; pr=np.zeros(len(yv))
    for a in np.unique(ar):
        te=ar==a; mdl=make_pipeline(StandardScaler(),LogisticRegression(C=C,class_weight='balanced',max_iter=500)).fit(Xv[~te],yv[~te]); pr[te]=mdl.predict_proba(Xv[te])[:,1]
    return (roc_auc_score(yv,pr),pr) if ret else roc_auc_score(yv,pr)
def perm(cols,mask=None,n=200):
    global y
    a0=loao(cols,mask); y0=y.copy(); c=0
    # перестановка меток по артистам (сохраняет сгущение)
    arts=d.artist.values; ua=np.unique(arts)
    lab={a:y0[arts==a] for a in ua}
    for i in range(n):
        idx=rng.permutation(len(y0)); y=y0[idx]; 
        if loao(cols,mask)>=a0: c+=1
    y=y0; return a0,(c+1)/(n+1)
S={'A прежнее ядро (тихий старт, дыхание, вход, dance)':['z_tihij_start_dB','z_gromk_diff_med','z_vhod_do_polnoj_s','z_ess_dance'],
   'B только долгие ноты (ss)':['ss_dolya_vr_dolgih_1s','ss_dlit_cv'],
   'C A + долгие ноты':['z_tihij_start_dB','z_gromk_diff_med','z_vhod_do_polnoj_s','z_ess_dance','ss_dolya_vr_dolgih_1s','ss_dlit_cv'],
   'D C + other-стем + не английский':['z_tihij_start_dB','z_gromk_diff_med','z_vhod_do_polnoj_s','z_ess_dance','ss_dolya_vr_dolgih_1s','ss_dlit_cv','st6_other_en','neangl_ili_bez_golosa'],
   'E только язык/состав (не англ., other-стем)':['st6_other_en','neangl_ili_bez_golosa'],
   'F engage+relaxed+dance (Essentia)':['z_ess_engage','z_ess_relaxed','z_ess_dance']}
hand=(d.gruppa!='tolko3359').values
print('### Логистическая регрессия, проверка «без своего артиста» (LOAO), AUC BoB; p по 200 перестановкам меток')
for k,c in S.items():
    a,p=perm(c); a2=loao(c,hand); print(f'{k}: AUC все257={a:.3f} (p={p:.3f}); BoB против ручных-не-BoB (n=144) AUC={a2:.3f}')
# ручные против только3359
y_save=y.copy(); y=(d.gruppa!='tolko3359').astype(int).values
print('ручное(144) против только-3359(113), набор D:',round(loao(S['D']),3),' набор A:',round(loao(S['A']),3)); y=y_save
# корреляции
cc=['z_tihij_start_dB','z_gromk_diff_med','z_ess_dance','ss_dolya_vr_dolgih_1s','ss_dlit_cv','st6_other_en','razmah_tela_db','korr_gromk_vremya','z_ess_engage','st6_drums_en','uvr_vokal_proc']
print('\n### Спирмен между признаками ядра'); print(d[cc].corr(method='spearman').round(2).to_string())
# метки по медиане корпуса (порог не подгонялся под BoB)
M={'тихий старт (ниже медианы корпуса)':d.z_tihij_start_dB<d.z_tihij_start_dB.median(),'дыхание громкости > медианы':d.z_gromk_diff_med>d.z_gromk_diff_med.median(),'dance < медианы':d.z_ess_dance<d.z_ess_dance.median(),
   'долгие ноты > медианы':d.ss_dolya_vr_dolgih_1s>d.ss_dolya_vr_dolgih_1s.median(),'other-стем > медианы':d.st6_other_en>d.st6_other_en.median(),'не английский / без слов':d.neangl_ili_bez_golosa==1,
   'громкость растёт (корр. со временем > медианы)':d.korr_gromk_vremya>d.korr_gromk_vremya.median()}
MM=pd.DataFrame(M).astype(int); d['metok']=MM.sum(1)
print('\n### Число меток ядра (пороги = медианы корпуса) -> доля BoB'); t=pd.crosstab(d.metok,d.gruppa); t['доля BoB %']=(100*t['BoB']/t.sum(1)).round(0); print(t.to_string())
print('по отдельности: доля BoB с меткой / без');
for k in MM: print(f'  {k}: {y[MM[k]==1].sum()}/{(MM[k]==1).sum()} против {y[MM[k]==0].sum()}/{(MM[k]==0).sum()}')
print('BoB с метками<=2:',d[(y==1)&(d.metok<=2)][['papka','metok']].values.tolist())
print('не-BoB с метками>=6:',d[(y==0)&(d.metok>=6)][['papka','gruppa','metok']].values.tolist())
# пары
import itertools
print('\n### пары меток: BoB/всего при обеих'); R=[]
for a,b in itertools.combinations(MM.columns,2):
    m=(MM[a]==1)&(MM[b]==1); n0=(MM[a]==0)&(MM[b]==0); R.append((a,b,y[m].sum(),m.sum(),round(100*y[m].sum()/m.sum()),y[n0].sum(),n0.sum()))
print(pd.DataFrame(R,columns=['a','b','BoB','n','%','BoB_ни_одной','n_ни_одной']).sort_values('%',ascending=False).head(8).to_string(index=False))
tr=DecisionTreeClassifier(max_depth=2,min_samples_leaf=10,class_weight='balanced',random_state=0)
X=d[S['D']+['razmah_tela_db','korr_gromk_vremya','z_ess_engage']].fillna(d.median(numeric_only=True)); tr.fit(X,y); print('\n### дерево глубины 2 (в выборке, для чтения)'); print(export_text(tr,feature_names=list(X.columns)))
# ---- острова среди ручного любимого (144), только измеренный звук
F=['z_ess_dance','st6_drums_en','st6_other_en','uvr_vokal_proc','st6_bass_en','z_ess_acoustic','z_ess_electronic','z_ess_relaxed','razmah_tela_db','z_tihij_start_dB','ss_dolya_vr_dolgih_1s','z_centroid_med','z_ataki_vsego','z_hf_proc','z_ess_happy','z_ess_sad']
H=d[hand].copy(); Xh=StandardScaler().fit_transform(H[F].fillna(H[F].median()))
print('\n### кластеры ручного любимого (n=144), 16 измеренных признаков')
for k in range(2,8):
    km=KMeans(k,n_init=20,random_state=0).fit(Xh); 
    st=[]
    for s in range(20):
        idx=rng.choice(len(Xh),len(Xh),replace=True); k2=KMeans(k,n_init=5,random_state=s).fit(Xh[idx]); st.append(adjusted_rand_score(km.labels_,k2.predict(Xh)))
    print(k,'силуэт',round(silhouette_score(Xh,km.labels_),3),'устойчивость ARI (бутстреп)',round(np.mean(st),2))
K=5; km=KMeans(K,n_init=50,random_state=0).fit(Xh); H['kl']=km.labels_
dist=np.linalg.norm(Xh-km.cluster_centers_[km.labels_],axis=1); H['dist']=dist
T=json.load(open('teksty.json'))
show=F+['fa_bpm_felt','fa_bpm_setki','dlit_s','z_gromk_diff_med','korr_gromk_vremya','ss_fraza_s_med','ss_p_shag','ss_diap_5_95','z_garm_temp','st6_vocals_zv','ss_vhod_s','puls_sila']
print(H.groupby('kl')[show].median().round(2).T.to_string())
for k in range(K):
    h=H[H.kl==k]; print(f'\n--- кластер {k}: n={len(h)}, BoB={int((h.gruppa=="BoB").sum())}, артистов={h.artist.nunique()}; мажор {int((h["mode"]=="major").sum())}/{len(h)}; арки: {h.tip_arki.value_counts().to_dict()}; конец: {h.konec_tip.value_counts().to_dict()}; язык: {h.yazyk.value_counts().head(5).to_dict()}; хор(любая модель): {int(h.hor.sum())}; пульс несёт: {h.puls_nesyot.value_counts().to_dict()}')
    print('   жанры:',h.zhanr1.value_counts().head(5).to_dict())
    print('   BoB:',', '.join(h[h.gruppa=='BoB'].papka)); print('   ближе всего к центру:',', '.join(h.sort_values('dist').papka.head(8)))
H[['papka','gruppa','kl','dist']].to_csv('ostrova_ruchnoe_k5.csv',index=False,encoding='utf-8-sig')
d[['papka','gruppa','artist','metok']+list(S['D'])+['tip_arki','konec_tip','korr_gromk_vremya']].to_csv('metki_yadra.csv',index=False,encoding='utf-8-sig')
