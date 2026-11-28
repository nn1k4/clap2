import pickle,numpy as np,csv
from scipy.stats import norm, rankdata
allr=pickle.load(open('rows.pkl','rb'))
rows=[x for x in allr if x['ball_s_kopiyami']!='']; cop=[x for x in allr if x['ball_s_kopiyami']=='']
y=np.log1p(np.array([x['ball_s_kopiyami'] for x in rows])); zy=(y-y.mean())/y.std()
g=lambda p: norm.ppf((rankdata(p)-0.5)/len(p))
zk=g(np.array([x['pct_sosedi'] for x in rows])); zt=g(np.array([x['pct_tipichnost_v_ostrove'] for x in rows]))
f=zy+0.2*zk+0.1*zt
o=np.argsort(-f); out=[]
for r,i in enumerate(o,1):
    x=dict(rows[i]); x['mesto']=r; x['z_lyubov']=round(float(zy[i]),3); x['z_sosedi']=round(float(zk[i]),3); x['z_tipichnost']=round(float(zt[i]),3); x['itog']=round(float(f[i]),3); x['mesto_tolko_po_lyubvi']=int(np.where(np.argsort(-(zy+1e-6*np.arange(len(zy))))==i)[0][0])+1
    out.append(x)
pos={x['papka']:x['mesto'] for x in out}
for c in cop:
    mj=c['kopii'].split('что ')[1]; c=dict(c); c['mesto']='копия → %d'%pos[mj]; c['z_lyubov']=c['z_sosedi']=c['z_tipichnost']=c['mesto_tolko_po_lyubvi']=''; out.append(c)
cols=['mesto','trek','ball_lyubvi','ball_s_kopiyami','pleylistov','best_of_the_best','ostrov','z_lyubov','z_sosedi','z_tipichnost','itog','mesto_tolko_po_lyubvi','pct_lyubov','pct_sosedi','sosedi_po','pct_tipichnost_v_ostrove','kopii','sosedi','papka']
OUT='Вкус Laimis по 260 трекам/ranking_260.csv'
with open(OUT,'w',newline='',encoding='utf-8-sig') as fh:
    w=csv.DictWriter(fh,fieldnames=cols); w.writeheader(); [w.writerow({k:x.get(k,'') for k in cols}) for x in out]
pickle.dump(out,open('out.pkl','wb'))
for x in out[:30]+out[247:]:
    print(x['mesto'],'|',x['trek'][:60],'|',x['ball_s_kopiyami'],x['pleylistov'],x['best_of_the_best'],'|',x['ostrov'][:30],'|',x['z_lyubov'],x['z_sosedi'],x['z_tipichnost'],x['itog'],'L#',x['mesto_tolko_po_lyubvi'],'|',x['sosedi'][:90])
