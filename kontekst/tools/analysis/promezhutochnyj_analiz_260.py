import json,os,statistics as st,numpy as np
from scipy.stats import mannwhitneyu
B='baza'
sp=json.load(open(B+'SPISOK.json'))[:260]
def j(p):
    try: return json.load(open(p))
    except Exception: return None
rows=[]
for t in sp:
    d=B+t['papka']+'/'; sl=j(d+'sloi.json'); mg=j(d+'manera_golosa.json')
    if not sl or not mg: continue
    r={'papka':t['papka'],'bob':'best_of_the_best' in (t.get('pozicii') or {})}
    D=sl['dlit_s']; r['dlit_min']=D/60
    for s,v in sl['sloi'].items():
        r[f'energiya_{s}']=v['dolya_energii_proc']; r[f'zvuchit_{s}']=v['zvuchit_dolya']
        r[f'vhod_{s}_dolya']=(v['pervyj_vhod_s']/D) if v['pervyj_vhod_s'] is not None else np.nan
    g=sl['golos_itog']; r['golos_zvuchit']=g['zvuchit_dolya']; r['golos_vhod_s']=g['pervyj_vhod_s'] if g['pervyj_vhod_s'] is not None else np.nan
    so=sl['sloev_odnovremenno_1s']; r['sloev_srednee']=np.mean(so); r['sloev_max']=sl['sloev_odnovremenno_max']
    n=len(so); a,b=np.mean(so[:n//3]),np.mean(so[-n//3:]) ; r['sloev_rost_konec_minus_nachalo']=b-a
    # общая громкость по секундам: сумма энергий стемов
    gr=[v.get('gromkost_db_1s') for v in sl['sloi'].values() if v.get('gromkost_db_1s')]
    if gr:
        m=min(len(x) for x in gr); E=10*np.log10(sum(10**(np.array(x[:m])/10) for x in gr)+1e-12)
        E=np.convolve(E,np.ones(5)/5,'same'); k=len(E)
        r['pik_gromkosti_gde']=float(np.argmax(E[2:-2]))/k
        r['tishe_v_nachale_db']=float(np.median(E[k//3:2*k//3])-np.median(E[:k//10] if k>=20 else E[:2]))
        r['konec_vs_seredina_db']=float(np.median(E[-k//10:])-np.median(E[k//3:2*k//3]))
        r['razmah_gromkosti_db']=float(np.percentile(E,95)-np.percentile(E,10))
    for k2 in ('pryamoj_ton_dolya','vibrato_dolya_not','slyshimoe_vibrato_dolya','fraza_s_mediana','fraza_s_max','diapazon_p10_p90_polutonov','vysota_midi_p50','skolzhenij_v_minutu_golosa'):
        r[k2]=mg.get(k2) if mg.get(k2) is not None else np.nan
    gz=mg.get('golos_zvuchit_dolya') or 0
    r['dolgih_not_v_minutu']=mg.get('vyderzhannyh_not',0)/max(gz*D/60,0.1)
    sf=j(d+'songformer.json')
    if sf:
        S=[x for x in sf if x['label'] not in('silence','end')]
        r['chastej']=len(S); r['chastej_v_minutu']=len(S)/(D/60)
        lab=lambda L:sum(x['end']-x['start'] for x in S if x['label'] in L)/D
        r['dolya_pripeva']=lab(('chorus',)); r['dolya_vstupleniya']=lab(('intro',)); r['dolya_koncovki']=lab(('outro',))
        r['est_perehod']=float(any(x['label']=='bridge' for x in S)); r['dolya_proigrysha']=lab(('inst','solo','break','interlude'))
    rz=j(d+'pilot/razdel/razdel.json')
    if rz:
        gv=rz.get('gromkost_db_1s',{}); s1=np.array(gv.get('solist_hor__vocals',[])); s2=np.array(gv.get('solist_hor__instrumental',[]))
        if len(s1) and len(s2):
            m=min(len(s1),len(s2)); s1,s2=s1[:m],s2[:m]; on=(np.maximum(s1,s2)>-50)
            r['solist_gromche_hora_dolya']=float(((s1>s2)&on).sum()/max(on.sum(),1))
    rows.append(r)
keys=sorted({k for r in rows for k in r if k not in('papka','bob')})
res=[]
for k in keys:
    a=np.array([r.get(k,np.nan) for r in rows if r['bob']],float); b=np.array([r.get(k,np.nan) for r in rows if not r['bob']],float)
    a=a[~np.isnan(a)]; b=b[~np.isnan(b)]
    if len(a)<8 or len(b)<8: continue
    gt=(a[:,None]>b[None,:]).mean(); lt=(a[:,None]<b[None,:]).mean(); cd=gt-lt
    p=mannwhitneyu(a,b).pvalue
    res.append((k,len(a),len(b),np.median(a),np.median(b),cd,p))
res.sort(key=lambda x:-abs(x[5]))
print('треков',len(rows),'BoB',sum(r['bob'] for r in rows))
for k,na,nb,ma,mb,cd,p in res: print(f'{k:34s} n={na}/{nb} медиана BoB {ma:8.3f} | остальные {mb:8.3f}  перевес {cd:+.2f}  p={p:.3f}')
json.dump({'rows':rows,'res':res},open('prom.json','w'),default=float,ensure_ascii=False)
