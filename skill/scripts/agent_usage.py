#!/usr/bin/env python3
"""Local Codex session reporting. Explicit attribution; never emits transcript content."""
import argparse
import json
import os
from pathlib import Path
import re
import sys
from datetime import datetime, timezone

FIELDS=('input_tokens','cached_input_tokens','output_tokens','reasoning_output_tokens')
ID=re.compile(r'[A-Za-z0-9_-]{1,100}\Z')
UUID=re.compile(r'[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}\Z')
def safe(s): return isinstance(s,str) and bool(ID.fullmatch(s))
def load(p): return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def paths(home):
    return [p for d in ('sessions','archived_sessions') for p in (home/d).rglob('rollout-*.jsonl') if p.is_file()]
def header(p):
    with p.open(encoding='utf-8-sig') as f: r=json.loads(f.readline())
    if r.get('type')!='session_meta': return {}
    return r.get('payload') or {}
def session_id(p,meta):
    sid=meta.get('id')
    if isinstance(sid,str) and UUID.fullmatch(sid): return sid
    m=re.search(r'([0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12})\.jsonl$',p.name)
    return m.group(1) if m else None

def scan(p):
    latest=None; peak=0; malformed=0; resets=0; updates=0; calls=0; chars=0; compact=0; models=set(); efforts=set(); largest=[]; missing=0
    with p.open(encoding='utf-8-sig',errors='replace') as f:
        for n,line in enumerate(f,1):
            try: r=json.loads(line); q=r.get('payload') or {}; typ=r.get('type'); kind=q.get('type')
            except (ValueError,AttributeError): malformed+=1; continue
            if typ=='turn_context':
                if safe(q.get('model')): models.add(q['model'])
                e=q.get('effort') or q.get('reasoning_effort')
                if safe(e): efforts.add(e)
            if typ=='compacted': compact+=1
            if typ=='event_msg' and kind=='token_count':
                info=q.get('info') or {}; cur=info.get('total_token_usage'); last=info.get('last_token_usage') or {}
                v=last.get('input_tokens'); peak=max(peak,v) if isinstance(v,int) and v>=0 else peak
                if not isinstance(cur,dict) or not all(type(cur.get(k)) is int and cur[k]>=0 for k in FIELDS[:3]): missing+=1; continue
                c={k:cur.get(k) if type(cur.get(k)) is int and cur[k]>=0 else None for k in FIELDS}
                if c['cached_input_tokens']>c['input_tokens']: missing+=1; continue
                if latest and any(c[k] is not None and latest[k] is not None and c[k]<latest[k] for k in FIELDS): resets+=1
                if c!=latest: updates+=1; latest=c
            if typ=='response_item' and kind in ('function_call','custom_tool_call'): calls+=1
            if typ=='response_item' and kind in ('function_call_output','custom_tool_call_output'):
                out=q.get('output',''); size=len(out if isinstance(out,str) else json.dumps(out)); chars+=size
                largest.append((size,n)); largest=sorted(largest,reverse=True)[:3]
    return {'counters':latest,'peak_request_input':peak,'counter_updates':updates,'resets':resets,'malformed':malformed,'missing_counter_updates':missing,'calls':calls,'result_chars':chars,'compact_records':compact,'models':sorted(models),'efforts':sorted(efforts),'largest_results':largest}

