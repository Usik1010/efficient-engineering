#!/usr/bin/env python3
"""Audit and explicitly apply token-efficiency settings or install optional tools."""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
import tomllib

PLUGIN = 'fullstack-dev-skills@fullstack-dev-skills'
SOURCES = {'rtk': 'https://github.com/rtk-ai/rtk',
           'ponytail': 'https://github.com/DietrichGebert/ponytail',
           'graphify': 'https://github.com/Graphify-Labs/graphify'}

def sha(data): return hashlib.sha256(data).hexdigest()
def codex_home(): return Path(os.environ.get('CODEX_HOME') or Path.home()/'.codex')
def claude_home(): return Path(os.environ.get('CLAUDE_CONFIG_DIR') or Path.home()/'.claude')
def skill_roots(host, home=None):
    if host == 'claude': return [claude_home()/'skills']
    return [(home or codex_home())/'skills', Path.home()/'.agents'/'skills']
def exe(name):
    found = shutil.which(name)
    if found: return found
    for folder in (Path.home()/'.local'/'bin', Path.home()/'.cargo'/'bin'):
        p=folder/(name+('.exe' if os.name=='nt' else ''))
        if p.is_file(): return str(p)
    return None

def audit(home, host):
    roots=skill_roots(host,home)
    found={name:exe(name) is not None for name in ('rtk','graphify','rg','git','uv','pipx','cargo','winget')}
    skills={name:sum((p/name/'SKILL.md').is_file() for p in roots) for name in ('ponytail','graphify','efficient-engineering')}
    result={'executables_found':found,'standalone_skill_copies':skills,'plugin_cache_not_equivalent_to_activation':True}
    if host=='codex':
        path=home/'config.toml'
        cfg=tomllib.loads(path.read_text(encoding='utf-8-sig')) if path.exists() else {}
        result.update({'compaction_limit':cfg.get('model_auto_compact_token_limit'),
                       'model_context_window':cfg.get('model_context_window'),
                       'reasoning_effort':cfg.get('model_reasoning_effort'),
                       'hard_tool_output_limit':cfg.get('tool_output_token_limit'),
                       'fullstack_enabled':cfg.get('plugins',{}).get(PLUGIN,{}).get('enabled'),
                       'hooks_present':(home/'hooks.json').exists(),
                       'recommendation':'Measure a matched READY baseline and workload; avoid mandatory hard caps; review config changes before apply.'})
    print(json.dumps(result,indent=2))
    return result

def patch_config(raw,limit=None,disable=False,enable=False):
    # Edit only narrowly supported simple keys, preserving other text and comments.
    text=raw.decode('utf-8'); before=tomllib.loads(text.lstrip('\ufeff'))
    if text.startswith('\ufeff'): raise ValueError('BOM config: review manually')
    nl='\r\n' if '\r\n' in text else '\n'
    expected=copy.deepcopy(before)
    if limit is not None:
        if limit<1 or (type(before.get('model_context_window')) is int and limit>=before['model_context_window']): raise ValueError('compaction threshold must fit configured model context')
        key='model_auto_compact_token_limit'
        if key in before:
            if type(before[key]) is not int: raise ValueError('unsupported existing compaction value')
            pat=r'(?m)^(\s*model_auto_compact_token_limit\s*=\s*)[0-9_]+([ \t]*(?:#[^\r\n]*)?)(?=\r?$)'
            text,n=re.subn(pat,lambda m:m[1]+str(limit)+m[2],text)
            if n!=1: raise ValueError('non-simple or ambiguous compaction declaration')
        else: text=f'{key} = {limit}'+nl+text
        expected[key]=limit
    if disable or enable:
        value=enable
        if type(before.get('plugins',{}).get(PLUGIN,{}).get('enabled')) is not bool: raise ValueError('existing explicit fullstack plugin entry required')
        header=re.compile(r'(?m)^\[plugins\."'+re.escape(PLUGIN)+r'"\][ \t]*(?:#[^\r\n]*)?\r?$')
        match=list(header.finditer(text))
        if len(match)!=1: raise ValueError('unsupported plugin table syntax')
        start=match[0].end(); nxt=re.search(r'(?m)^\s*\[',text[start:]); end=start+nxt.start() if nxt else len(text)
        chunk,n=re.subn(r'(?m)^([ \t]*enabled[ \t]*=[ \t]*)(?:true|false)([ \t]*(?:#[^\r\n]*)?)(?=\r?$)',lambda m:m[1]+str(value).lower()+m[2],text[start:end])
        if n!=1: raise ValueError('non-simple plugin enabled key')
        text=text[:start]+chunk+text[end:]; expected['plugins'][PLUGIN]['enabled']=value
    if tomllib.loads(text)!=expected: raise ValueError('semantic validation failed; no write')
    return text.encode('utf-8')

