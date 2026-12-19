"""Summarize one stream.py run, using nearest-rank quantiles."""
from pathlib import Path
from math import ceil
import json

def q(values,p):
    return sorted(values)[ceil(p*len(values))-1]

def summary(path):
    batch=json.loads(path.read_text())
    rows=batch['rows']
    c=[s for _,s in batch['samples']]
    for r in rows:
        t=r['events']
        r['gaps']=[1000*(y-x) for x,y in zip(t,t[1:])]
        r['rate']=r['usage']['completion_tokens']/(r['end']-r['start'])
    elapsed=max(r['end'] for r in rows)-min(r['start'] for r in rows)
    rates=[r['rate'] for r in rows]
    gaps=[v for r in rows for v in r['gaps']]
    ttft=[1000*r['events'][0] for r in rows]
    return dict(batch=path.stem,requests=len(rows),running=max(s['running'] for s in c),
        queued=max(s['queued'] for s in c),preemptions=max(s['preemptions'] for s in c),
        seconds=elapsed,tps=sum(r['usage']['completion_tokens'] for r in rows)/elapsed,
        jain=sum(rates)**2/(len(rows)*sum(v*v for v in rates)),rates=rates,
        ttft=q(ttft,.5),ttft95=q(ttft,.95),first=ttft,
        p50=q(gaps,.5),p95=q(gaps,.95),p99=q(gaps,.99),stall=max(gaps),
        decode_stall=max((max(r['gaps']) for r in rows if r['role']=='decode'),default=None),
        long_s=next((r['end']-r['start'] for r in rows if r['role']=='long'),None),
        cached=[r['usage']['prompt_tokens_details']['cached_tokens'] for r in rows],
        prompt=[r['usage']['prompt_tokens'] for r in rows],
        errors=sum(not r['done'] or r['finish']!='length' or r['usage']['completion_tokens']!=r['limit'] for r in rows))
if __name__=='__main__':
    for path in sorted(Path('.').glob('*.batch')):
        print(json.dumps(summary(path)))