def delta(row,old):
    if not row['counters'] or row['resets'] or row['malformed'] or row['missing_counter_updates']: return None
    if old is not None and (not old.get('counters') or old.get('resets') or old.get('malformed') or old.get('missing_counter_updates')): return None
    a=row['counters']; b=old['counters'] if old else dict.fromkeys(FIELDS,0)
    v={k:a[k]-b[k] if a[k] is not None and b[k] is not None else None for k in FIELDS}
    if any(x is not None and x<0 for x in v.values()) or v['cached_input_tokens']>v['input_tokens']: return None
    v['uncached_input_tokens']=v['input_tokens']-v['cached_input_tokens']; v['total_input_output']=v['input_tokens']+v['output_tokens']; return v

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--home',type=Path,default=Path(os.environ.get('CODEX_HOME') or Path.home()/'.codex'))
    sub=p.add_subparsers(dest='action',required=True)
    d=sub.add_parser('discover'); d.add_argument('--root',required=True,type=Path); d.add_argument('--scan',type=int,default=100)
    r=sub.add_parser('report'); r.add_argument('--manifest',required=True,type=Path); r.add_argument('--baseline',type=Path); r.add_argument('--out',type=Path)
    a=p.parse_args(); ps=paths(a.home)
    if a.action=='discover':
        root=os.path.normcase(str(a.root.resolve())); print('Candidate sessions only; cwd is not proof of parent/worker association.')
        for path in sorted(ps,key=lambda x:x.stat().st_mtime,reverse=True)[:max(0,a.scan)]:
            try:
                m=header(path); cwd=m.get('cwd'); sid=session_id(path,m)
                if sid and cwd and os.path.normcase(str(Path(cwd).resolve()))==root: print(sid)
            except (OSError,ValueError,AttributeError): continue
        return 0
    manifest=load(a.manifest); entries=manifest['sessions']; seen=set(); rows=[]; baseline={}; sum_rows=[]; reasons=[]
    if a.baseline:
        br=load(a.baseline)
        if br.get('schema')!=1: raise ValueError('unsupported baseline')
        baseline={x['session_id']:x for x in br['sessions']}
    for ent in entries:
        sid=ent['session_id']; role=ent['role']; task=ent['task']
        if not UUID.fullmatch(sid) or not safe(role) or not safe(task) or sid in seen: raise ValueError('invalid or duplicate entry')
        seen.add(sid); matches=[x for x in ps if x.name.endswith(sid+'.jsonl')]
        row={'session_id':sid,'role':role,'task':task,'exclusive':ent.get('exclusive') is True}
        if len(matches)!=1:
            row['status']='missing' if not matches else 'ambiguous'; reasons.append(sid+': '+row['status']); rows.append(row); continue
        try:
            meta=header(matches[0]); mid=session_id(matches[0],meta)
            if mid!=sid: raise ValueError('session id mismatch')
            row.update(scan(matches[0])); row['status']='recorded'
        except (OSError,ValueError,TypeError,AttributeError): row['status']='unreadable'; reasons.append(sid+': unreadable'); rows.append(row); continue
        old=baseline.get(sid)
        if a.baseline and old is None and ent.get('new_since_baseline') is not True:
            v=None
        else: v=delta(row,old)
        row['interval']=v; rows.append(row)
        # Exclusive is a human/lead verification of no overlapping/forked histories,
        # including whether lead counters include workers. No automatic assumption.
        if row['exclusive'] and v is not None and (not old or old.get('exclusive') is True): sum_rows.append(v)
        else: reasons.append(sid+': unverified exclusivity or incomplete interval')
    if not entries: reasons.append('empty manifest')
    if set(baseline)-seen: reasons.append('baseline contains sessions omitted from current manifest')
    if manifest.get('complete') is not True: reasons.append('manifest completeness not attested; unrecorded workers may exist')
    aggregate=None
    if not reasons:
        aggregate={k:sum(x[k] for x in sum_rows) if all(x[k] is not None for x in sum_rows) else None for k in sum_rows[0]}
    report={'schema':1,'utc':datetime.now(timezone.utc).isoformat(),'interval_kind':'since baseline' if a.baseline else 'recorded lifetime (may include inherited history)','sessions':rows,'aggregate':aggregate,'aggregate_blockers':reasons}
    for row in rows:
        print(row['role'],row['task'],row['session_id'],row['status'])
        if row['status']=='recorded':
            print('  models:',','.join(row['models']) or 'unknown','efforts:',','.join(row['efforts']) or 'unknown','peak:',row['peak_request_input'],'calls:',row['calls'],'result_chars:',row['result_chars'])
            print('  interval:',json.dumps(row['interval'])); print('  largest result chars/line:',row['largest_results'],'resets:',row['resets'],'malformed:',row['malformed'])
    print('Aggregate:',json.dumps(aggregate)); print('Aggregate blockers:', '; '.join(reasons) or 'none (based on supplied exclusivity attestations)')
    print('Local best-effort counters; not billing, quota, or proof of independent histories. No transcript text emitted.')
    if a.out:
        with a.out.open('x',encoding='utf-8') as f: json.dump(report,f,indent=2); f.write('\n')
    return 0
if __name__=='__main__':
    try: sys.exit(main())
    except (OSError,ValueError,KeyError,TypeError,AttributeError) as e: print('Error:',type(e).__name__,file=sys.stderr); sys.exit(2)
