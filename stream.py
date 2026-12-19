"""Run against an isolated six-slot server. Restart between trials."""
import concurrent.futures as cf
import json, os, threading, time, urllib.request
from pathlib import Path

base = os.environ.get('BASE_URL','http://127.0.0.1:8080').rstrip('/')
model = os.environ.get('MODEL_ALIAS','nemochonk')
headers = {'Authorization':'Bearer '+Path(os.environ['KEY_FILE']).read_text().strip(),
           'Content-Type':'application/json'}

def fetch(path, body=None):
    req = urllib.request.Request(base+'/v1/'+path,body,headers)
    return urllib.request.urlopen(req,timeout=300)

def status():
    with fetch('status') as response:
        return json.load(response)['concurrency']

def run(name, n, mixed=False):
    barrier = threading.Barrier(n+1)
    active = [threading.Event() for _ in range(4)]
    samples = []
    def lane(i):
        role = ('decode' if i<4 else 'long' if i==4 else 'short') if mixed else 'normal'
        limit = dict(normal=256,decode=1024,long=256,short=128)[role]
        prefix = (str(i)+' '+name+' ') + (' data'*32768 if role=='long' else '')
        prompt = prefix+'\nWrite the integers from 1 through 5000 in ascending order separated by spaces. No explanation.'
        body = json.dumps(dict(model=model,temperature=0,reasoning_effort='none',
                messages=[dict(role='user',content=prompt)],max_tokens=limit,
                stream=True,stream_options=dict(include_usage=True))).encode()
        stem = f'{name}-{i}'
        Path(stem+'.request').write_bytes(body)
        barrier.wait(20)
        if mixed and i>=4:
            for event in active:
                assert event.wait(30)
            if i==5:
                time.sleep(.1)
        times,usage,finish,done = [],{},None,False
        start=time.monotonic()
        error=None
        try:
            with fetch('chat/completions',body) as r, open(stem+'.sse','xb') as f:
                for line in r:
                    now=time.monotonic()
                    f.write(line)
                    if not line.startswith(b'data:'): continue
                    raw=line[5:].strip()
                    if raw==b'[DONE]':
                        done=True
                        break
                    obj=json.loads(raw)
                    usage=obj.get('usage') or usage
                    for c in obj.get('choices',[]):
                        if any(c.get('delta',{}).get(k) for k in ('content','reasoning_content','reasoning')):
                            times.append(now-start)
                            if i<4: active[i].set()
                        finish=c.get('finish_reason') or finish
        except Exception as exc:
            error=str(exc)
        return dict(role=role,index=i,start=start,end=time.monotonic(),events=times,
                    usage=usage,finish=finish,done=done,error=error,limit=limit)
    with cf.ThreadPoolExecutor(n) as pool:
        futures=[pool.submit(lane,i) for i in range(n)]
        barrier.wait(20)
        while not all(f.done() for f in futures):
            samples.append((time.monotonic(),status()))
            time.sleep(.05)
        rows=[f.result() for f in futures]
    Path(name+'.batch').write_text(json.dumps(dict(rows=rows,samples=samples)))
    assert all(r['done'] and r['finish']=='length' and len(r['events'])>=2 and
               r['usage']['completion_tokens']==r['limit'] for r in rows),name

if __name__=='__main__':
    for n in (1,2,4,6,9):
        run('n'+str(n),n)
    run('mixed',6,True)
