# -*- coding: utf-8 -*-
"""Слова Flamingo (две модели) и Gemini: что чаще в BoB. Документная частота, точный Фишер."""
import json,re,collections,pandas as pd,numpy as np
from scipy.stats import fisher_exact
d=pd.read_csv('vse_priznaki.csv',encoding='utf-8-sig'); T=json.load(open('teksty.json'))
PROMPT=set('genre subgenre tempo bpm key modal shifts instrumentation prominence vocal forces layers singers children women men solo choir straight tone vibrato voices interact structure section reverb production character'.split())
STOP=set('the a an and of in to with is are it its this that as by for on at from into or but while which their there be has have not no than then also both each more most very over under through across between about only like such these those them they he she his her was were been being can may will would should could does do did so if when where what who whom how all any some other another one two three four first second third per via'.split())
def toks(s): return re.findall(r"[a-z][a-z\-']+",s.lower().replace('‑','-'))
def grams(s):
    w=toks(s); out=set(w)
    out|={' '.join(w[i:i+2]) for i in range(len(w)-1) if w[i] not in STOP and w[i+1] not in STOP}
    out|={' '.join(w[i:i+3]) for i in range(len(w)-2) if w[i] not in STOP and w[i+2] not in STOP}
    return out
bob=set(d[d.gruppa=='BoB'].papka); ost=set(d[d.gruppa!='BoB'].papka); ru=set(d[d.gruppa=='ruchn'].papka)
D={m:{p:grams(T[p].get(m,'')) for p in d.papka} for m in ['mf','afn']}
both={p:D['mf'][p]&D['afn'][p] for p in d.papka}; anyb={p:D['mf'][p]|D['afn'][p] for p in d.papka}
art=d.set_index('papka').artist.to_dict()
def mine(docs,name,minb=5,top=70):
    c=collections.Counter(); cb=collections.Counter(); ca=collections.defaultdict(set)
    for p,g in docs.items():
        for t in g:
            c[t]+=1
            if p in bob: cb[t]+=1; ca[t].add(art[p])
    R=[]
    for t,nb in cb.items():
        if nb<minb or t in STOP or len(t)<4: continue
        no=c[t]-nb; o,pv=fisher_exact([[nb,30-nb],[no,227-no]])
        R.append((t,nb,len(ca[t]),no,round(100*nb/30),round(100*no/227),round(o,2),pv))
    R=pd.DataFrame(R,columns=['термин','BoB','арт_BoB','ост','BoB%','ост%','OR','p']).sort_values('p')
    R.to_csv('slova_'+name+'.csv',index=False,encoding='utf-8-sig')
    print('\n=====',name,'терминов проверено',len(R)); print('--- чаще в BoB'); print(R[R.OR>1].head(top).to_string(index=False)); print('--- реже в BoB'); print(R[R.OR<1].head(25).to_string(index=False))
    return c,cb
c,cb=mine(both,'obe_modeli',5,60); c2,cb2=mine(anyb,'lyubaya_model',8,60)
# редкие в BoB: частые в остальных, почти отсутствуют в BoB
R=[]
for t,n in c2.items():
    nb=cb2.get(t,0); no=n-nb
    if no>=45 and len(t)>3 and t not in STOP:
        o,pv=fisher_exact([[nb,30-nb],[no,227-no]])
        if pv<0.05 and nb/30<no/227: R.append((t,nb,no,round(100*nb/30),round(100*no/227),pv))
