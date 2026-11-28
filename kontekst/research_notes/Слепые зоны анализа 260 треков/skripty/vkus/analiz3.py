# -*- coding: utf-8 -*-
import pandas as pd, numpy as np, warnings
from scipy.stats import mannwhitneyu, fisher_exact, spearmanr
warnings.filterwarnings('ignore'); pd.set_option('display.width',250)
d=pd.read_csv('vse_priznaki.csv',encoding='utf-8-sig')
G={'BoB':d[d.gruppa=='BoB'],'ruchn':d[d.gruppa=='ruchn'],'3359':d[d.gruppa=='tolko3359'],'vse':d}
tr=d[d.mel_doverie.isin(['высокое','среднее'])]
print('доверие нот высокое/среднее:',len(tr),'из них BoB',(tr.gruppa=='BoB').sum())
def row(c,sub=None):
    out=[c]
    for k,g in G.items():
        x=(g if sub is None else g[g.papka.isin(sub.papka)])[c].dropna()
        out.append(f'{x.median():.3g} [{x.quantile(.25):.3g}–{x.quantile(.75):.3g}] n={len(x)}')
    return out
def block(title,cols,sub=None):
    print('\n###',title); print(pd.DataFrame([row(c,sub) for c in cols if c in d.columns],columns=['признак']+list(G)).to_string(index=False))
base=['n','p_unison','p_shag','p_terc','p_skach5','p_skach7','iv_abs_sr','p_vverh','asim_vverh_krupnee','skachok_vverh_potom_shag_vniz','skachok_vniz_potom_shag_vverh','diap_5_95','mediana_midi','tessitura_poz','dlit_noty_med','dolya_vr_dolgih_1s','dolya_vr_dolgih_2s','samaya_dolgaya_s','dlit_cv','not_v_s_zvuch','dolya_vr_glavnoj_noty','st_1','st_5','st_3','st_2','st_4','st_6','st_7','vhod_s','vhod_dolya','pauz_dolya','zvuchit_melodiya_dolya','fraz','fraza_s_med','fraza_s_p90','fraza_not_med','pauza_s_med','pauza_max_s','pauza_max_poz','pauz_dlinnyh_4s','kontur_arka','kontur_spusk','kontur_podem','kontur_ploskaya','kontur_chasha','kontur_volna','fraza_pik_poz','fraza_konec_nizhe','fraza_poslednyaya_dolgaya','fraza_diap_med','pik_registra_poz','verhnie_noty_centr_poz','samaya_vys_nota_poz','registr_konec_minus_nachalo','plotn_not_konec_k_nachalu','motiv4_povtor3','motiv4_top_pokrytie','motiv4_unik']
block('МЕЛОДИЯ SheetSage2, все',['ss_'+c for c in base])
block('МЕЛОДИЯ SheetSage2, только доверие высокое/среднее',['ss_'+c for c in base],tr)
block('МЕЛОДИЯ crepe (независимый свидетель)',['cr_'+c for c in base])
block('МЕЛОДИЯ MuScriptor vokal',['mu_'+c for c in base])
block('МЕЛОДИЯ подтверждённые партитуры',['pr_'+c for c in base if not c.startswith(('vhod','pauz','zvuch','fraz','pik','verh','samaya_vys','registr_k','plotn','dlit','dolya_vr_d','samaya_d','not_v'))])
for w in ['ss','cr','mu','pr']:
    for c in ['opora_stupen','final_stupen']:
        if w+'_'+c in d.columns:
            print('\n',w,c); print(pd.crosstab(d[w+'_'+c],d.gruppa).T.to_string())
