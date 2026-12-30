import argparse, csv, decimal, json, math, platform, re, subprocess, time, zipfile
from pathlib import Path
from collections import defaultdict
from importlib.metadata import version
from reportlab.pdfgen.canvas import Canvas
import isolated
from panel import panel, HASH, digest, ROOT

def dump(obj):
    return json.dumps(obj,ensure_ascii=False,allow_nan=False,sort_keys=True)

def grade(r,y,defer):
    if r['choices']:
        s = y['scores']
        if len(s)!=len(r['choices']) or not all(map(math.isfinite,s)):
            raise ValueError('Invalid scores')
        return int(s[r['target']]==max(s))/s.count(max(s))
    if r['task']=='GSM8K':
        m = re.match(r'^\s*([-+]?\d[\d,]*(?:\.\d+)?)',y['text'].rsplit('####',1)[-1]) if '####' in y['text'] else None
        return int(bool(m) and decimal.Decimal(m[1].replace(',',''))==decimal.Decimal(r['target'].replace(',','')))
    if defer:
        return None
    raw = r['raw']
    src = isolated.source(r['task'].lower(),raw,y['text'])
    if raw.get('task_id')==367:
        src = '\n'.join([y['text'],raw['test_setup_code'],*raw['test_list']])
    y['test'] = isolated.run(src)
    return int(y['test']=='pass')

def docker():
    try:
        if subprocess.run(['docker','image','inspect',isolated.IMAGE],stdout=subprocess.DEVNULL).returncode:
            subprocess.run(['docker','pull',isolated.IMAGE],check=True)
        if isolated.run('assert 1+1==2')=='pass' and isolated.run('assert False')=='fail':
            return
    except (OSError,subprocess.SubprocessError):
        pass
    raise SystemExit('Docker unavailable. Start Docker or use --defer-code for partial scores.')

def report(folder, meta, data):
    groups = defaultdict(list)
    for y in data:
        groups[y['task']].append(y['score'])
    status = 'SMOKE' if meta['smoke'] else ('PENDING-CODE' if any(y['score'] is None for y in data) else 'FULL')
    lines = [(k,len(v),sum(v)/len(v) if None not in v else None) for k,v in groups.items()]
    if status=='FULL':
        lines += [('Macro',len(data),sum(x[2] for x in lines)/8),
                  ('Micro',len(data),sum(y['score'] for y in data)/len(data))]
    with (folder/'scores.csv').open('w',newline='') as f:
        w = csv.writer(f)
        w.writerow(['status','task','n','accuracy_0_to_1'])
        for k,n,s in lines:
            w.writerow([status,k,n,s])
    c = Canvas(str(folder/'report.pdf'),pagesize=(595,842))
    c.setFillColorRGB(.08,.19,.28)
    c.setFont('Helvetica-Bold',23)
    c.drawString(42,768,'SHEPHERD    /    D3800 v1')
    c.setFont('Helvetica',12)
    c.drawString(42,730,status+'    |    '+meta['quantization'].upper()+'    |    '+meta['device'])
    c.drawString(42,705,meta['model'][:70])
    for i,(k,n,s) in enumerate([('Task','N','Accuracy')]+lines):
        y = 650-36*i
        c.setFont('Helvetica-Bold' if not i or i>8 else 'Helvetica',12)
        c.drawString(42,y,k)
        c.drawRightString(320,y,str(n))
        c.drawRightString(540,y,'Pending' if s is None else s if isinstance(s,str) else f'{s:.2%}')
    c.drawString(42,190,{'SMOKE':'Pipeline check only. Do not use as benchmark results.',
        'PENDING-CODE':'Code tests pending. No overall score.',
        'FULL':'Fixed subsets only. Macro weights tasks equally. Micro weights items equally.'}[status])
    c.setFont('Helvetica',10)
    c.drawString(42,155,'INT4 / INT8 use weight rounding with BF16 inference.')
    c.save()
    zpath = folder/(status+'-'+folder.name+'.zip')
    with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED) as z:
        for name in ('report.pdf','scores.csv','run.json','predictions.jsonl'):
            z.write(folder/name,name)
    print('Result:',zpath.resolve())
    return zpath

