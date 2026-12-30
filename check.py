"""Offline scoring and delivery checks. Run with the benchmark environment."""
from benchmark import grade, report
from panel import panel
from pathlib import Path
from tempfile import TemporaryDirectory
import json, zipfile

rows = panel()
assert len(rows)==3800
data = []
for r in rows:
    y = {'task':r['task'],'id':r['id']}
    if r['choices']:
        y['scores'] = [0]*len(r['choices'])
        assert grade(r,y,True)==1/len(r['choices'])
        y['scores'][r['target']] = 1
        assert grade(r,y,True)==1
    elif r['task']=='GSM8K':
        assert grade(r,{'text':'#### '+r['target']},True)==1
        assert grade(r,{'text':'No answer'},True)==0
    else:
        assert grade(r,{'text':''},True) is None
    y['score'] = 1
    data.append(y)
with TemporaryDirectory() as d:
    folder = Path(d)
    meta = dict(smoke=False,model='synthetic-check',device='cpu',quantization='bf16')
    (folder/'run.json').write_text(json.dumps(meta))
    (folder/'predictions.jsonl').write_text(''.join(json.dumps(y)+'\n' for y in data))
    with zipfile.ZipFile(report(folder,meta,data)) as z:
        assert z.testzip() is None
        assert len(z.read('predictions.jsonl').splitlines())==3800
        assert b'FULL,Macro,3800,1.0' in z.read('scores.csv')
        assert b'FULL,Micro,3800,1.0' in z.read('scores.csv')
print('Scoring and packaging checks passed')
