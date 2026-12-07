import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

BASE = Path(__file__).resolve().parent
SCRIPT = BASE / 'skill/scripts/engineering.py'

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.env = dict(os.environ, CODEX_HOME=str(self.root/'codex'), CLAUDE_CONFIG_DIR=str(self.root/'claude'))
    def tearDown(self): self.tmp.cleanup()
    def run_py(self, script, *args):
        return subprocess.run([sys.executable, str(script), *map(str,args)], cwd=self.root, env=self.env, text=True, capture_output=True)
    def test_install(self):
        c=self.root/'codex'; c.mkdir(); f=c/'AGENTS.md'; f.write_bytes(b'existing\r\n')
        args=['--target','both','--agents','--activate']
        r=self.run_py(BASE/'install.py',*args); self.assertEqual(r.returncode,0,r.stderr); self.assertFalse((c/'skills').exists())
        r=self.run_py(BASE/'install.py',*args,'--apply'); self.assertEqual(r.returncode,0,r.stderr)
        self.assertTrue(f.read_bytes().startswith(b'existing\r\n')); self.assertEqual(len(list(c.glob('AGENTS.md.ee-*.bak'))),1)
        self.assertTrue((self.root/'claude/skills/efficient-engineering/SKILL.md').exists())
        self.assertEqual(len(list((c/'agents').glob('*.toml'))),3)
        old=f.read_bytes(); r=self.run_py(BASE/'install.py',*args,'--apply'); self.assertEqual(r.returncode,0,r.stderr); self.assertEqual(old,f.read_bytes())
        skill=c/'skills/efficient-engineering/SKILL.md'; skill.write_text('changed')
        r=self.run_py(BASE/'install.py',*args,'--apply'); self.assertEqual(r.returncode,2); self.assertEqual(skill.read_text(),'changed')
    def test_preflight(self):
        (self.root/'AGENTS.md').write_text('SECRET CONTENT')
        r=self.run_py(SCRIPT,'preflight','--root',self.root); self.assertEqual(r.returncode,0); self.assertIn('Present: AGENTS.md',r.stdout); self.assertNotIn('SECRET CONTENT',r.stdout)
    def test_excerpt(self):
        f=self.root/'events.log'; f.write_text('\n'.join('ERROR '+str(i) for i in range(20)))
        r=self.run_py(SCRIPT,'excerpt',f,'--pattern','error','--ignore-case','--matches',4); self.assertEqual(r.returncode,0); self.assertIn('Matching lines: 20 | Omitted: 16',r.stdout); self.assertIn('20: ERROR 19',r.stdout)
        r=self.run_py(SCRIPT,'excerpt',f,'--pattern','none'); self.assertIn('Matching lines: 0',r.stdout)
        r=self.run_py(SCRIPT,'excerpt',f,'--pattern','['); self.assertEqual(r.returncode,2)
    def test_run(self):
        f=self.root/'build.log'; args=['run','--root',self.root,'--log',f,'--tail-bytes',30,'--',sys.executable,'-c','import sys; print("x"*100); print("FAIL"); sys.exit(7)']
        r=self.run_py(SCRIPT,*args); self.assertEqual(r.returncode,7); self.assertIn('FAIL',r.stdout); self.assertGreater(f.stat().st_size,100)
        old=f.read_bytes(); r=self.run_py(SCRIPT,*args); self.assertEqual(r.returncode,2); self.assertEqual(old,f.read_bytes())
    def test_usage(self):
        d=self.root/'codex/sessions'; d.mkdir(parents=True)
        p=d/'rollout-test.jsonl'; p.write_text('\n'.join(map(json.dumps,[{'type':'session_meta','payload':{'cwd':str(self.root)}},{'type':'event_msg','payload':{'type':'token_count','info':{'total_token_usage':{'input_tokens':100,'cached_input_tokens':60,'output_tokens':2},'last_token_usage':{'input_tokens':80}}}},{'type':'compacted','payload':{}}])))
        r=self.run_py(SCRIPT,'usage','--root',self.root); self.assertEqual(r.returncode,0,r.stderr); self.assertIn('uncached=40',r.stdout); self.assertIn('peak_request_input=80',r.stdout); self.assertIn('compact_markers=1',r.stdout)

    def test_project_policy(self):
        script=BASE/'skill/scripts/project_policy.py'; f=self.root/'AGENTS.md'; f.write_bytes(b'original rule\r\n')
        policy=self.root/'policy.md'; policy.write_text((BASE/'skill/references/project-policy.md').read_text())
        args=['--root',self.root,'--policy',policy]; r=self.run_py(script,*args); self.assertEqual(r.returncode,0,r.stderr); self.assertEqual(f.read_bytes(),b'original rule\r\n')
        h=r.stdout.splitlines()[0].split(': ')[1]; r=self.run_py(script,*args,'--apply','--expected-sha256',h); self.assertEqual(r.returncode,0,r.stderr); self.assertTrue(f.read_bytes().startswith(b'original rule\r\n')); self.assertEqual(len(list(self.root.glob('AGENTS.md.ee-*.bak'))),1)
        r=self.run_py(script,*args); self.assertIn('UNCHANGED',r.stdout)
        policy.write_text(policy.read_text().replace('Confirmed objective','Updated objective')); r=self.run_py(script,*args,'--apply','--expected-sha256',h); self.assertEqual(r.returncode,2)
        r=self.run_py(script,*args); h=r.stdout.splitlines()[0].split(': ')[1]; r=self.run_py(script,*args,'--apply','--expected-sha256',h); self.assertEqual(r.returncode,0,r.stderr); self.assertIn(b'Updated objective',f.read_bytes())
        f.write_bytes(f.read_bytes().replace(b'Updated objective',b'Manual objective')); r=self.run_py(script,*args); self.assertEqual(r.returncode,2)
        f.unlink(); r=self.run_py(script,*args,'--apply','--expected-sha256','MISSING'); self.assertEqual(r.returncode,0,r.stderr)
    def test_agent_usage(self):
        script=BASE/'skill/scripts/agent_usage.py'; d=self.root/'codex/sessions'; d.mkdir(parents=True)
        ids=['00000000-0000-0000-0000-00000000000'+str(i) for i in (1,2,3)]
        def write(sid,n):
            (d/('rollout-test-'+sid+'.jsonl')).write_text('\n'.join(map(json.dumps,[{'type':'session_meta','payload':{'id':sid,'cwd':str(self.root)}},{'type':'turn_context','payload':{'model':'test-model','effort':'high'}},{'type':'event_msg','payload':{'type':'token_count','info':{'total_token_usage':{'input_tokens':n,'cached_input_tokens':n//2,'output_tokens':10,'reasoning_output_tokens':2},'last_token_usage':{'input_tokens':n}}}},{'type':'response_item','payload':{'type':'function_call_output','output':'DO NOT PRINT SECRET'}}])))
        write(ids[0],100); write(ids[1],200); manifest=self.root/'manifest.json'; data={'complete':True,'sessions':[{'session_id':sid,'role':role,'task':'task'+str(i),'exclusive':True} for i,(sid,role) in enumerate(zip(ids,['lead','worker','worker']))]}; data['sessions'].pop(); manifest.write_text(json.dumps(data)); base=self.root/'baseline.json'
        r=self.run_py(script,'report','--manifest',manifest,'--out',base); self.assertEqual(r.returncode,0,r.stderr); self.assertNotIn('DO NOT PRINT SECRET',r.stdout); self.assertEqual(json.loads(base.read_text())['aggregate']['input_tokens'],300)
        write(ids[0],180); write(ids[1],240); write(ids[2],60); data['sessions'].append({'session_id':ids[2],'role':'worker','task':'task2','exclusive':True,'new_since_baseline':True}); manifest.write_text(json.dumps(data)); out=self.root/'end.json'
        r=self.run_py(script,'report','--manifest',manifest,'--baseline',base,'--out',out); self.assertEqual(r.returncode,0,r.stderr); self.assertEqual(json.loads(out.read_text())['aggregate']['input_tokens'],180)
        data['sessions'][1]['exclusive']=False; manifest.write_text(json.dumps(data)); r=self.run_py(script,'report','--manifest',manifest,'--baseline',base); self.assertIn('Aggregate: null',r.stdout)
        data['sessions'][1]['exclusive']=True; manifest.write_text(json.dumps(data)); write(ids[1],20); r=self.run_py(script,'report','--manifest',manifest,'--baseline',base); self.assertIn('Aggregate: null',r.stdout)
        r=self.run_py(script,'discover','--root',self.root); self.assertIn(ids[2],r.stdout)


    def test_environment_config(self):
        script=BASE/'skill/scripts/environment.py'; c=self.root/'codex'; c.mkdir(); path=c/'config.toml'
        old=b'model = "test"\r\nmodel_context_window = 475000\r\n# keep me\r\n[plugins."fullstack-dev-skills@fullstack-dev-skills"]\r\nenabled = true # comment\r\n[other]\r\nfoo = 1\r\n'; path.write_bytes(old)
        opts=['config','--compact',250000,'--disable-fullstack']; r=self.run_py(script,*opts); self.assertEqual(r.returncode,0,r.stderr); self.assertEqual(path.read_bytes(),old)
        digest=json.loads(r.stdout)['old_sha256']; r=self.run_py(script,*opts,'--apply','--expected-sha256','wrong'); self.assertEqual(r.returncode,2); self.assertEqual(path.read_bytes(),old)
        r=self.run_py(script,*opts,'--apply','--expected-sha256',digest); self.assertEqual(r.returncode,0,r.stderr); new=path.read_bytes(); self.assertIn(b'enabled = false # comment',new); self.assertIn(b'foo = 1',new); self.assertIn(b'model_auto_compact_token_limit = 250000',new); self.assertEqual(next(c.glob('config.toml.ee-*.bak')).read_bytes(),old)
        self.assertEqual(self.run_py(script,'config','--compact',500000).returncode,2)
        self.assertEqual(self.run_py(script,'audit').returncode,0)
        r=self.run_py(script,'config','--compact',200000); self.assertEqual(r.returncode,0,r.stderr)
    def test_install_tool_dry_run(self):
        script=BASE/'skill/scripts/environment.py'; c=self.root/'codex'; c.mkdir()
        r=self.run_py(script,'install','--tool','ponytail','--pin','a'*40); self.assertEqual(r.returncode,0,r.stderr); self.assertFalse((c/'skills').exists())
        r=self.run_py(script,'install','--tool','ponytail','--pin','main'); self.assertEqual(r.returncode,2)
        (c/'skills/ponytail').mkdir(parents=True); r=self.run_py(script,'install','--tool','ponytail','--pin','a'*40,'--apply'); self.assertEqual(r.returncode,0,r.stderr); self.assertIn('no overwrite',r.stdout)
    def test_watcher(self):
        script=BASE/'skill/scripts/watch_usage.py'; d=self.root/'codex/sessions'; d.mkdir(parents=True); sid='00000000-0000-0000-0000-000000000001'; f=d/('rollout-test-'+sid+'.jsonl')
        f.write_text('\n'.join(map(json.dumps,[{'type':'session_meta','payload':{'id':sid}},{'type':'event_msg','payload':{'type':'token_count','info':{'total_token_usage':{'input_tokens':100,'cached_input_tokens':20,'output_tokens':5},'last_token_usage':{'input_tokens':90}}}},{'type':'response_item','payload':{'type':'function_call_output','output':'SECRET'}}])))
        m=self.root/'manifest.json'; m.write_text(json.dumps({'complete':False,'sessions':[{'session_id':sid,'role':'lead','task':'m1','exclusive':False}]})); state=self.root/'monitor'
        args=['watch','--state',state,'--manifest',m,'--once','--peak-threshold',80]; r=self.run_py(script,*args); self.assertEqual(r.returncode,0,r.stderr); self.assertFalse((state/'monitor.lock').exists()); summary=json.loads((state/'summary.json').read_text()); self.assertIsNone(summary['aggregate']); self.assertEqual(summary['agents'][0]['interval']['uncached_input_tokens'],80); self.assertTrue(any('threshold' in x for x in summary['feedback'])); self.assertNotIn('SECRET',(state/'latest.json').read_text())
        self.assertEqual(self.run_py(script,'status','--state',state).returncode,0)
        (state/'monitor.lock').write_text('stale'); self.assertEqual(self.run_py(script,*args).returncode,2); self.assertEqual((state/'monitor.lock').read_text(),'stale')

if __name__=='__main__': unittest.main(verbosity=2)