block('РИТМ/ПУЛЬС',['fa_bpm_setki','fa_bpm_felt','puls_v_min','puls_period_s','puls_sila','puls_razbros_proc','puls_kontrast_niza','puls_kontrast_niz','puls_kontrast_ser','puls_kontrast_verh','puls_korr_niz_verh','puls_korr_niz_ser','puls_korr_ser_verh','fa_metr_neodnorodnost','fa_dzhitter_proc','z_udarn_dolya','st6_drums_en','st6_drums_zv','z_ataki_drums_v_min','z_ataki_other_v_min','z_ataki_bass_v_min','z_ataki_vsego','z_ataki_garm','z_ess_dance'])
block('ГОЛОС',['uvr_vokal_proc','st6_vocals_zv','fa_golos_dolya','pk_vokala_proc','pk_razdelimost','pk_perekl_min','pk_hod_s','voc_vibrato_Gc','voc_vibrato_glubina','voc_vibrato_dolya_not','voc_polifoniya','voc_f0_mediana_Gc','voc_ambitus','z_ps_2plus','z_ps_3plus','gem_vhod_s','gem_back_dolya','gem_smen_lead_back_v_min','gem_shag_strok_med_s','gem_pauza_max_s','gem_pauza_max_poz','gem_pauz_15s','gem_slov_v_stroke_med','gem_stroki_tret3_k_tret1','g_slov_v_min_golosa','g_nelex_strok_dolya','g_povt_strok_dolya','g_unik_slov_dolya'])
block('ТКАНЬ/ДВИЖЕНИЕ/ФОРМА',['st6_other_en','st6_bass_en','st6_piano_en','st6_guitar_en','st6_piano_zv','st6_guitar_zv','z_plotnost','z_zvuchit_proc','razmah_tela_db','tret1_db','tret3_db','tret3_minus_tret1','korr_gromk_vremya','hvost_db','koda_minus_pik_db','max_skachok_vverh_db','max_skachok_vverh_poz','korr_yark_vremya','korr_yark_gromk','yark_konec_k_nachalu','korr_ataki_vremya','ataki_konec_k_nachalu','ataki_garm_cv','z_pik_gromk','z_kulminaciya','z_voln_3db','z_smen_tkani','ss_razdelov','ss_intro_s','ss_pervyj_pripev_dolya','ss_pripev_dolya_vremeni','z_intro_allin1_s','dlit_s'])
block('ЗВУК/ГАРМОНИЯ',['z_centroid_med','z_centroid_cv','z_hf_proc','z_stereo_db','z_crest_db','z_dyn_db','z_gromkost_db','z_niz_lt150','z_dissonans','z_garm_temp','z_akkordov_raznyh','z_lad_uver','fa_stroj_Gc','lg_tema','lg_povtor_bukv','lg_povtor_formy','lg_smen_centra'])
m=pd.read_csv('Вкус Laimis по 260 трекам/features_melodiya.csv',encoding='utf-8-sig')
d2=d.merge(m[['papka','akk_smen_v_min','dolya_toniki','pedal_bas_max_s','dlinnejshij_akkord_s','dolya_mazhornyh_akk','drone','akkordov_slovar','lift_m2M_oba','forma_kvarta_vverh_shagi_vniz','povtor_motivov','fraza_s','fraza_pik_poziciya','dolya_rasshirennyh','bas_na_tonike']],on='papka')
print('\n### гармония из features_melodiya по группам (медианы)'); print(d2.groupby('gruppa')[['akk_smen_v_min','dolya_toniki','pedal_bas_max_s','dlinnejshij_akkord_s','dolya_mazhornyh_akk','drone','akkordov_slovar','lift_m2M_oba','forma_kvarta_vverh_shagi_vniz','povtor_motivov','fraza_s','fraza_pik_poziciya','dolya_rasshirennyh','bas_na_tonike']].agg(['median','mean']).round(2).T.to_string())
def fx(name,mask,base=None):
    dd=d2 if base is None else d2[base]
    mm=mask[dd.index]; b=dd.gruppa=='BoB'
    a,b_,c,e=(mm&b).sum(),(~mm&b).sum(),(mm&~b).sum(),(~mm&~b).sum()
    o,p=fisher_exact([[a,b_],[c,e]]); print(f'{name}: BoB {a}/{a+b_} ({100*a/max(1,a+b_):.0f}%) vs ост {c}/{c+e} ({100*c/max(1,c+e):.0f}%) OR={o:.2f} p={p:.4f}; доля BoB среди имеющих признак {a}/{a+c}')
