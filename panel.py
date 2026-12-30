import hashlib
import json
import os
from pathlib import Path
from urllib.request import urlopen
import pyarrow.parquet as pq
from prompts import prompt

ROOT = Path(__file__).resolve().parent
MAN = json.loads((ROOT/'manifest.json').read_bytes())
HASH = MAN['hashes']['requests.jsonl']

def digest(data):
    return hashlib.sha256(data).hexdigest()

def panel():
    index = (ROOT/'index.jsonl').read_bytes()
    if digest(index) != MAN['hashes']['index.jsonl']:
        raise ValueError('Invalid index')
    rows = list(map(json.loads, index.splitlines()))
    cache = Path(os.environ.get('D3800_CACHE', Path.home()/'.cache'/'shepherd-d3800'))
    cache.mkdir(parents=True, exist_ok=True)
    for name in dict.fromkeys(r['file'] for r in rows):
        url, sha = MAN['sources'][name]
        path = cache/name
        if not path.exists():
            print('Downloading', name, flush=True)
            with urlopen(url, timeout=120) as response:
                data = response.read()
            if digest(data) != sha:
                raise ValueError('Source mismatch: '+name)
            path.write_bytes(data)
        if digest(path.read_bytes()) != sha:
            raise ValueError('Invalid cache file: '+str(path))
        source = (list(map(json.loads, path.read_bytes().splitlines())) if name.endswith('.jsonl')
                  else pq.read_table(path).to_pylist())
        for r in rows:
            if r['file'] == name:
                r['raw'] = source[r['row']]
                r['prompt'], r['choices'], r['target'] = prompt(r['task'], r['raw'])
    payload = ''.join(json.dumps({k:r[k] for k in ('id','task','prompt','choices')},
                      sort_keys=True, ensure_ascii=False, separators=(',',':'))+'\n' for r in rows)
    if digest(payload.encode()) != HASH or len(set(r['id'] for r in rows)) != 3800:
        raise ValueError('Panel mismatch')
    print('D3800 verified:', HASH, flush=True)
    return rows
