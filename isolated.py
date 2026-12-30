"""One disposable Python container per completion. Never execute completion on host."""
import subprocess,uuid,ast,json
from pathlib import Path
IMAGE='python@sha256:d348349087e79cfc52b4a3eda389c62ff9cee8f71f01cafb9e0f4e3e7eb70c14'
def source(task,row,completion):
 if task=='humaneval':
  assert row['entry_point'].isidentifier()
  return '\n'.join([row['prompt']+completion,row['test'],'check('+row['entry_point']+')'])
 if task=='mbpp':
  assert len(row['test_list'])==3
  return '\n'.join([row.get('test_setup_code') or '',completion,*row['test_list']])
 raise ValueError(task)
def run(src):
 name='shepherd32-'+uuid.uuid4().hex
 args=['docker','run','-i','--rm','--name',name,'--pull=never','--network=none','--read-only','--user=65534:65534','--cap-drop=ALL','--security-opt=no-new-privileges','--pids-limit=16','--memory=256m','--memory-swap=256m','--cpus=1','--ulimit','cpu=4:5','--ulimit','nofile=64:64','--ulimit','core=0','--log-driver=none','--tmpfs','/tmp:rw,noexec,nosuid,nodev,size=16m','--workdir=/tmp',IMAGE,'python','-I','-B','-S','-c',"""import sys
program=sys.stdin.buffer.read()
try:exec(compile(program,'candidate.py','exec'),{'__name__':'__main__'})
except BaseException:
 import traceback
 traceback.print_exc()
 sys.exit(20)
sys.exit(21)"""]
 try:
  r=subprocess.run(args,input=src.encode(),stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=12)
 except subprocess.TimeoutExpired:
  subprocess.run(['docker','rm','-f',name],check=True,stdout=subprocess.DEVNULL)
  return 'timeout'
 if r.returncode==21:return 'pass'
 if r.returncode in [137,152]:return 'resource'
 if r.returncode in [125,126,127]:raise RuntimeError('Docker launch failed')
 return 'fail'
