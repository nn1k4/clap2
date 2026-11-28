import json,os,collections,re,glob
P=json.load(open('P.json'))
C=collections.Counter
fl=C()
for p,r in P:
    d=json.load(open(p+'/yue2_chernovik/PARAMS.json'))
    for f in d.get('flagi',[]):
        fl[re.sub(r'[\d.,]+','N',f)[:55]]+=1
print('FLAGI types'); [print('  ',v,k) for k,v in fl.most_common(14)]
names=[p for p,r in P]
def find(s): return [n for n in names if s in n]
print(find('libera'),find('swingle'),find('laibach'),find('bj'),find('aurora'),find('prizeman'))
d=json.load(open('0048_era_divano/stemy.json')); print('STEMY',json.dumps(d,ensure_ascii=False)[:1500])
sel=['0048_era_divano',find('swingle')[0],'1287_paul_mauriat_alla_figaro','1797_my_army_of_lovers']+find('libera')[:1]+find('laibach')[:1]+find('come_to_me')[:1]
for p in sel:
    r=dict(P)[p]; print('\n=========',p)
    print('KEY', {k:r[k] for k in ['dlitelnost_s','fa_bpm_setki','fa_bpm_felt','fa_tonika','fa_lad','ss_tonalnost','est_golos','ess_gender','voc_registr','voc_f0_mediana_Gc','voc_vibrato_Gc','voc_vibrato_dolya_not','voc_polifoniya','ps_многоголосие','ps_доля_3плюс_%','ps_piano_доля_%','st6_bass','st6_other','st6_piano','st6_guitar','st6_vocals','st_vokal_uvr','ess_instrumenty','mus_programmy','doverie_melodii','soglasie_svidetelej_max_proc','ps_ширина_стерео_дБ']})
    for f in ['opisanie.json','pereklichka.json','pianino_i_sloi.json','melodicheskaya_logika.json','dvizhenie.json']:
        try: print(f, open(p+'/'+f).read()[:1300].replace('\n',' '))
        except Exception as e: print(f,'ERR',e)
    print('PULS', open(p+'/puls_i_roli.txt').read()[:700])
    for f in ['flamingo/standart_audio_flamingo_next.json','flamingo/standart_music_flamingo.json']:
        try:
            j=json.load(open(p+'/'+f)); print(f, json.dumps(j,ensure_ascii=False)[:1400])
        except Exception as e: print(f,'ERR',e)
    try: print('GEMINI', open(p+'/gemini/out_t0.txt').read()[:400])
    except: print('GEMINI none')
