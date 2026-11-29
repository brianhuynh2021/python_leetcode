#!/usr/bin/env python3
"""End-to-end checks against a running Compose stack; uses unique demo IDs."""
import json, os, time, urllib.request, urllib.error, uuid
base=os.environ.get('PARKFIND_URL','http://localhost:8080')
def request(path, body=None):
    req=urllib.request.Request(base+path, None if body is None else json.dumps(body).encode(), {'Content-Type':'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=15) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as err: return err.code,err.read()
def event(typ, plate, **kwargs):
    data={'eventId':str(uuid.uuid4()),'type':typ,'plate':plate,**kwargs}
    status, body=request('/api/events',data); assert status==202,(status,body)
    queued=json.loads(body)
    for _ in range(100):
        status, body=request('/api/events/'+data['eventId'])
        if status==200: return data,queued,json.loads(body)
        time.sleep(.2)
    raise AssertionError('worker did not process event')
unique=uuid.uuid4().hex[:8].upper(); plate='T-'+unique
for _ in range(60):
    try:
        if request('/api/health')[0] == 200: break
    except (urllib.error.URLError, OSError): pass
    time.sleep(1)
else: raise AssertionError('API did not become ready')
assert request('/api/tickets/PF-2024')[0]==200
assert request('/api/tickets/PF-2024/qr')[0]==200
assert request('/api/landmarks/E2/qr')[0]==200
assert request('/api/landmarks/invalid/qr')[0]==404
entry,queued,result=event('entry',plate); assert result['status']=='processed',result
code=queued['ticketCode']; assert json.loads(request('/api/tickets/'+code)[1])['plate']==plate
status,_=request('/api/events',entry);assert status==202
_,_,result=event('location',plate,spot='C-23');assert result['status']=='rejected',result
_,_,result=event('location',plate,spot='C-27');assert result['status']=='processed',result
for _ in range(30):
    ticket=json.loads(request('/api/tickets/'+code)[1])
    if ticket['spot']=='C-27': break
    time.sleep(.2)
assert ticket['spot']=='C-27',ticket
_,_,result=event('exit',plate);assert result['status']=='processed',result
for _ in range(30):
    if request('/api/tickets/'+code)[0]==404: break
    time.sleep(.2)
else: raise AssertionError('exited ticket still visible')
assert request('/api/events',{'eventId':'invalid','type':'location','plate':'X','spot':'invalid'})[0]==400
print('PASS: health, ticket, QR, entry, duplicate delivery, occupied spot, location, cache invalidation, exit, validation')
