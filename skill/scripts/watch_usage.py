#!/usr/bin/env python3
"""Opt-in local background telemetry, no model calls, no automatic configuration changes."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from datetime import datetime, timezone
from agent_usage import paths, UUID, load

SCRIPT=Path(__file__).with_name('agent_usage.py')
def now(): return datetime.now(timezone.utc).isoformat()
def atomic(path,data):
    tmp=path.with_name(path.name+'.tmp-'+str(os.getpid()))
    with tmp.open('w',encoding='utf-8') as f: json.dump(data,f,indent=2); f.write('\n')
    os.replace(tmp,path)
def status_file(state): return state/'status.json'
def summary(report,threshold):
    rows=[]; flags=[]
    for r in report['sessions']:
        role=r['role']; task=r['task']; name=role+'/'+task; v=r.get('interval'); peak=r.get('peak_request_input')
        rows.append({'role':role,'task':task,'status':r['status'],'interval':v,'peak_request_input':peak,'calls':r.get('calls'),'models':r.get('models'),'efforts':r.get('efforts')})
        if v is None: flags.append(name+': incomplete or ambiguous counters')
        if peak is not None and peak>=threshold: flags.append(name+': recorded peak reached review threshold; preserve state and inspect large results')
        if r.get('result_chars',0)>100000: flags.append(name+': large cumulative tool output; inspect targeted results')
    if report['aggregate'] is None: flags.append('Combined total unavailable: verify mapping and non-overlap')
    return {'utc':report['utc'],'interval_kind':report['interval_kind'],'agents':rows,'aggregate':report['aggregate'],'feedback':flags}

def sample(args,last):
    raw=args.manifest.read_bytes(); manifest=json.loads(raw.decode('utf-8-sig'))
    ids=[e['session_id'] for e in manifest['sessions']]
    if not all(UUID.fullmatch(x) for x in ids): raise ValueError('invalid session ID')
    if len(ids)!=len(set(ids)): raise ValueError('duplicate sessions')
    meta=[]
    for path in paths(args.home):
        if not any(path.name.endswith(x+'.jsonl') for x in ids): continue
        s=path.stat(); meta.append((str(path),s.st_size,s.st_mtime_ns))
        if s.st_size>args.max_mib*1024*1024: raise ValueError('session exceeds scan budget; use explicit report or raise --max-mib')
    signature=(raw,tuple(sorted(meta)),args.baseline.read_bytes() if args.baseline else None)
    if signature==last: return last
    # Use the same conservative attribution/delta logic as the on-demand reporter.
    temp=args.state/('sample-'+str(time.time_ns())+'.json')
    command=[sys.executable,str(SCRIPT),'--home',str(args.home),'report','--manifest',str(args.manifest),'--out',str(temp)]
    if args.baseline: command+=['--baseline',str(args.baseline)]
    try:
        res=subprocess.run(command,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=max(10,args.interval),check=False)
        if res.returncode: raise ValueError('report failed; inspect manifest and logs locally')
        report=load(temp); atomic(args.state/'latest.json',report); atomic(args.state/'summary.json',summary(report,args.peak_threshold))
    finally: temp.unlink(missing_ok=True)
    return signature

def worker(a):
    # A unique lock is never silently reclaimed. Stop by sentinel, not by killing a reused PID.
    a.state.mkdir(parents=True,exist_ok=True); lock=a.state/'monitor.lock'; stop=a.state/'stop.request'
    with lock.open('x',encoding='ascii') as f: f.write(str(os.getpid()))
    if stop.exists(): lock.unlink(); raise ValueError('stop request already present; clear only after previous monitor stopped')
    start=time.monotonic(); last=None; state={'pid':os.getpid(),'state':'running','started':now()}; result='stopped'
    try:
        while not stop.exists() and time.monotonic()-start<a.hours*3600:
            try: last=sample(a,last); state.pop('error',None)
            except (OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError) as e: state['error']=type(e).__name__+': sampling incomplete; inspect local inputs'; last=None
            state['heartbeat']=now(); atomic(status_file(a.state),state)
            if a.once: result='completed'; break
            # Short waits for responsive shutdown, without model or network polling.
            until=time.monotonic()+a.interval
            while not stop.exists() and time.monotonic()<until and time.monotonic()-start<a.hours*3600: time.sleep(min(1,max(0,until-time.monotonic())))
    finally:
        state.update(state=result,heartbeat=now()); atomic(status_file(a.state),state); lock.unlink(missing_ok=True); stop.unlink(missing_ok=True)
    return 0 if 'error' not in state else 2

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--home',type=Path,default=Path(os.environ.get('CODEX_HOME') or Path.home()/'.codex')); sub=p.add_subparsers(dest='action',required=True)
    for action in ('start','watch'):
        x=sub.add_parser(action); x.add_argument('--state',type=Path,required=True); x.add_argument('--manifest',type=Path,required=True); x.add_argument('--baseline',type=Path); x.add_argument('--interval',type=int,default=120); x.add_argument('--hours',type=float,default=8); x.add_argument('--max-mib',type=int,default=128); x.add_argument('--peak-threshold',type=int,default=200000); x.add_argument('--once',action='store_true')
    for action in ('status','stop'):
        x=sub.add_parser(action); x.add_argument('--state',required=True,type=Path)
    a=p.parse_args(); a.state=a.state.resolve()
    if a.action=='status':
        for name in ('status.json','summary.json'):
            path=a.state/name
            if path.exists(): print(name+':',path.read_text(encoding='utf-8'))
        print('Lock exists:',(a.state/'monitor.lock').exists(),'; inspect heartbeat for staleness'); return 0
    if a.action=='stop':
        if not (a.state/'monitor.lock').exists(): print('No active lock; no stop requested.'); return 0
        (a.state/'stop.request').touch(); print('Stop requested; verify status and lock removal.'); return 0
    if a.interval<10 or a.hours<=0 or a.max_mib<=0 or a.peak_threshold<=0: raise ValueError('invalid watch limits')
    a.manifest=a.manifest.resolve(); a.home=a.home.resolve(); a.baseline=a.baseline.resolve() if a.baseline else None
    if not a.manifest.is_file() or (a.baseline and not a.baseline.is_file()): raise ValueError('manifest/baseline missing')
    if a.action=='watch': return worker(a)
    if a.once: raise ValueError('--once is for watch, not start')
    a.state.mkdir(parents=True,exist_ok=True)
    if (a.state/'monitor.lock').exists() or (a.state/'stop.request').exists(): raise ValueError('existing monitor or stale lock/stop; inspect first')
    argv=[sys.executable,str(Path(__file__).resolve()),'--home',str(a.home),'watch','--state',str(a.state),'--manifest',str(a.manifest),'--interval',str(a.interval),'--hours',str(a.hours),'--max-mib',str(a.max_mib),'--peak-threshold',str(a.peak_threshold)]
    if a.baseline: argv+=['--baseline',str(a.baseline)]
    # Startup is explicitly requested; no startup service, scheduled job or network.
    kwargs={'creationflags':subprocess.CREATE_NEW_PROCESS_GROUP|subprocess.DETACHED_PROCESS} if os.name=='nt' else {'start_new_session':True}
    with (a.state/'monitor.log').open('ab') as log: proc=subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=log,stderr=log,**kwargs)
    print('Spawned PID',proc.pid,'; verify status/heartbeat and summary (not a guaranteed live monitor).'); return 0
if __name__=='__main__':
    try: sys.exit(main())
    except (OSError,ValueError,TypeError) as e: print('ERROR:',str(e),file=sys.stderr); sys.exit(2)