print('\n### проверки утверждений (точный Фишер, BoB против остальных 227)')
fx('мажор',d2['mode']=='major'); 
arts=d2.drop_duplicates('artist'); fx('мажор, 1 трек/артист',d2['mode']=='major',d2.index.isin(arts.index))
fx('мажор без Černocká',d2['mode']=='major',~d2.artist.str.contains('ernock'))
fx('доля мажорных аккордов>0.6',d2.dolya_mazhornyh_akk>0.6)
fx('drone',d2.drone==1); fx('lift m->M (оба)',d2.lift_m2M_oba==1)
fx('длина 200-260 с',(d2.dlit_s>=200)&(d2.dlit_s<=260)); fx('длина <210',d2.dlit_s<210); fx('длина >300',d2.dlit_s>300)
fx('интро 6-10%',(d2.z_intro_dolya>0.06)&(d2.z_intro_dolya<=0.10)); fx('размах 2.3-3.2 дБ',(d2.z_razmah_db>2.3)&(d2.z_razmah_db<=3.2)); fx('размах <2.3',d2.z_razmah_db<=2.3); fx('размах>7.4',d2.z_razmah_db>7.4)
fx('конец полный (без затухания)',d2.konec_tip=='polnyj_do_konca'); fx('арка/нарастание/мягкий рост',d2.tip_arki.isin(['arka','narastanie','myagkij_rost'])); fx('ровная',d2.tip_arki=='rovnaya')
fx('долгих нот >=35% времени (ss)',d2.ss_dolya_vr_dolgih_1s>=0.35); fx('долгих нот >=20% (ss)',d2.ss_dolya_vr_dolgih_1s>=0.2); fx('долгих нот >=20% (crepe)',d2.cr_dolya_vr_dolgih_1s>=0.2,d2.cr_dolya_vr_dolgih_1s.notna())
fx('dance>0.95',d2.z_ess_dance>0.95); fx('dance<0.3',d2.z_ess_dance<0.3); fx('drums<5% энергии',d2.st6_drums_en<5); fx('drums>45%',d2.st6_drums_en>45); fx('other>=10%',d2.st6_other_en>=10); fx('bass>30%',d2.st6_bass_en>30)
fx('вокал UVR>=30%',d2.uvr_vokal_proc>=30); fx('HF>0.4',d2.z_hf_proc>0.4); fx('пульс несёт низ',d2.puls_nesyot=='niz'); fx('пульс несёт верх',d2.puls_nesyot=='verh'); fx('сила пульса<0.4',d2.puls_sila<0.4)
fx('felt 65-90',(d2.fa_bpm_felt>65)&(d2.fa_bpm_felt<=90)); fx('сетка 90-105',(d2.fa_bpm_setki>90)&(d2.fa_bpm_setki<=105)); fx('сетка 105-120',(d2.fa_bpm_setki>105)&(d2.fa_bpm_setki<=120))
fx('язык английский',d2.g_latyn.notna()&False) if False else None
g=pd.read_csv('Вкус Laimis по 260 трекам/features_golos_slova.csv',encoding='utf-8-sig').set_index('papka').reindex(d2.papka).reset_index(); g.index=d2.index
hv=g.yazyk_gr.notna()
fx('английский среди голосовых',g.yazyk_gr=='английский',hv); fx('не английский среди голосовых',(g.yazyk_gr!='английский'),hv); fx('латынь',g.latyn==1,hv)
for c in ['hor_lyubaya','hor_oba','detskij_lyubaya','solo_oba','bez_golosa_oba','pod_вокализ/без слов','pod_придыхание','pod_эфирный/воздушный','pod_шёпот','pod_речь/декламация','pod_бэлтинг/мощь','pod_песнопение/шант','pod_классич./оперный','pod_вокодер/обработка','pod_отстранённый/холодный','pod_тёплый/интимный','pod_гармонии/бэки','pod_перекличка','pod_фальцет','pod_хриплый/дымный','pod_речитатив/рэп','mantra']:
    fx(c+'>=1',g[c]>=1); 
    if g[c].max()>=2: fx(c+'==2 (обе модели)',g[c]>=2)
print('\n### связь с lyubov_ruchnaya внутри ручных 144 (Спирмен)'); h=d[d.gruppa.isin(['BoB','ruchn'])]
for c in ['z_tihij_start_dB','ss_dolya_vr_dolgih_1s','ss_dlit_cv','z_ess_dance','razmah_tela_db','st6_other_en','z_gromk_diff_med','korr_gromk_vremya','z_ess_engage']:
    r,p=spearmanr(h[c],h.lyubov_ruchnaya,nan_policy='omit'); h2=h[h.gruppa=='ruchn']; r2,p2=spearmanr(h2[c],h2.lyubov_ruchnaya,nan_policy='omit'); print(f'{c}: все ручные ρ={r:.2f} p={p:.3f}; только не-BoB ρ={r2:.2f} p={p2:.3f}')
