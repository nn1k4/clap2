import json,os,collections,glob
s=json.load(open('SPISOK.json'))[:260]
C=collections.Counter; null=C(); have=C(); shagi=C(); files=C(); n=0
P=[]
for t in s:
    p=t['papka']
    if not os.path.isdir(p): files['NO_DIR']+=1; continue
    n+=1
    for f in ['SVODKA.json','full_analysis.json','opisanie.json','stemy.json','dvizhenie.json','melodicheskaya_logika.json','pereklichka.json','pianino_i_sloi.json','sverka_not.json','puls_i_roli.txt','ANNOTACIYA.md','gemini/out_t0.txt','flamingo/standart_music_flamingo.json','flamingo/standart_audio_flamingo_next.json','flamingo/VOPROSY_SVERKA.md','muscriptor/vokal_large.mid','muscriptor/smes_large.mid','sheetsage2/score.abc','crepe/melodiya.mid','partitura/POISK.json','yue2_chernovik/score.abc','yue2_chernovik/PARAMS.json']:
        if os.path.exists(os.path.join(p,f)): files[f]+=1
    try: d=json.load(open(p+'/SVODKA.json'))
    except Exception as e: files['svodka_err']+=1; continue
    for k,v in d.get('shagi',{}).items(): shagi[(k,v)]+=1
    pr=d.get('priznaki',{}); P.append((p,pr))
    for k,v in pr.items():
        have[k]+=1
        if v is None or v=='' or v==[] : null[k]+=1
print('n dirs',n, dict(files))
print('SHAGI'); 
for k,v in sorted(shagi.items()): print(' ',k,v)
print('PRIZNAKI keys',len(have))
for k in have: print(f'  {k}: have {have[k]} null {null[k]}')
json.dump(P,open('P.json','w'),ensure_ascii=False)
