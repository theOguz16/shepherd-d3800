"""Bootstrap a private environment, then run the benchmark."""
import os
from pathlib import Path
import subprocess
import sys
import venv

root = Path(__file__).resolve().parent
env = root/'.venv'
python = env/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
deps = (root/'requirements.txt').read_bytes()
marker = env/'d3800-installed'
if sys.version_info < (3,10):
    sys.exit('Use Python 3.10+ (recommended 3.12)')
if not python.exists() or not marker.exists() or marker.read_bytes()!=deps:
    if not python.exists():
        venv.create(env,with_pip=True)
    subprocess.run([python,'-m','pip','install','-r',root/'requirements.txt'],check=True)
    marker.write_bytes(deps)
sys.exit(subprocess.call([python,'-u',root/'benchmark.py',*sys.argv[1:]]))
