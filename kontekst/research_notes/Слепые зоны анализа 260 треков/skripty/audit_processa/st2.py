import json,os,collections,statistics as st,re
P=json.load(open('P.json'))
C=collections.Counter
def med(x): x=[a for a in x if isinstance(a,(int,float))]; return (round(st.median(x),3),len(x)) if x else None
# no-voice
nv=[(p,r) for p,r in P if not r.get('est_golos')]
print('est_golos False',len(nv))
print('golos_priznaki sample', [ (p,r.get('golos_priznaki')) for p,r in nv[:4]])
gp=C()
for p,r in nv:
    g=r.get('golos_priznaki')
    gp[json.dumps(g,ensure_ascii=False)[:150]]+=1
print(len(gp))
# est_golos False but ess_voice or st_vokal_uvr high
print('noVoice: st_vokal_uvr', sorted([(round(r.get('st_vokal_uvr') or 0,3),round(r.get('st6_vocals') or 0,3),round(r.get('ess_voice_instrumental') or 0,2),p) for p,r in nv],reverse=True)[:30])
# tempo
r2=C()
for p,r in P:
    a,b=r['fa_bpm_setki'],r['fa_bpm_felt']
    q=a/b if b else 0
    r2[round(q,1)]+=1
print('setki/felt ratio',r2.most_common(8))
print('doli v takte',C(r['fa_dolej_v_takte'] for p,r in P))
print('bpm setki med',med([r['fa_bpm_setki'] for p,r in P]),'>=160:',sum(r['fa_bpm_setki']>=160 for p,r in P),'<70:',sum(r['fa_bpm_setki']<70 for p,r in P))
# stems
print('st6 med', {k:med([r[k] for p,r in P]) for k in ['st6_bass','st6_drums','st6_guitar','st6_other','st6_piano','st6_vocals','st_vokal_uvr']})
print('st6_other>=0.5:',sum((r['st6_other'] or 0)>=0.5 for p,r in P),' st6_bass<0.02:',sum((r['st6_bass'] or 0)<0.02 for p,r in P),' piano>=0.1',sum((r['st6_piano'] or 0)>=0.1 for p,r in P),'guitar>=0.1',sum((r['st6_guitar'] or 0)>=0.1 for p,r in P))
print('uvr vs 6s vocals diff>0.1:',sum(abs((r['st_vokal_uvr'] or 0)-(r['st6_vocals'] or 0))>0.1 for p,r in P))
# vibrato
print('voc_vibrato_Gc',med([r['voc_vibrato_Gc'] for p,r in P]), 'dolya_not',med([r['voc_vibrato_dolya_not'] for p,r in P]),'glub',med([r['voc_vibrato_glubina'] for p,r in P]))
vv=[r['voc_vibrato_Gc'] for p,r in P if r['voc_vibrato_Gc']]; print(' vib quartiles',sorted(vv)[len(vv)//4],sorted(vv)[3*len(vv)//4], 'dolya_not==0:',sum(r['voc_vibrato_dolya_not']==0 for p,r in P if r['voc_vibrato_dolya_not'] is not None))
print('gender',med([r['ess_gender'] for p,r in P]),'>0.5:',sum((r['ess_gender'] or 0)>0.5 for p,r in P if r['ess_gender'] is not None),'0.3-0.7:',sum(0.3<r['ess_gender']<0.7 for p,r in P if r['ess_gender'] is not None))
print('registr',C(r['voc_registr'] for p,r in P))
print('voc_polifoniya',med([r['voc_polifoniya'] for p,r in P]),'ps_mnogogol',med([r['ps_многоголосие'] for p,r in P]),'ps3+',med([r['ps_доля_3плюс_%'] for p,r in P]))
print('stereo',med([r['ps_ширина_стерео_дБ'] for p,r in P]))
print('doverie',C(r['doverie_melodii'] for p,r in P)); print('mel_istochnik',C(str(r['mel_istochnik'])[:30] for p,r in P).most_common(8))
print('fa_forma sample',[r['fa_forma'] for p,r in P[:3]]); print('segmentov',med([r['fa_segmentov'] for p,r in P]))
print('lad_uver',med([r['fa_lad_uverennost'] for p,r in P]),'akk_uver',med([r['fa_akkordy_uverennost'] for p,r in P]),'akk raznyh fa',med([r['fa_akkordov_raznyh'] for p,r in P]),'ss',med([r['ss_akkordov_raznyh'] for p,r in P]))
print('profili sample',P[0][1]['fa_profili_tonalnosti'],P[0][1]['fa_tonika'],P[0][1]['fa_lad'],P[0][1]['ss_tonalnost'])
print('ess_instrumenty sample',[r['ess_instrumenty'] for p,r in P[:3]], 'maest',P[0][1]['fa_maest_top'],'zhanr',P[0][1]['ess_zhanr_top'])
print('mus_programmy sample',[r['mus_programmy'] for p,r in P[:3]])
print('pk: have none',sum('pk_разделимость' not in r for p,r in P))
print('stroj |d|>3',sum(abs(r['fa_stroj_Gc']-440)>3 for p,r in P))
# PARAMS flags
fl=C(); 
for p,r in P:
    try: d=json.load(open(p+'/yue2_chernovik/PARAMS.json'))
    except: fl['ERR']+=1; continue
    s=json.dumps(d,ensure_ascii=False)
    if p=='0048_era_divano': print('PARAMS',s[:900])
    for m in re.findall(r'СПОРНО[^"]{0,40}',s): fl[m[:28]]+=1
    fl['any_SPORNO']+= ('СПОРНО' in s)
print(fl.most_common(15))
