#!/usr/bin/env python3
# Доверие к нотам: sverka_not.json, согласие свидетелей, по типам треков.
import pickle,re,collections as C,statistics as S,csv
D=pickle.load(open('syr.pkl','rb')); F=pickle.load(open('flam.pkl','rb')); N=len(D); B='baza'
rows=[]
for pk,t in D.items():
    sv=t['sverka_not']; p=t['SVODKA']['priznaki']; r={'papka':pk,'golos':p['est_golos'],'ostrov':t['row']['ostrov']}
    P=sv['pary']
    g=lambda k:(P.get(k) or {}).get('proc')
    r['ss2_mus']=g('sheetsage2 <путь> muscriptor_vokal_verh') if p['est_golos'] else g('sheetsage2 <путь> muscriptor_smes_verh')
    r['ss2_crepe']=g('sheetsage2 <путь> crepe'); r['mus_crepe']=g('muscriptor_vokal_verh <путь> crepe')
    r['ss2_mus_syr']=(P.get('sheetsage2 <путь> muscriptor_vokal_verh') or P.get('sheetsage2 <путь> muscriptor_smes_verh') or {}).get('proc_syroj')
    au=[x for x in [r['ss2_mus'],r['ss2_crepe'],r['mus_crepe']] if x is not None]
    r['zvuk_max']=max(au) if au else None; r['zvuk_min']=min(au) if au else None; r['zvuk_n']=len(au)
    pa=sv['partitury']; r['partitur']=len(pa)
    sz=[v.get('s_zapisyu_proc') for v in pa.values() if v.get('s_zapisyu_proc') is not None]
    r['part_max']=max(sz) if sz else None
    r['part_vyvod']=C.Counter(v.get('vyvod') for v in pa.values())
    r['doverie']=sv['doverie'].split(':')[0]; r['doverie_full']=sv['doverie']
    r['sogl']=p['soglasie_svidetelej_max_proc']; r['mel_ist']=p['mel_istochnik']
    W=sv['svideteli']
    for k,nm in [('sheetsage2','ss2'),('muscriptor_vokal_verh','mus'),('crepe','crepe'),('muscriptor_smes_verh','smes')]:
        w=W.get(k) or {}
        r['n_'+nm]=w.get('not'); r['med_'+nm]=w.get('mediana_midi'); r['lo_'+nm]=(w.get('diapazon_midi') or [None,None])[0]; r['hi_'+nm]=(w.get('diapazon_midi') or [None,None])[1]
    f=F[pk]
    r['hor']=('choir' in f['MF']['ins'])+('choir' in f['AFN']['ins'])
    tx=(t['flam']['standart_music_flamingo.json']['trek']+' '+t['flam']['standart_audio_flamingo_next.json']['trek']).lower()
    r['reverb_heavy']=len(re.findall(r'heavy reverb|cathedral|cavernous|long reverb|hall reverb|lush reverb|vast|drenched|washed',tx))
    r['st6_drums']=p['st6_drums']; r['udarnyh']=p['mus_udarnyh']; r['polif']=p.get('voc_polifoniya'); r['sloi2']=p.get('ps_доля_2плюс_%'); r['mus_mng']=p['mus_mnogogolosie_srednee']
    r['uvr']=p['st_vokal_uvr']; r['relaxed']=p['ess_mood_relaxed']; r['acoustic']=p['ess_mood_acoustic']; r['not_v_sek']=p['mel_not_v_sek']
    rows.append(r)
pickle.dump(rows,open('noty.pkl','wb'))
R=rows
def q(a):
    a=sorted(x for x in a if x is not None); n=len(a)
    return f'n={n} мин {a[0]} p10 {a[n//10]} p25 {a[n//4]} мед {a[n//2]} p75 {a[3*n//4]} p90 {a[9*n//10]} макс {a[-1]}' if a else 'n=0'
print('== доверие (sverka_not.json → doverie)')
for k,v in C.Counter(r['doverie_full'] for r in R).most_common(): print(f'  {v}\t{100*v/N:.1f}%\t{k}')
print('по классу:',C.Counter(r['doverie'] for r in R).most_common())
print('== пары свидетелей со звука, proc (после выравнивания) ')
for k in ['ss2_mus','ss2_crepe','mus_crepe','ss2_mus_syr','zvuk_max','zvuk_min']:
    a=[r[k] for r in R]; print(k,q(a),'| <50:',sum(1 for x in a if x is not None and x<50),'| <35:',sum(1 for x in a if x is not None and x<35),'| ≥60:',sum(1 for x in a if x is not None and x>=60),'| нет:',sum(1 for x in a if x is None))