def config(args):
    path=args.home/'config.toml'
    if not path.is_file() or path.is_symlink(): raise ValueError('existing regular config.toml required')
    old=path.read_bytes(); new=patch_config(old,args.compact,args.disable_fullstack,args.enable_fullstack)
    print(json.dumps({'old_sha256':sha(old),'new_sha256':sha(new),'compaction_limit':args.compact,'fullstack_enabled':False if args.disable_fullstack else True if args.enable_fullstack else 'unchanged','changed':new!=old,'apply':args.apply}))
    if old==new or not args.apply: return
    if args.expected_sha256!=sha(old): raise ValueError('apply requires --expected-sha256 from the dry run')
    backup=path.with_name(path.name+'.ee-'+str(time.time_ns())+'.bak')
    with backup.open('xb') as f: f.write(old)
    temp=path.with_name(path.name+'.ee-'+str(time.time_ns())+'.tmp')
    try:
        with temp.open('xb') as f: f.write(new)
        shutil.copymode(path,temp)
        if path.read_bytes()!=old: raise ValueError('config changed during operation')
        os.replace(temp,path)
    finally: temp.unlink(missing_ok=True)
    print('BACKUP:',backup,'; reload host and verify effective settings')

def run(argv, cwd=None):
    # Only fixed program/argument vectors built from validated options. No shell.
    print('RUN:',json.dumps(argv),flush=True)
    subprocess.run(argv,cwd=cwd,check=True)

