#!/usr/bin/env python3
# Вырожденные значения, шаблонность текстов, происхождение полей, повторные замеры на дублях.
import pickle,re,collections as C,statistics as S,csv,json,itertools,difflib,math
D=pickle.load(open('syr.pkl','rb')); F=pickle.load(open('flam.pkl','rb')); RZ={r['papka']:r for r in pickle.load(open('razn.pkl','rb'))}
N=len(D); B='baza'; PK=list(D)
T={'MF':{pk:D[pk]['flam']['standart_music_flamingo.json']['trek'] for pk in PK},'AFN':{pk:D[pk]['flam']['standart_audio_flamingo_next.json']['trek'] for pk in PK}}
P={pk:D[pk]['SVODKA']['priznaki'] for pk in PK}
print('=== 1. ШАБЛОН ЖАНРА У FLAMINGO')
amb=lambda g: bool(g and re.search(r'Ambient|Drone',g))
dark=lambda g: bool(g and re.search(r'Dark Ambient',g))
for m in ['MF','AFN']:
    print(m,'жанр первой фразы содержит Ambient/Drone:',sum(amb(F[pk][m]['genre']) for pk in PK),'; «Dark Ambient»:',sum(dark(F[pk][m]['genre']) for pk in PK),'; уникальных жанровых формул',len(set(F[pk][m]['genre'] for pk in PK)))
both=[pk for pk in PK if amb(F[pk]['MF']['genre']) and amb(F[pk]['AFN']['genre'])]
print('обе модели Ambient/Drone:',len(both),'; хоть одна:',sum(1 for pk in PK if amb(F[pk]['MF']['genre']) or amb(F[pk]['AFN']['genre'])))
dance=lambda pk: P[pk]['st6_drums']>=30 and P[pk]['ess_danceability']>=0.8 and RZ[pk]['t_ess']>=100
print('танцевальных по приборам (стем drums≥30%, Essentia danceable≥0.8, Essentia BPM≥100):',sum(dance(pk) for pk in PK))
for m in ['MF','AFN']:
    x=[pk for pk in PK if dance(pk) and amb(F[pk][m]['genre'])]; print(' из них',m,'назвал Ambient/Drone:',len(x))
x=[pk for pk in PK if dance(pk) and amb(F[pk]['AFN']['genre'])]
for pk in x[:10]: print('   ',B+pk+'/flamingo/standart_audio_flamingo_next.json','| drums%',P[pk]['st6_drums'],'dance',P[pk]['ess_danceability'],'bpm',RZ[pk]['t_ess'],'| MAEST',P[pk]['fa_maest_top'][0][0],'| AFN:',F[pk]['AFN']['genre'],'| MF:',F[pk]['MF']['genre'])
mae=C.Counter(P[pk]['fa_maest_top'][0][0] for pk in PK if amb(F[pk]['AFN']['genre'])); print('MAEST топ-1 у треков, которые AFN назвал Ambient/Drone:',mae.most_common(8))
print('MAEST топ-1 содержит Ambient/New Age/Drone:',sum(1 for pk in PK if re.search('Ambient|New Age|Drone',P[pk]['fa_maest_top'][0][0])),'; из них AFN Ambient/Drone:',sum(1 for pk in PK if re.search('Ambient|New Age|Drone',P[pk]['fa_maest_top'][0][0]) and amb(F[pk]['AFN']['genre'])))
strict=r'No vocals (?:appear|are present)|there are no vocals|No vocals\b'
for m in ['MF','AFN']:
    nv=[pk for pk in PK if re.search(strict,T[m][pk])]
    print(m,'строго «No vocals…»:',len(nv),'; из них UVR голос есть:',sum(1 for pk in nv if P[pk]['est_golos']),'; из них Gemini дал ≥10 фраз слов:',sum(1 for pk in nv if P[pk]['est_golos'] and RZ[pk]['g_gem_fraz']>=10),'; при этом жанр Ambient/Drone:',sum(1 for pk in nv if amb(F[pk][m]['genre'])))
