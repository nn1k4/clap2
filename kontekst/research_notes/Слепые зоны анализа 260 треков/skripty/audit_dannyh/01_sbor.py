#!/usr/bin/env python3
# Сбор сырья по 260 трекам в один pickle. Только чтение clap2.
import json,os,csv,pickle,re,sys,glob
B='baza'
R='Вкус Laimis по 260 трекам/ranking_260.csv'
rows=list(csv.DictReader(open(R,encoding='utf-8-sig')))
def jl(p):
    try: return json.load(open(p,encoding='utf-8'))
    except FileNotFoundError: return None
    except Exception as e: return {'_ERR':repr(e)[:200]}
def txt(p):
    try: return open(p,encoding='utf-8',errors='replace').read()
    except FileNotFoundError: return None
out={}
for i,r in enumerate(rows):
    pk=r['papka']; d=f'{B}/{pk}'
    t={'row':r,'exists':os.path.isdir(d)}
    if not t['exists']: out[pk]=t; continue
    # дерево файлов (2 уровня) с размерами
    tree={}
    for root,dirs,files in os.walk(d):
        rel=os.path.relpath(root,d)
        depth=0 if rel=='.' else rel.count('/')+1
        if depth>=2: dirs[:]=[]
        if rel.startswith('_tmp') or rel.startswith('yue2/') : dirs[:]=[]
        for f in files:
            p=os.path.join(root,f)
            try: tree[os.path.normpath(os.path.join(rel,f))]=os.path.getsize(p)
            except OSError: pass
    t['tree']=tree
    t['shagi']={os.path.basename(p)[:-5]:jl(p) for p in glob.glob(d+'/.shagi/*.json')}
    for n in ['SVODKA','istochnik','stemy','opisanie','dvizhenie','melodicheskaya_logika','pereklichka','pianino_i_sloi','sverka_not','full_analysis']:
        t[n]=jl(f'{d}/{n}.json')
    fa=t['full_analysis']
    if isinstance(fa,dict):
        for k,v in fa.items():
            if isinstance(v,dict):
                # выбросить тяжёлое
                al=v.get('структура_allin1')
                if isinstance(al,dict):
                    al['n_beats']=len(al.get('beats') or []); al['n_downbeats']=len(al.get('downbeats') or [])
                    bp=al.get('beat_positions') or []
                    al['max_beat_pos']=max(bp) if bp else None
                    for kk in ['beats','downbeats','beat_positions']: al.pop(kk,None)
    t['puls']=txt(f'{d}/puls_i_roli.txt')
    t['flam']={}
    for p in glob.glob(d+'/flamingo/*.json'):
        t['flam'][os.path.basename(p)]=jl(p)
    t['flam_files']=sorted(os.listdir(d+'/flamingo')) if os.path.isdir(d+'/flamingo') else None
    t['gem']={n:txt(f'{d}/gemini/{n}') for n in ['out_t0.txt','out_t0.5.txt']}
    t['gem_model']=jl(f'{d}/gemini/MODEL.json')
    t['ss2_svodka']=jl(f'{d}/sheetsage2/SVODKA.json')
    if isinstance(t['ss2_svodka'],dict): t['ss2_svodka'].pop('первые_события',None)
    for n in ['key.lab','structure.lab','beat.lab','downbeat.lab','chord.lab']:
        t['ss2_'+n]=txt(f'{d}/sheetsage2/{n}')
    t['params']=jl(f'{d}/yue2_chernovik/PARAMS.json')
    t['poisk']=jl(f'{d}/partitura/POISK.json')
    t['annot']=txt(f'{d}/ANNOTACIYA.md')
    # логи: только счёт строк-ошибок
    for ln in ['progon.log','progon_kaggle.log']:
        s=txt(f'{d}/{ln}')
        if s is None: t[ln]=None; continue
        lines=s.split('\n')
        err=[l[:300] for l in lines if re.search(r'Traceback|Error|ОШИБКА|oshibka|CUDA out of memory|Killed|✗|No such file|timed out|Timeout',l) and 'onnxruntime is not built' not in l]
        t[ln]={'size':len(s),'n_lines':len(lines),'n_err':len(err),'err':err[:40],
               'cmds':[l[:200] for l in lines if l.startswith('### /') or l.startswith('### python') or l.startswith('### uv')]}
    out[pk]=t
    if i%20==0: print(i,pk,file=sys.stderr,flush=True)
pickle.dump(out,open('syr.pkl','wb'))
print(len(out),sum(1 for v in out.values() if v['exists']))