print('только голосовые (208): ss2~mus <50:',sum(1 for r in R if r['golos'] and r['ss2_mus'] is not None and r['ss2_mus']<50),'; без голоса (52), ss2~smes:',q([r['ss2_mus'] for r in R if not r['golos']]),'нет пары у',sum(1 for r in R if not r['golos'] and r['ss2_mus'] is None))
print('все три пары ≥50 (из 208 с голосом):',sum(1 for r in R if r['zvuk_n']==3 and r['zvuk_min']>=50),'; лучшая пара <50:',sum(1 for r in R if r['zvuk_max'] is not None and r['zvuk_max']<50),'; нет ни одной пары со звука:',sum(1 for r in R if r['zvuk_max'] is None))
print('== партитуры из сети')
print('треков с ≥1 партитурой-кандидатом:',sum(1 for r in R if r['partitur']),'; кандидатов всего',sum(r['partitur'] for r in R),'; медиана кандидатов на трек',S.median([r['partitur'] for r in R if r['partitur']]),'макс',max(r['partitur'] for r in R))
print('лучшая партитура с записью ≥50%:',sum(1 for r in R if r['part_max'] is not None and r['part_max']>=50),'; <50%:',sum(1 for r in R if r['part_max'] is not None and r['part_max']<50),'; распределение',q([r['part_max'] for r in R]))
vv=C.Counter()
for r in R: vv.update(r['part_vyvod'])
print('выводы по кандидатам:',vv.most_common())
print('mel_istochnik (откуда мелодия в SVODKA):',C.Counter(re.sub(r'partitura/.*','partitura/*',r['mel_ist']) for r in R).most_common())
print('== планка «≥50 % = высокое»')
hi=[r for r in R if (r['part_max'] or 0)>=50]
print('подтверждено партитурой ≥50%:',len(hi),f'({100*len(hi)/N:.1f}%)')
lo=[r for r in R if not (r['part_max'] or 0)>=50]
print('без подтверждающей партитуры:',len(lo),'; из них лучшая пара со звука ≥50:',sum(1 for r in lo if (r['zvuk_max'] or 0)>=50),'; <50 или нет:',sum(1 for r in lo if not (r['zvuk_max'] or 0)>=50))
print('ниже планки по любому свидетелю (ни партитуры ≥50, ни пары со звука ≥50):',sum(1 for r in R if not (r['part_max'] or 0)>=50 and not (r['zvuk_max'] or 0)>=50))
print('soglasie_svidetelej_max_proc (SVODKA):',q([r['sogl'] for r in R]),'<50:',sum(1 for r in R if r['sogl'] is not None and r['sogl']<50),'=100.0:',sum(1 for r in R if r['sogl']==100.0),'None:',sum(1 for r in R if r['sogl'] is None))
print('soglasie=100.0 по классам доверия:',C.Counter(r['doverie_full'] for r in R if r['sogl']==100.0).most_common())
print('== регистр свидетелей')
G=[r for r in R if r['golos']]
d=[r['med_ss2']-r['med_mus'] for r in G if r['med_ss2'] is not None and r['med_mus'] is not None]
print('медиана MIDI ss2 − muscriptor_vokal:',q(d),'; |Δ|≥9 полутонов:',sum(1 for x in d if abs(x)>=9),'из',len(d),'; ss2 выше на 10..14:',sum(1 for x in d if 10<=x<=14))
d=[r['med_crepe']-r['med_mus'] for r in G if r['med_crepe'] is not None and r['med_mus'] is not None]; print('crepe − muscriptor_vokal:',q(d),'; |Δ|≥9:',sum(1 for x in d if abs(x)>=9))
print('crepe нижняя нота <40 MIDI (ниже E2):',sum(1 for r in G if r['lo_crepe'] is not None and r['lo_crepe']<40),'; диапазон crepe ≥36 полутонов:',sum(1 for r in G if r['lo_crepe'] is not None and r['hi_crepe'] is not None and r['hi_crepe']-r['lo_crepe']>=36),'; ss2 диапазон ≥36:',sum(1 for r in R if r['hi_ss2'] is not None and r['hi_ss2']-r['lo_ss2']>=36))
print('число нот: ss2',q([r['n_ss2'] for r in R]),'; mus',q([r['n_mus'] for r in G]),'; crepe',q([r['n_crepe'] for r in G]))
rt=[max(r['n_ss2'],r['n_mus'])/max(1,min(r['n_ss2'],r['n_mus'])) for r in G if r['n_mus'] is not None and r['n_ss2'] is not None]; print('отношение числа нот ss2/mus (max/min): медиана',round(S.median(rt),2),'; ≥2 у',sum(1 for x in rt if x>=2),'; ≥3 у',sum(1 for x in rt if x>=3))
print('ss2 нот <50:',[(r['papka'],r['n_ss2']) for r in R if (r['n_ss2'] or 0)<50])
print('== по типам треков: метрика = лучшая пара со звука (zvuk_max); доля <50')
def grp(name,cond):
    X=[r for r in R if cond(r) and r['zvuk_max'] is not None]; Y=[r for r in R if cond(r)]
    if not Y: return
    a=[r['zvuk_max'] for r in X]; b=[r['ss2_mus'] for r in X if r['ss2_mus'] is not None]
    dv=C.Counter(r['doverie'] for r in Y)
    print(f'{name}\tn={len(Y)}\tzvuk_max мед {S.median(a) if a else None}\t<50: {sum(1 for x in a if x<50)} ({100*sum(1 for x in a if x<50)/max(1,len(a)):.0f}%)\tss2~mus мед {S.median(b) if b else None}\tнизкое+оч.низкое: {dv["низкое"]+dv["очень низкое"]} ({100*(dv["низкое"]+dv["очень низкое"])/len(Y):.0f}%)\tвысокое: {dv["высокое"]}')