def install(args):
    name=args.tool; host=args.host; roots=skill_roots(host,args.home)
    if name=='ponytail':
        if any((p/'ponytail').exists() for p in roots): print('Existing Ponytail skill; no overwrite.'); return
        if not re.fullmatch(r'[0-9a-fA-F]{40}',args.pin or ''): raise ValueError('Ponytail requires a reviewed full Git commit SHA --pin')
        dest=roots[0]/'ponytail'; cmd=['git','clone','--no-checkout',SOURCES[name]+'.git','<temporary checkout>']
        print('PLAN:',json.dumps({'source':SOURCES[name],'pin':args.pin,'destination':str(dest),'mode':'skill-only; no lifecycle hooks','clone':cmd}))
        if not args.apply: return
        git=exe('git');
        if not git: raise ValueError('Git missing')
        with tempfile.TemporaryDirectory() as d:
            checkout=Path(d)/'source'; run([git,'clone','--no-checkout',SOURCES[name]+'.git',str(checkout)])
            run([git,'-C',str(checkout),'checkout','--detach',args.pin])
            source=checkout/'skills'/'ponytail'
            if not (source/'SKILL.md').is_file() or any(p.is_symlink() for p in [source,*source.rglob('*')]): raise ValueError('unexpected upstream skill layout or symlink')
            dest.parent.mkdir(parents=True,exist_ok=True); shutil.copytree(source,dest)
        print('Installed skill; reload host to verify discovery.')
        return
    if exe(name): print('Existing executable found; no upgrade or reinstall. Verify identity/version separately.'); return
    if name=='rtk':
        if args.method=='winget':
            if os.name!='nt': raise ValueError('winget is Windows-only')
            if not re.fullmatch(r'[0-9]+(?:\.[0-9]+){1,3}(?:[-.][A-Za-z0-9]+)*',args.pin or ''): raise ValueError('RTK winget requires reviewed --pin version')
            cmd=['winget','install','--id','rtk-ai.rtk','--exact','--source','winget','--version',args.pin]
        elif args.method=='cargo':
            if not re.fullmatch(r'[0-9a-fA-F]{40}',args.pin or ''): raise ValueError('RTK cargo requires reviewed full Git commit SHA --pin')
            cmd=['cargo','install','--locked','--git',SOURCES[name],'--rev',args.pin,'rtk']
        else: raise ValueError('RTK requires --method winget or cargo')
    else:
        if args.method not in ('uv','pipx'): raise ValueError('Graphify requires --method uv or pipx')
        if not re.fullmatch(r'[0-9]+(?:\.[0-9]+){1,3}(?:[A-Za-z0-9.-]+)?',args.pin or ''): raise ValueError('Graphify requires a reviewed --pin version')
        cmd=['uv','tool','install','graphifyy=='+args.pin] if args.method=='uv' else ['pipx','install','graphifyy=='+args.pin]
    print('PLAN:',json.dumps({'source':SOURCES[name],'argv':cmd,'hooks':'not installed by this wrapper'}))
    if args.apply:
        program=exe(cmd[0]);
        if not program: raise ValueError('missing prerequisite '+cmd[0])
        run([program,*cmd[1:]]); print('Verify installed identity/version and reload PATH if needed; no auto hook activation.')

def register_graphify(args):
    root=args.root.resolve(); home=args.home
    if not root.is_dir(): raise ValueError('project root missing')
    if any((p/'graphify').exists() for p in skill_roots(args.host,home)): raise ValueError('existing global Graphify skill; avoid duplication')
    if any((root/p/'graphify').exists() for p in ('.agents/skills','.claude/skills','.codex/skills')): raise ValueError('existing project Graphify skill; avoid duplication')
    cmd=['graphify','install','--project','--platform',args.host]
    print('PLAN:',json.dumps({'argv':cmd,'cwd':str(root),'note':'upstream command writes project integration files; review diff afterwards'}))
    if args.apply:
        program=exe('graphify');
        if not program: raise ValueError('Graphify not found')
        run([program,*cmd[1:]],cwd=root)

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--home',type=Path,default=codex_home()); sub=p.add_subparsers(dest='action',required=True)
    a=sub.add_parser('audit'); a.add_argument('--host',choices=['codex','claude'],default='codex')
    c=sub.add_parser('config'); c.add_argument('--compact',type=int); g=c.add_mutually_exclusive_group(); g.add_argument('--disable-fullstack',action='store_true'); g.add_argument('--enable-fullstack',action='store_true'); c.add_argument('--apply',action='store_true'); c.add_argument('--expected-sha256')
    i=sub.add_parser('install'); i.add_argument('--tool',choices=list(SOURCES),required=True); i.add_argument('--host',choices=['codex','claude'],default='codex'); i.add_argument('--method',choices=['winget','cargo','uv','pipx']); i.add_argument('--pin'); i.add_argument('--apply',action='store_true')
    r=sub.add_parser('register-graphify'); r.add_argument('--root',required=True,type=Path); r.add_argument('--host',choices=['codex','claude'],default='codex'); r.add_argument('--apply',action='store_true')
    a=p.parse_args()
    if a.action=='audit': audit(a.home,a.host)
    elif a.action=='config': config(a)
    elif a.action=='install': install(a)
    else: register_graphify(a)
    return 0
if __name__=='__main__':
    try: sys.exit(main())
    except (OSError,ValueError,TypeError,subprocess.SubprocessError) as e: print('ERROR:',str(e),file=sys.stderr); sys.exit(2)