def main():
    a = argparse.ArgumentParser()
    a.add_argument('--model',required=True)
    a.add_argument('--revision',default='main')
    a.add_argument('--device',default='auto')
    a.add_argument('--quantization',choices=['bf16','int8','int4','fp32','all'],default='bf16')
    a.add_argument('--smoke',action='store_true')
    a.add_argument('--defer-code',action='store_true')
    a.add_argument('--output',type=Path,default=Path('results'))
    args = a.parse_args()
    import torch, gc
    from engine import Engine
    if args.device=='auto':
        args.device = 'cuda' if torch.cuda.is_available() else 'cpu'
    if not args.defer_code:
        docker()
    rows = panel()
    if args.smoke:
        rows = [next(r for r in rows if r['task']==k) for k in dict.fromkeys(r['task'] for r in rows)]
    local = Path(args.model)
    identity = {}
    if local.is_dir():
        import hashlib
        for path in sorted(local.iterdir()):
            if path.suffix in ('.json','.safetensors','.model','.txt') and path.is_file():
                h = hashlib.sha256()
                with path.open('rb') as f:
                    for block in iter(lambda:f.read(2**20),b''):
                        h.update(block)
                identity[path.name] = h.hexdigest()
    else:
        from huggingface_hub import model_info
        args.revision = model_info(args.model,revision=args.revision).sha
    formats = ['bf16','int8','int4'] if args.quantization=='all' else [args.quantization]
    archives = []
    for q in formats:
        args.quantization = q
        engine = Engine(args)
        meta = dict(model=local.name if identity else args.model,revision=None if identity else args.revision,
                    weights=identity,quantization=q,device=args.device,smoke=args.smoke,panel=HASH,
                    bos=engine.bos,eos=engine.eos,converted=engine.changed,system=platform.system(),python=platform.python_version(),
                    hardware=torch.cuda.get_device_name(args.device) if args.device.startswith('cuda') else platform.machine(),
                    code_image=isolated.IMAGE,versions={k:version(k) for k in ('torch','transformers','pyarrow','tokenizers')},
                    scripts={p.name:digest(p.read_bytes()) for p in ROOT.glob('*.py')})
        for r in rows:
            if not r['choices']:
                budget = 4 if args.smoke else (1024 if r['task']=='HumanEval' else 512)
                if len(engine.encode(r['prompt']))+budget>engine.limit:
                    raise ValueError('Insufficient model context for '+r['task']+' '+r['id'])
        folder = args.output/(q+'-'+digest(dump(meta).encode())[:12])
        folder.mkdir(exist_ok=True,parents=True)
        (folder/'run.json').write_text(dump(meta),encoding='utf-8')
        path = folder/'predictions.jsonl'
        data = []
        if path.exists():
            data = list(map(json.loads,path.read_bytes().splitlines()))
            if [y['id'] for y in data]!=[r['id'] for r in rows[:len(data)]]:
                raise ValueError('Checkpoint mismatch')
        if not args.defer_code and any(y['score'] is None for y in data):
            for r,y in zip(rows,data):
                if y['score'] is None:
                    y['score'] = grade(r,y,False)
            tmp = path.with_suffix('.tmp')
            tmp.write_text(''.join(dump(y)+'\n' for y in data),encoding='utf-8')
            tmp.replace(path)
        with path.open('a',encoding='utf-8') as f:
            for r in rows[len(data):]:
                y = dict(id=r['id'],task=r['task'],**engine.predict(r,args.smoke))
                y['score'] = grade(r,y,args.defer_code)
                f.write(dump(y)+'\n')
                f.flush()
                data.append(y)
                if len(data)%25==0 or args.smoke:
                    print(q,len(data),'/',len(rows),r['task'],flush=True)
        archives.append(report(folder,meta,data))
        del engine
        gc.collect()
    if len(archives)>1:
        dest = args.output/('D3800-'+archives[0].stem+'-all.zip')
        with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED) as out:
            for q,z in zip(formats,archives):
                with zipfile.ZipFile(z) as source:
                    for name in source.namelist():
                        out.writestr(q+'/'+name,source.read(name))
        print('Send this archive:',dest.resolve())

if __name__=='__main__':
    main()