print('=== 2. ПОХОЖЕСТЬ ТЕКСТОВ (шинглы из 5 слов)')
def sh(tx,k=5):
    w=re.findall(r"[a-zа-я0-9#♭♯']+",tx.lower()); return set(tuple(w[i:i+k]) for i in range(len(w)-k+1))
SH={m:{pk:sh(T[m][pk]) for pk in PK} for m in T}
jac=lambda a,b: len(a&b)/max(1,len(a|b))
res={}
for m in T:
    mx={pk:(0,None) for pk in PK}; allj=[]
    for a,b in itertools.combinations(PK,2):
        j=jac(SH[m][a],SH[m][b]); allj.append(j)
        if j>mx[a][0]: mx[a]=(j,b)
        if j>mx[b][0]: mx[b]=(j,a)
    res[m]=mx
    v=sorted(x[0] for x in mx.values())
    print(m,'ближайший чужой текст, Жаккар 5-грамм: медиана',round(S.median(v),3),'p90',round(v[9*N//10],3),'макс',round(v[-1],3),'; ≥0.30 у',sum(1 for x in v if x>=0.3),'; ≥0.15 у',sum(1 for x in v if x>=0.15),'; ≥0.10 у',sum(1 for x in v if x>=0.10),'| средний по всем парам',round(S.mean(allj),4))
    df=C.Counter(s for pk in PK for s in SH[m][pk])
    bp=[sum(1 for s in SH[m][pk] if df[s]>=10)/max(1,len(SH[m][pk])) for pk in PK]
    print('   доля 5-грамм текста, встречающихся ещё в ≥9 других треках (шаблон): медиана',round(S.median(bp),3),'p90',round(sorted(bp)[9*N//10],3),'; ≥25% текста у',sum(1 for x in bp if x>=0.25),'; ≥40% у',sum(1 for x in bp if x>=0.4))
    res[m+'_bp']=dict(zip(PK,bp))
    print('   самые частые 5-граммы:',[(' '.join(s),n) for s,n in df.most_common(60)[::6]])
    for pk in sorted(PK,key=lambda pk:-mx[pk][0])[:6]: print('    ',round(mx[pk][0],2),B+pk,'<путь>',mx[pk][1])
same=[jac(SH['MF'][pk],SH['AFN'][pk]) for pk in PK]
import random; random.seed(0)
diff=[jac(SH['MF'][a],SH['AFN'][b]) for a,b in (random.sample(PK,2) for _ in range(3000))]
print('MF~AFN один трек: медиана',round(S.median(same),3),'; MF~AFN разные треки: медиана',round(S.median(diff),3))
for m in T:
    # бóльшая похожесть внутри ambient-шаблона
    A=[pk for pk in PK if amb(F[pk][m]['genre'])]
    v=[res[m][pk][0] for pk in A]; u=[res[m][pk][0] for pk in PK if pk not in A]
    print(m,'ближайший чужой: у Ambient/Drone-шаблона медиана',round(S.median(v),3),'шаблонная доля',round(S.median([res[m+'_bp'][pk] for pk in A]),3),'; у остальных',round(S.median(u),3),round(S.median([res[m+'_bp'][pk] for pk in PK if pk not in A]),3))
phr=['prioritize texture over rhythm','wall of ambience','preserve dynamic nuance','eschews conventional verse','No vocals appear throughout','supplied metadata','The duration of the piece is','immersive','soundscape','ethereal','lush','atmospher','reverb','wide stereo','dreamy','melanchol','nostalg','introspect','cinematic','heavily processed']
for ph in phr: print(f'   «{ph}»: MF {sum(1 for pk in PK if ph.lower() in T["MF"][pk].lower())} AFN {sum(1 for pk in PK if ph.lower() in T["AFN"][pk].lower())}')
print('=== 3. КОНКРЕТНОСТЬ ТЕКСТОВ')
for m in T:
    ln=[len(T[m][pk]) for pk in PK]; ch=[F[pk][m]['chords'] for pk in PK]; mm=[F[pk][m]['mmss'] for pk in PK]
    q=[len(re.findall(r'[“"][^”"]{3,80}[”"]',T[m][pk])) for pk in PK]
    print(m,'длина зн.: мин',min(ln),'мед',S.median(ln),'макс',max(ln),'| разных аккордов в тексте мед',S.median(ch),'; 0 аккордов у',sum(1 for x in ch if x==0),'| меток мм:сс: 0 у',sum(1 for x in mm if x==0),', ≥3 у',sum(1 for x in mm if x>=3),'| цитат в кавычках мед',S.median(q),'| упомянул «metadata»:',sum(F[pk][m]['metadata'] for pk in PK),'| символ N (нет аккорда) как «тишина»:',sum(F[pk][m]['N_silence'] for pk in PK),'| длительность названа:',sum(1 for pk in PK if F[pk][m]['dur']))
    cut=sum(1 for pk in PK if not re.search(r'[.!?”"\)\*]\s*$',T[m][pk])); print('   текст оборван (не кончается знаком):',cut)
print('=== 4. GEMINI: два прохода')
G=[pk for pk in PK if P[pk]['est_golos']]
sim=[];rep0=[];cov=[]
for pk in G:
    g0=F[pk]['gem']['out_t0.txt']['fr']; g5=F[pk]['gem']['out_t0.5.txt']['fr']
    a=' '.join(x[2].lower() for x in g0); b=' '.join(x[2].lower() for x in g5)
    sim.append((difflib.SequenceMatcher(None,a.split(),b.split()).ratio(),pk))
    rep0.append(P[pk]['gem_t0']['dolya_unikalnyh']); cov.append((RZ[pk]['d_gem_last'] or 0)/RZ[pk]['d_ist'])
v=sorted(x[0] for x in sim); n=len(v)
print('сходство слов t0~t0.5 (difflib по словам): мин',round(v[0],2),'p10',round(v[n//10],2),'мед',round(v[n//2],2),'p90',round(v[9*n//10],2),'; <0.5 у',sum(1 for x in v if x<0.5),'; <0.3 у',sum(1 for x in v if x<0.3),'; ≥0.8 у',sum(1 for x in v if x>=0.8))
for s,pk in sorted(sim)[:8]: print('    ',round(s,2),B+pk+'/gemini/','тип',RZ[pk]['tip_g0'],'/',RZ[pk]['tip_g5'],'язык',RZ[pk]['y_g0'],'/',RZ[pk]['y_g5'],'фраз',RZ[pk]['fr_g0'],RZ[pk]['fr_g5'])
print('доля уникальных фраз t0: мед',S.median(rep0),'; <0.3 у',sum(1 for x in rep0 if x<0.3),'| модели:',C.Counter(json.dumps(D[pk]['gem_model'],sort_keys=True) for pk in G).most_common())
print('метки BACK есть у',sum(1 for pk in G if any(x[1]=='BACK' for x in F[pk]['gem']['out_t0.txt']['fr'])),'из',len(G),'; доля фраз BACK в целом',round(sum(sum(1 for x in F[pk]['gem']['out_t0.txt']['fr'] if x[1]=='BACK') for pk in G)/sum(len(F[pk]['gem']['out_t0.txt']['fr']) for pk in G),3))
print('=== 5. ПРИЗНАКИ SVODKA: вырожденность')
keys=sorted(set(k for p in P.values() for k in p))
rowsv=[]
for k in keys:
    v=[P[pk].get(k) for pk in PK]; vv=[x for x in v if x is not None and x!=[] and x!={}]
    if not vv: rowsv.append((k,0,'всё пусто','','','')); continue
    if all(isinstance(x,(int,float)) and not isinstance(x,bool) for x in vv):
        s=sorted(vv); n=len(s); med=s[n//2]; iqr=s[3*n//4]-s[n//4]; mc=C.Counter(vv).most_common(1)[0]
        rowsv.append((k,n,'число',len(set(vv)),f'{mc[0]} ×{mc[1]} ({100*mc[1]/n:.0f}%)',f'мед {med}; p10–p90 {s[n//10]}…{s[9*n//10]}; IQR/|мед| {abs(iqr/med) if med else float("nan"):.3f}'))
    else:
        cc=C.Counter(json.dumps(x,ensure_ascii=False,sort_keys=True) for x in vv); mc=cc.most_common(1)[0]
        rowsv.append((k,len(vv),'категория/список',len(cc),f'{mc[0][:40]} ×{mc[1]} ({100*mc[1]/len(vv):.0f}%)',''))
w=csv.writer(open('priznaki_svodki_izmenchivost.csv','w',encoding='utf-8-sig',newline='')); w.writerow(['priznak','zapolneno_iz_260','tip','unikalnyh','samoe_chastoe','razbros']); w.writerows(rowsv)
print('всего признаков',len(keys))
print('-- константы и почти константы (уникальных ≤2 или мода ≥60% или IQR/мед <0.03):')
for r in rowsv:
    k,n,tp,u,mc,rz=r
    flag=False
    if n==0 or (isinstance(u,int) and u<=2): flag=True
    m=re.search(r'\((\d+)%\)',mc or '')
    if m and int(m.group(1))>=60: flag=True
    m2=re.search(r'IQR/\|мед\| ([\d.]+)',rz or '')
    if m2 and float(m2.group(1))<0.03: flag=True
    if flag: print('  ',r)
pre=C.Counter(re.match(r'[a-z]+_|[a-z]+',k).group(0) for k in keys); print('признаков по префиксу-источнику:',pre.most_common())
print('-- проверка происхождения')
print('fa_tonika/fa_lad == профиль bgate:',sum(1 for pk in PK if RZ[pk]['k_prof']['bgate']==RZ[pk]['k_fa']),'| == голова essentia «лад»:',sum(1 for pk in PK if D[pk]['full_analysis']['trek.wav']['головы_essentia']['лад']['тоника']==P[pk]['fa_tonika']))
print('fa_bpm_setki == beat_this:',sum(1 for pk in PK if P[pk]['fa_bpm_setki']==D[pk]['full_analysis']['trek.wav']['метр_beat_this']['bpm_сетки']),'| fa_segmentov == len(allin1 segments):',sum(1 for pk in PK if P[pk]['fa_segmentov']==len(D[pk]['full_analysis']['trek.wav']['структура_allin1']['segments'])))
print('fa_kulminaciya == librosa слух.peak_at:',sum(1 for pk in PK if P[pk]['fa_kulminaciya_dolya']==(D[pk]['full_analysis']['trek.wav']['librosa_слух_живость_брак_математика'].get('слух') or {}).get('peak_at')))
print('ess_instrumenty из full_analysis, opisanie отдельно: топ-1 инструмент совпадает у',sum(1 for pk in PK if D[pk]['opisanie']['trek.wav']['mtg_jamendo_instrument'][0][0]==P[pk]['ess_instrumenty'][0][0]),'; жанр топ-1 совпадает',sum(1 for pk in PK if D[pk]['opisanie']['trek.wav']['genre_discogs400'][0][0]==P[pk]['ess_zhanr_top'][0][0]),'; MAEST топ-1 == Essentia discogs топ-1:',sum(1 for pk in PK if P[pk]['fa_maest_top'][0][0]==P[pk]['ess_zhanr_top'][0][0]))
print('ключей из dvizhenie в SVODKA:',[k for k in keys if re.search('dv_|ataki|arka|razmah',k)],'| ключей с текстом Flamingo:',[k for k in keys if 'flam' in k],'| Gemini:',[k for k in keys if 'gem' in k],list(P[G[0]]['gem_t0'].keys()))
print('mel_* взят из партитуры:',sum(1 for pk in PK if P[pk]['mel_istochnik'].startswith('partitura')),'из ss2 вокал:',sum(1 for pk in PK if P[pk]['mel_istochnik']=='sheetsage2/melody_vocal.mid'),'ss2 общая:',sum(1 for pk in PK if P[pk]['mel_istochnik']=='sheetsage2/melody.mid'))
print('=== 6. НЕВОЗМОЖНЫЕ/ПОДОЗРИТЕЛЬНЫЕ ЗНАЧЕНИЯ')
def cnt(name,cond,show=5):
    x=[pk for pk in PK if cond(P[pk],pk)]; print(f'  {len(x)}\t{name}\t',[B+pk for pk in x[:show]])
cnt('fa_dolej_v_takte <1.5 или >6.5',lambda p,k:p['fa_dolej_v_takte']<1.5 or p['fa_dolej_v_takte']>6.5)
cnt('fa_dolej_v_takte нецелое (откл. >0.15)',lambda p,k:abs(p['fa_dolej_v_takte']-round(p['fa_dolej_v_takte']))>0.15,3)
cnt('fa_bpm_felt = 30.0 (нижний упор)',lambda p,k:p['fa_bpm_felt']==30.0,2)
cnt('fa_bpm_felt <45',lambda p,k:p['fa_bpm_felt']<45,0)
cnt('fa_bpm_setki ≥180',lambda p,k:p['fa_bpm_setki']>=180,6)
cnt('ps_ширина_стерео_дБ < −40 (моно/сбой)',lambda p,k:p['ps_ширина_стерео_дБ']<-40)
cnt('ess_approachability вне [0,1]',lambda p,k:not 0<=p['ess_approachability']<=1,3)
cnt('ess_engagement вне [0,1]',lambda p,k:not 0<=p['ess_engagement']<=1,3)
cnt('fa_dyn_dB >30',lambda p,k:(p['fa_dyn_dB'] or 0)>30)
cnt('fa_stroj_Gc ровно 440.0',lambda p,k:p['fa_stroj_Gc']==440.0,0)
cnt('fa_stroj_Gc вне 435–445',lambda p,k:not 435<=p['fa_stroj_Gc']<=445,4)
cnt('voc_f0_mediana >500 Гц',lambda p,k:(p.get('voc_f0_mediana_Gc') or 0)>500)
cnt('voc_ambitus >30 полутонов',lambda p,k:(p.get('voc_ambitus') or 0)>30)
cnt('voc_vibrato_dolya_not ∈{0,1}',lambda p,k:p.get('voc_vibrato_dolya_not') in(0,1,0.0,1.0))
cnt('voc_polifoniya >4 (голосов в «сольном» стеме)',lambda p,k:(p.get('voc_polifoniya') or 0)>4)
cnt('mel_not <50',lambda p,k:p['mel_not']<50)
cnt('mel_diapazon ≥36 полутонов',lambda p,k:p['mel_diapazon_polutonov']>=36)
cnt('mel_mediana_midi ≥76 (E5 и выше) при голосе',lambda p,k:p['est_golos'] and p['mel_mediana_midi']>=76,0)
cnt('mel_mediana_midi (ss2) выше медианы f0 вокала на ≥9 полутонов',lambda p,k:p['est_golos'] and p.get('voc_f0_mediana_Gc') and p['mel_mediana_midi']-(69+12*math.log2(p['voc_f0_mediana_Gc']/440))>=9,0)
cnt('ss_akkordov_raznyh ≤2',lambda p,k:p['ss_akkordov_raznyh']<=2)
cnt('st6_vocals <1% при est_golos=true',lambda p,k:p['est_golos'] and p['st6_vocals']<1)
cnt('st6_vocals ≥10% при est_golos=false',lambda p,k:not p['est_golos'] and p['st6_vocals']>=10,4)
cnt('|st6_vocals − st_vokal_uvr| ≥15 п.п.',lambda p,k:abs(p['st6_vocals']-p['st_vokal_uvr'])>=15,4)
cnt('st6_other ≥40% (несортированный остаток)',lambda p,k:p['st6_other']>=40,0)
cnt('lg_раздел_15_45с = 0.0',lambda p,k:p['lg_раздел_15_45с']==0)
cnt('fa_kulminaciya_dolya ≤0.07',lambda p,k:p['fa_kulminaciya_dolya'] is not None and p['fa_kulminaciya_dolya']<=0.07,3)
cnt('fa_zvuchit_proc <60',lambda p,k:p['fa_zvuchit_proc']<60)
cnt('mus_udarnyh = 0',lambda p,k:p['mus_udarnyh']==0)
cnt('mus_programmy содержит 0 (рояль) при стеме piano <0.5%',lambda p,k:0 in p['mus_programmy'] and p['st6_piano']<0.5,0)
cnt('fa_akkordy_uverennost <0.6',lambda p,k:p['fa_akkordy_uverennost']<0.6,0)
cnt('fa_lad_uverennost <0.7',lambda p,k:p['fa_lad_uverennost']<0.7,0)
cnt('ess_gender >0.5 (female)',lambda p,k:(p.get('ess_gender') or 0)>0.5,0)
bt=C.Counter(P[pk]['fa_bpm_setki'] for pk in PK); print('  сетка beat_this: уникальных значений',len(bt),'; значения вида 3000/k (шаг 20 мс):',sum(n for v,n in bt.items() if abs(3000/v-round(3000/v))<0.02),'из 260')
pc=C.Counter()
for pk in PK:
    s=D[pk]['puls']
    for l in s.split('\n'):
        if l.startswith('ВЫВОД'): pc[re.sub(r'[\d.]+','N',l)[:75]]+=1
print('  puls_i_roli.txt выводы:'); 
for k,v in pc.most_common(): print('    ',v,k)
print('=== 7. ДУБЛИ ОДНОЙ ВЕЩИ: повторяемость приборов')
import unicodedata
tok=lambda pk:set(re.sub(r'^\d+_','',pk).split('_'))
prs=[]
for a,b in itertools.combinations(PK,2):
    ta,tb=tok(a),tok(b)
    if len(ta&tb)/len(ta|tb)>=0.5 and abs(P[a]['dlitelnost_s']-P[b]['dlitelnost_s'])<3: prs.append((a,b))
sha=C.Counter(D[pk]['istochnik']['sha256'] for pk in PK); print('одинаковых sha256 в 260:',sum(1 for v in sha.values() if v>1))
print('пар-дублей (имя похоже, длительность ±3 с):',len(prs))
for a,b in prs:
    ra,rb=RZ[a],RZ[b]
    print('  ',a,'|',b,'\n      длит',P[a]['dlitelnost_s'],P[b]['dlitelnost_s'],'| bt',ra['t_bt'],rb['t_bt'],'| ключ fa',ra['k_fa'],rb['k_fa'],'| ss2',ra['k_ss2'],rb['k_ss2'],'| MF',ra['k_MF'],rb['k_MF'],'| AFN',ra['k_AFN'],rb['k_AFN'],'| BPM MF',ra['t_MF'],rb['t_MF'],'AFN',ra['t_AFN'],rb['t_AFN'],'\n      жанр MF:',F[a]['MF']['genre'],'/',F[b]['MF']['genre'],'| AFN:',F[a]['AFN']['genre'],'/',F[b]['AFN']['genre'],'| голос AFN',ra['g_AFN'],rb['g_AFN'],'| uvr',ra['g_uvr_proc'],rb['g_uvr_proc'],'| доверие',D[a]['sverka_not']['doverie'][:12],'/',D[b]['sverka_not']['doverie'][:12],'| Жаккар текста MF',round(jac(SH['MF'][a],SH['MF'][b]),2),'AFN',round(jac(SH['AFN'][a],SH['AFN'][b]),2))
