#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Инструменты канонической БД favorites_master.jsonl (JSON Lines, одна запись = трек).
# Задача: инкрементально дополнять записи и ЗАДНИМ ЧИСЛОМ добавлять новые параметры
# по всем уже обработанным трекам (backfill), не теряя прежние поля.
import json, sys, os

def load(path):
    if not os.path.exists(path): return []
    return [json.loads(l) for l in open(path,encoding='utf-8') if l.strip()]

def save(path, recs):
    with open(path,'w',encoding='utf-8') as f:
        for r in recs: f.write(json.dumps(r,ensure_ascii=False)+"\n")

def _mark_present(rec, group):
    pres=set(rec.get('params_present',[])); pend=[p for p in rec.get('params_pending',[]) if not p.startswith(group)]
    pres.add(group if group.endswith('*') else group+'*')
    rec['params_present']=sorted(pres); rec['params_pending']=pend

def upsert(path, match_key, match_val, fields, group=None):
    """Слить fields в запись, где rec[match_key]==match_val (создать, если нет)."""
    recs=load(path); found=None
    for r in recs:
        if str(r.get(match_key))==str(match_val): found=r; break
    if found is None:
        found={match_key:match_val}; recs.append(found)
    found.update(fields)
    if group: _mark_present(found, group)
    save(path, recs); return found

def backfill(path, group, compute_fn, force=False):
    """Для КАЖДОЙ записи, где group ещё pending (или force), вызвать compute_fn(rec)->dict|None
    и слить результат. Так новый параметр добавляется ко всем уже обработанным трекам."""
    recs=load(path); n=0
    for r in recs:
        pend=any(p.startswith(group) for p in r.get('params_pending',[]))
        if not (force or pend): continue
        try:
            res=compute_fn(r)
        except Exception as e:
            res={f"{group}_error":str(e)[:120]}
        if res:
            r.update(res); _mark_present(r, group); n+=1
    save(path, recs); return n

if __name__=='__main__':
    # CLI: db_tools.py stats <file>
    if len(sys.argv)>=3 and sys.argv[1]=='stats':
        recs=load(sys.argv[2])
        print(f"записей: {len(recs)}")
        pend={}
        for r in recs:
            for p in r.get('params_pending',[]): pend[p]=pend.get(p,0)+1
        print("pending по группам:", pend)
        if recs: print("верхних ключей в записи 1:", len(recs[0]))