grp('все',lambda r:True)
grp('с голосом',lambda r:r['golos']); grp('без голоса',lambda r:not r['golos'])
for o in sorted(set(r['ostrov'] for r in R)): grp('остров '+o,lambda r,o=o:r['ostrov']==o)
grp('хор назван обеими Flamingo',lambda r:r['hor']==2); grp('хор назван одной',lambda r:r['hor']==1); grp('хор не назван, голос есть',lambda r:r['hor']==0 and r['golos'])
grp('ударных нет (стем drums<5%)',lambda r:r['st6_drums']<5); grp('ударные 5–30%',lambda r:5<=r['st6_drums']<30); grp('ударные ≥30%',lambda r:r['st6_drums']>=30)
G2=[r['polif'] for r in G]; p75=sorted(G2)[3*len(G2)//4]; p25=sorted(G2)[len(G2)//4]
grp(f'полифония вок. стема ≥p75 ({p75})',lambda r:r['golos'] and r['polif']>=p75); grp(f'полифония ≤p25 ({p25})',lambda r:r['golos'] and r['polif']<=p25)
s2=sorted(r['sloi2'] for r in G); grp(f'доля 2+ голосов ≥p75 ({s2[3*len(s2)//4]}%)',lambda r:r['golos'] and r['sloi2']>=s2[3*len(s2)//4]); grp(f'доля 2+ голосов ≤p25 ({s2[len(s2)//4]}%)',lambda r:r['golos'] and r['sloi2']<=s2[len(s2)//4])
mm=sorted(r['mus_mng'] for r in R); grp(f'плотная фактура смеси: многоголосие MuScriptor ≥p75 ({mm[3*N//4]})',lambda r:r['mus_mng']>=mm[3*N//4]); grp(f'разреженная ≤p25 ({mm[N//4]})',lambda r:r['mus_mng']<=mm[N//4])
grp('реверб: ≥3 «тяжёлых» слов у Flamingo',lambda r:r['reverb_heavy']>=3); grp('реверб: 0 слов',lambda r:r['reverb_heavy']==0)
grp('тихий вокал UVR 5–10%',lambda r:r['golos'] and r['uvr']<10); grp('вокал UVR ≥30%',lambda r:r['uvr']>=30)
grp('Essentia acoustic ≥0.6',lambda r:r['acoustic']>=0.6); grp('Essentia relaxed ≥0.9',lambda r:r['relaxed']>=0.9)
grp('хор + нет ударных',lambda r:r['hor']>=1 and r['st6_drums']<5)
print('== худшие (с голосом, лучшая пара со звука минимальна)')
for r in sorted([r for r in R if r['zvuk_max'] is not None],key=lambda r:r['zvuk_max'])[:12]: print('  ',B+r['papka']+'/sverka_not.json','zvuk_max',r['zvuk_max'],'ss2~mus',r['ss2_mus'],'part_max',r['part_max'],r['doverie'],'| хор',r['hor'],'drums%',r['st6_drums'])
w=csv.writer(open('noty_po_trekam.csv','w',encoding='utf-8-sig',newline=''))
cols=['papka','golos','ostrov','doverie_full','ss2_mus','ss2_crepe','mus_crepe','zvuk_max','zvuk_min','partitur','part_max','sogl','mel_ist','n_ss2','n_mus','n_crepe','med_ss2','med_mus','med_crepe','hor','st6_drums','polif','mus_mng','reverb_heavy']
w.writerow(cols)
for r in R: w.writerow([r[c] for c in cols])
# проверка регулярки «нет вокала»
print('== контроль регулярки no_vocal (AFN, UVR голос есть)')
k=0
for pk,t in D.items():
    if t['SVODKA']['priznaki']['est_golos'] and F[pk]['AFN']['no_vocal']:
        tx=t['flam']['standart_audio_flamingo_next.json']['trek']
        m=re.search(r'no vocals?|there are no vocal|purely instrumental|entirely instrumental|vocals? (?:are|is) absent|without (?:any )?vocals|No lead vocal|no sung',tx,re.I)
        print('  ',pk,'|',tx[max(0,m.start()-60):m.end()+60].replace('\n',' ')); k+=1
        if k>=17: break
