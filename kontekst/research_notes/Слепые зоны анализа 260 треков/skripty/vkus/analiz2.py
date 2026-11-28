# -*- coding: utf-8 -*-
import pandas as pd, numpy as np, warnings
from scipy.stats import fisher_exact
warnings.filterwarnings('ignore'); pd.set_option('display.width',250); pd.set_option('display.max_columns',40)
d=pd.read_csv('vse_priznaki.csv',encoding='utf-8-sig')
g=pd.read_csv('Вкус Laimis по 260 трекам/features_golos_slova.csv',encoding='utf-8-sig')
d=d.merge(g[['papka','registr','fl_pol_music','fl_pol_next','pol_oba','yazyk_gr','gem_tip']].rename(columns={'gem_tip':'gtip'}),on='papka',how='left')
d['G']=d.gruppa
def tab(c,minshare=0):
    t=pd.crosstab(d[c].astype(object).fillna('—'),d.G); t=t.reindex(columns=['BoB','ruchn','tolko3359']).fillna(0).astype(int)
    p=(t/t.sum()*100).round(0).astype(int)
    out=t.astype(str)+' ('+p.astype(str)+'%)'; out['vsego']=t.sum(1); print('\n##',c); print(out.sort_values('vsego',ascending=False).head(14).to_string())
for c in ['tip_arki','konec_tip','pervyj_sloj','puls_nesyot','puls_vyvod','mode','lad_podtip','fa_dolej_v_takte','voc_registr','pol_oba','yazyk_gr','gtip','sloev_max','sloev_start','provalov_5db','ss_est_bridge','ss_est_outro','ss_src','est_golos','mel_doverie','sverka_doverie','ostrov']:
    tab(c)
d['zh']=d.zhanr1.str.split('---').str[0]; tab('zh'); tab('zhanr1')
# бины
def bins(c,edges,labels=None):
    d['_b']=pd.cut(d[c],edges); tab('_b'); print('   ^',c)
bins('fa_bpm_felt',[0,45,55,65,75,90,200]); bins('fa_bpm_setki',[0,70,90,105,120,135,250]); bins('puls_sila',[0,.2,.4,.6,.8,1.01]); bins('puls_razbros_proc',[-1,2,5,15,100])
bins('ss_vhod_s',[-1,5,10,20,30,45,400]); bins('dlit_s',[0,180,210,240,270,300,1000]); bins('z_ess_dance',[-.1,.3,.6,.85,.95,1.01]); bins('st6_drums_en',[-1,5,15,30,45,100])
bins('ss_dolya_vr_dolgih_1s',[-.1,.05,.1,.2,.35,1]); bins('z_tihij_start_dB',[-80,-10,-6,-3,-1,50]); bins('z_intro_dolya',[-.1,.02,.06,.10,.15,1]); bins('z_razmah_db',[0,2.3,3.2,5,7.4,60])
bins('st6_other_en',[-1,5,10,20,40,100]); bins('uvr_vokal_proc',[-1,5,15,30,50,100]); bins('ss_diap_5_95',[0,7,9,12,15,40]); bins('z_stereo_db',[-60,-12,-8,-5,-3,10]); bins('z_centroid_med',[0,1000,1400,1800,2300,9000])
bins('vhod_drums_s',[-1,5,25,60,500]); bins('aktiven_drums_dolya',[-.1,.3,.6,.9,1.01]); bins('z_hf_proc',[-1,.1,.2,.4,10]); bins('gem_back_dolya',[-.1,0.001,.1,.3,1.01])
print(d.groupby('G')[['ins_'+x for x in ['synthesizer','piano','strings','violin','cello','harp','flute','guitar','acousticguitar','electricguitar','drums','drummachine','bass','keyboard','organ','voice','choir','orchestra','electricpiano','classicalguitar','saxophone','pad','trumpet','accordion','beat','computer','percussion']if 'ins_'+x in d.columns]].agg(['count','median']).T.round(2).to_string())
b=d[d.G=='BoB'].sort_values('mesto')
cols=['papka','tip_arki','konec_tip','z_tihij_start_dB','z_ess_dance','st6_drums_en','st6_other_en','uvr_vokal_proc','fa_bpm_felt','ss_dolya_vr_dolgih_1s','mode','yazyk_gr','pol_oba','voc_registr','pervyj_sloj','zhanr1','ostrov']
print(b[cols].to_string(index=False))
