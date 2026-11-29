#!/usr/bin/env python3
"""Small exploratory load test; reports API acceptance, not end-to-end processing."""
import concurrent.futures, json, os, statistics, time, urllib.request, uuid
base=os.environ.get('PARKFIND_URL','http://localhost:8080'); count=int(os.environ.get('EVENTS','100')); workers=int(os.environ.get('CONCURRENCY','10'))
def send(_):
    identifier=uuid.uuid4().hex; payload=json.dumps({'eventId':identifier,'type':'entry','plate':'LOAD-'+identifier[:12]}).encode(); request=urllib.request.Request(base+'/api/events',payload,{'Content-Type':'application/json'}); start=time.perf_counter()
    try:
        with urllib.request.urlopen(request,timeout=20) as response: success=response.status==202
    except Exception: success=False
    return success,(time.perf_counter()-start)*1000
start=time.perf_counter()
with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool: results=list(pool.map(send,range(count)))
elapsed=time.perf_counter()-start; times=sorted(t for ok,t in results if ok)
print(f'events={count} concurrency={workers} accepted={len(times)} errors={count-len(times)} elapsed={elapsed:.2f}s acceptance_rate={len(times)/elapsed:.1f}/s')
if times: print(f'API latency ms p50={statistics.median(times):.1f} p95={times[min(len(times)-1,int(len(times)*.95))]:.1f} max={max(times):.1f}')
