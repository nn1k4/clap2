#!/usr/bin/env python3
# Покрытие: слои, пустые поля, худшие треки, измерение времени. Читает syr.pkl (01_sbor.py).
import pickle,collections as C,json,re,csv
D=pickle.load(open('syr.pkl','rb'))
N=len(D)
def emp(v): return v is None or v==[] or v=={} or v==''
print('== A. пустые признаки SVODKA по трекам')
nul=C.Counter(); miss=C.Counter(); per={}
allk=set(k for t in D.values() for k in t['SVODKA']['priznaki'])
for pk,t in D.items():
    p=t['SVODKA']['priznaki']; e=[k for k in allk if k not in p or emp(p[k])]
    per[pk]=e
    for k in allk:
        if k not in p: miss[k]+=1
        elif emp(p[k]): nul[k]+=1
for k in sorted(allk,key=lambda k:-(nul[k]+miss[k])):
    if nul[k]+miss[k]: print(f'{k}\tпусто {nul[k]}\tнет ключа {miss[k]}')
g=[t for t in D.values() if t['SVODKA']['priznaki']['est_golos']]
print('с голосом',len(g),'без',N-len(g))
# пустые у треков С голосом
print('-- пусто среди 208 с голосом')
for k in sorted(allk):
    n=sum(1 for t in g if k not in t['SVODKA']['priznaki'] or emp(t['SVODKA']['priznaki'][k]))
    if n and k!='golos_priznaki': print(k,n)
print('== B. содержательная пустота слоёв')
r=C.Counter(); bad=C.defaultdict(list)
for pk,t in D.items():
    p=t['SVODKA']['priznaki']; fa=t['full_analysis']['trek.wav']
    def b(name): r[name]+=1; bad[pk].append(name)
    sl=fa['librosa_слух_живость_брак_математика']
    if emp(sl.get('слух')) or emp((sl.get('слух') or {}).get('theme')): b('fa: блок «слух» librosa пуст')
    if fa.get('_детектор_молчащих_падений'): r['fa: детектор молчащих падений непуст']+=1
    al=fa['структура_allin1']
    if emp(al.get('segments')): b('allin1: нет сегментов')
    if not al.get('n_beats'): b('allin1: нет долей')
    if emp(t['ss2_structure.lab']) : b('ss2: structure.lab пуст')
    if emp(t['ss2_key.lab']): b('ss2: key.lab пуст')
    if p['mel_not']<50: b('мелодия <50 нот')
    if p['ss_akkordov']<10: b('ss2: аккордов <10')
    for n in ['standart_music_flamingo.json','standart_audio_flamingo_next.json']:
        f=t['flam'][n]; tx=f.get('trek') or ''
        if len(tx)<500: b('flamingo: текст <500 зн. '+n[9:14])
    if p['est_golos']:
        for n in ['out_t0.txt','out_t0.5.txt']:
            gt=t['gem'][n] or ''
            nf=len(re.findall(r'^\[\d+:\d+',gt,re.M))
            if nf==0: b('gemini: 0 фраз '+n)
            elif nf<5: b('gemini: <5 фраз '+n)
        if emp(p.get('voc_vibrato_Gc')): b('вибрато не измерено')
        if 'pk_разделимость' not in p or emp(p.get('pk_разделимость')): b('перекличка пуста при голосе')
    else:
        b('нет голоса: crepe/muscriptor_vokal/gemini пропущены по построению')
    sv=t['sverka_not']
    if not sv['partitury']: r['нет партитуры из сети']+=1
    if emp(p.get('soglasie_svidetelej_max_proc')): b('согласие свидетелей не посчитано')
    if emp(p.get('ss_oboroty_3')): b('ss2: нет оборотов')
    if t['annot'] is None: r['нет ANNOTACIYA.md']+=1
    if 'flamingo_voprosy' not in t['shagi']: r['нет шага flamingo_voprosy']+=1
    if 'poisk_partitury' not in t['shagi']: r['нет отметки шага poisk_partitury']+=1
    if t['progon_kaggle.log'] is None: r['нет progon_kaggle.log (считан дома)']+=1
    if 'ISTOCHNIK.md' not in ' '.join(t['tree']): r['нет partitura/ISTOCHNIK.md']+=1
