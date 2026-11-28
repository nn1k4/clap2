import pickle,numpy as np
from scipy.stats import norm, rankdata, spearmanr
rows=[x for x in pickle.load(open('rows.pkl','rb')) if x['ball_s_kopiyami']!='']
y=np.log1p(np.array([x['ball_s_kopiyami'] for x in rows])); zy=(y-y.mean())/y.std()
g=lambda p: norm.ppf((rankdata(p)-0.5)/len(p))   # pct -> normal score
zk=g(np.array([x['pct_sosedi'] for x in rows])); zt=g(np.array([x['pct_tipichnost_v_ostrove'] for x in rows]))
def find(s,pos): return [v for k,v in pos.items() if s in k][0]
for w in [(1,0.2,0.1),(1,0.3,0.1),(1,0.3,0.15),(1,0.5,0.2)]:
  f=w[0]*zy+w[1]*zk+w[2]*zt; o=np.argsort(-f); pos={rows[i]['trek']:r+1 for r,i in enumerate(o)}
  print(w,[rows[i]['trek'][:20] for i in o[:6]], 'Enae',find('Enae',pos),'Torrini',find('Torrini',pos),'Largo',find('Largo',pos),'Church',find('Churchyard',pos),'rho_love',round(spearmanr(f,zy)[0],3))