print('\n===== анти-слова (любая модель; частые у остальных, редкие в BoB)'); print(pd.DataFrame(R,columns=['термин','BoB','ост','BoB%','ост%','p']).sort_values('p').head(60).to_string(index=False))
# курируемый словарь: доля треков, где термин назван хотя бы одной моделью / обеими
LEX={'boy/child voice':r'\bboy|\bchild|treble|children','choir/choral':r'choir|choral|chorus of voices|satb','soprano':r'soprano','mezzo/alto':r'mezzo|\balto\b|contralto','tenor/baritone':r'tenor|baritone','straight tone':r'straight[- ]tone','vibrato (есть, не отрицание)':r'(?<!no )(?<!without )(?<!minimal )vibrato','breathy':r'breath','whisper':r'whisper','ethereal':r'ethereal','pure/clear voice':r'\bpure\b|crystal','operatic/classical':r'operatic|classically trained|bel canto|\bopera\b','chant':r'chant','latin':r'\blatin\b','wordless/vocalise':r'wordless|vocalise|vocalis|scat|\booh|\baah','unison':r'unison','call-and-response':r'call[- ]and[- ]response|antiphon','harmonies':r'harmon(y|ies) (vocals|stack)|stacked harmon|vocal harmon','strings':r'\bstrings?\b|violin|cello|viola','harp':r'\bharp\b','harpsichord':r'harpsichord','piano':r'\bpiano\b','organ':r'\borgan\b','flute/woodwind':r'flute|woodwind|oboe|clarinet|recorder','brass':r'brass|trumpet|horn','synth pad':r'\bpads?\b','arpeggio':r'arpeggi','acoustic guitar':r'acoustic guitar','electric guitar':r'electric guitar','drum machine':r'drum machine|808|909|programmed drum','four-on-the-floor':r'four[- ]on[- ]the[- ]floor','no drums/percussion':r'no (drums|percussion)|without (drums|percussion)|absence of (drums|percussion)|drumless|beatless','sparse percussion':r'sparse percussion|minimal percussion|subtle percussion|soft percussion','timpani/orch perc':r'timpani|cymbal swell|orchestral percussion','bells/chimes':r'\bbells?\b|chime|glockenspiel|celesta','cathedral/church':r'cathedral|church|chapel|sacred','hall reverb':r'hall reverb|concert hall|large hall','plate/gated':r'plate reverb|gated','lush':r'\blush\b','warm':r'\bwarm','dark':r'\bdark','bright':r'\bbright','crescendo/swell/build':r'crescendo|swell|builds? (up|gradually|to)|gradual build','climax':r'climax|climactic','fade':r'fade[- ]?out|fades out','orchestral':r'orchestra','cinematic':r'cinematic|film score|soundtrack','baroque/classical genre':r'baroque|classical crossover|neoclassical|neo-classical','new age':r'new[- ]age','ambient':r'ambient','synth-pop':r'synth[- ]?pop','disco/dance':r'disco|dance[- ]pop|house|edm','trip hop/downtempo':r'trip[- ]hop|downtempo','waltz/3-4/6-8':r'waltz|3/4|6/8|12/8|triple','rubato/free':r'rubato|free[- ]meter|free time|unmetered','legato':r'legato','melisma':r'melisma','staccato/pizzicato':r'staccato|pizzicato','solemn/reverent':r'solemn|reverent|devotional|prayer','melancholic':r'melanchol','uplifting/hopeful':r'uplifting|hopeful|triumphant|majestic','intimate':r'intimate','hypnotic':r'hypnotic','groove':r'groov','bassline':r'bass ?line|synth bass','compression/punchy':r'punchy|compress|side-?chain','lo-fi/vintage/analog':r'lo-?fi|vintage|analog|tape'}
rows=[]
for k,rx in LEX.items():
    r=re.compile(rx)
    h={m:{p:bool(r.search(T[p].get(m,'').lower())) for p in d.papka} for m in ['mf','afn']}
    def cnt(S,f): return sum(f(h['mf'][p],h['afn'][p]) for p in S)
    a1=cnt(bob,lambda x,y:x or y); o1=cnt(ost,lambda x,y:x or y); a2=cnt(bob,lambda x,y:x and y); o2=cnt(ost,lambda x,y:x and y); r1=cnt(ru,lambda x,y:x or y)
    p1=fisher_exact([[a1,30-a1],[o1,227-o1]])[1]; p2=fisher_exact([[a2,30-a2],[o2,227-o2]])[1]
    rows.append((k,f'{a1} ({100*a1//30}%)',f'{r1} ({100*r1//114}%)',f'{o1} ({100*o1//227}%)',round(p1,4),f'{a2} ({100*a2//30}%)',f'{o2} ({100*o2//227}%)',round(p2,4)))
L=pd.DataFrame(rows,columns=['словарь','BoB любая','ручн любая','ост любая','p','BoB обе','ост обе','p_обе']); L.to_csv('slovar_flamingo.csv',index=False,encoding='utf-8-sig'); print('\n===== курируемый словарь'); print(L.to_string(index=False))