for k,v in r.most_common(): print(f'{v}\t{100*v/N:.1f}%\t{k}')
print(C.Counter((t['poisk'] or {}).get('status') for t in D.values()))
print('== C. худшие по покрытию (число пустых признаков SVODKA + содержательных дыр)')
sc=sorted(D,key=lambda pk:-(len(per[pk])+3*len([x for x in bad[pk] if not x.startswith('нет голоса')])))
w=csv.writer(open('pokrytie_po_trekam.csv','w',encoding='utf-8-sig',newline=''))
w.writerow(['papka','est_golos','pustyh_priznakov_svodki','dyry','doverie_melodii'])
for pk in sc:
    p=D[pk]['SVODKA']['priznaki']
    w.writerow([pk,p['est_golos'],len(per[pk]),'; '.join(bad[pk]),p['doverie_melodii']])
for pk in sc[:25]:
    print(pk,D[pk]['SVODKA']['priznaki']['est_golos'],len(per[pk]),[x for x in bad[pk] if not x.startswith('нет голоса')])
print('распределение числа пустых признаков',sorted(C.Counter(len(v) for v in per.values()).items()))
print('== D. логи')
ke=C.Counter(); 
for pk,t in D.items():
    for ln in ['progon.log','progon_kaggle.log']:
        L=t[ln]
        if L:
            real=[e for e in L['err'] if not re.search(r'libcu|libnvrtc|dso_loader|onnxruntime',e)]
            if real: ke[ln]+=1; 
            for e in real: ke[(ln,re.sub(r'\d+','N',e[:60]))]+=1
for k,v in sorted(ke.items(),key=lambda x:-x[1])[:25]: print(v,k)
print('== E. измерение времени')
tm=C.Counter()
import statistics as S
nseg=[];nss=[];ngem=[];nwin=[]
for pk,t in D.items():
    fa=t['full_analysis']['trek.wav']; p=t['SVODKA']['priznaki']
    seg=[s for s in fa['структура_allin1'].get('segments') or [] if s['end']-s['start']>1]
    nseg.append(len(seg))
    if len(seg)>=3: tm['allin1: карта секций ≥3']+=1
    ss=[l for l in (t['ss2_structure.lab'] or '').strip().split('\n') if l]
    nss.append(len(ss))
    if len(ss)>=3: tm['ss2: карта секций ≥3']+=1
    if len(ss)<=1: tm['ss2: одна секция на весь трек']+=1
    dv=t['dvizhenie']
    if dv and len(dv['smes'].get('gromkost_db_okna') or [])>=5: tm['dvizhenie: громкость по окнам 10 с']+=1
    if dv and dv.get('stemy'): tm['dvizhenie: громкость/атаки по стемам по окнам']+=1
    nwin.append(len(dv['smes']['gromkost_db_okna']))
    if fa['тональность_5_профилей'].get('тональность_по_сегментам'): tm['тональность по сегментам']+=1
    if fa['тональность_5_профилей'].get('аккорды_отрезки'): tm['аккорды с временем (hpcp)']+=1
    if (t['ss2_chord.lab'] or '').strip(): tm['аккорды с временем (ss2)']+=1
    for n in ['out_t0.txt']:
        k=len(re.findall(r'^\[\d+:\d+',t['gem'][n] or '',re.M))
        if k>=5: tm['gemini: фразы с временем ≥5']+=1
        if p['est_golos']: ngem.append(k)
    for n,lab in [('standart_music_flamingo.json','MF'),('standart_audio_flamingo_next.json','AFN')]:
        tx=t['flam'][n]['trek']
        k=len(re.findall(r'\b\d{1,2}:\d{2}\b',tx))+len(re.findall(r'\b\d+(?:\.\d+)?\s*(?:s|sec|seconds)\b(?! \()',tx))
        k2=len(re.findall(r'\b\d{1,2}:\d{2}\b',tx))
        if k2>=1: tm[f'flamingo {lab}: есть хоть одна метка мм:сс']+=1
        if k2>=3: tm[f'flamingo {lab}: ≥3 меток мм:сс']+=1
    # событие "вход инструмента" как поле
    keys=json.dumps(list(dv.keys()))+json.dumps(list(p.keys()))
    if re.search(r'vhod|вход|entry',keys): tm['поле «вход инструмента»']+=1
for k,v in tm.most_common(): print(f'{v}\t{100*v/N:.1f}%\t{k}')
print('поле «вход инструмента» у', tm['поле «вход инструмента»'])
q=lambda a:(min(a),S.median(a),max(a))
print('allin1 сегм >1с min/med/max',q(nseg),'ss2 секций',q(nss),'gemini фраз (208)',q(ngem),'окон dvizhenie',q(nwin))
tk=[k for k in allk if re.search(r'kulmin|pik|okna|forma|segment',k)]
print('признаки SVODKA со временем:',tk, 'всего признаков',len(allk))
