#!/usr/bin/env python3
"""Verify event ingestion, schedule, threshold, deduplication and alert review."""
import json, time, urllib.request, urllib.error, uuid
from datetime import datetime, timezone, timedelta
BASE='http://localhost:8080'
def request(method,path,body=None):
    req=urllib.request.Request(BASE+path,None if body is None else json.dumps(body).encode(),{'Content-Type':'application/json'},method=method)
    try:
        with urllib.request.urlopen(req,timeout=15) as r: return r.status,json.loads(r.read())
    except urllib.error.HTTPError as e: return e.code,json.loads(e.read())
def send(camera,kind,at,duration=0,identifier=None):
    identifier=identifier or str(uuid.uuid4())
    payload={'eventId':identifier,'cameraId':camera,'type':kind,'occurredAt':at.isoformat(),'durationSeconds':duration,'plate':None}
    status,_=request('POST','/api/home/events',payload); assert status==202
    for _ in range(100):
        status,result=request('GET','/api/events/'+identifier)
        if status==200:
            assert result['status']=='processed',result
            return payload
        time.sleep(.2)
    raise AssertionError('event not processed')
_,snapshot=request('GET','/api/home');old=snapshot['rule']
try:
    rule={'personEnabled':True,'unknownEnabled':False,'departureEnabled':False,'offlineEnabled':False,'startHour':0,'endHour':0,'minimumSeconds':30}
    assert request('PUT','/api/home/rule',rule)[0]==200
    before=request('GET','/api/home')[1]; existing={a['id'] for a in before['alerts']}
    at=datetime.now(timezone.utc)+timedelta(hours=1)
    occupied={(int(datetime.fromisoformat(a['createdAt'].replace('Z','+00:00')).timestamp())//300) for a in before['alerts'] if a['camera']=='Camera sân trước' and a['title']=='Có người gần xe'}
    while int(at.timestamp())//300 in occupied: at+=timedelta(minutes=5)
    send('front','person_near_vehicle',at,10)
    assert {a['id'] for a in request('GET','/api/home')[1]['alerts']}==existing
    payload=send('front','person_near_vehicle',at,45)
    after=request('GET','/api/home')[1];created=[a for a in after['alerts'] if a['id'] not in existing];assert len(created)==1,created
    send('front','person_near_vehicle',at,55)
    status,_=request('POST','/api/home/events',payload);assert status==202
    time.sleep(1)
    after=request('GET','/api/home')[1];assert len([a for a in after['alerts'] if a['id'] not in existing])==1
    assert len([e for e in after['incidents'] if e['eventId']==payload['eventId']])==1
    alert=created[0];assert request('POST','/api/home/alerts/'+alert['id']+'/review',{'status':'false_alarm'})[0]==200
    assert next(a for a in request('GET','/api/home')[1]['alerts'] if a['id']==alert['id'])['status']=='false_alarm'
    send('gate','unknown_vehicle',at);assert len(request('GET','/api/home')[1]['alerts'])==len(after['alerts'])
    assert request('POST','/api/home/events',{'eventId':str(uuid.uuid4()),'cameraId':'invalid','type':'heartbeat','occurredAt':at.isoformat(),'durationSeconds':0})[0]==400
    assert request('PUT','/api/home/rule',{**rule,'startHour':24})[0]==400
    night_rule={**rule,'startHour':23,'endHour':5}
    assert request('PUT','/api/home/rule',night_rule)[0]==200
    vietnam=timezone(timedelta(hours=7));today=datetime.now(vietnam).date()
    daytime=datetime(today.year,today.month,today.day,12,0,tzinfo=vietnam)
    count=len(request('GET','/api/home')[1]['alerts'])
    send('back','person_near_vehicle',daytime,45)
    assert len(request('GET','/api/home')[1]['alerts'])==count
    send('back','heartbeat',datetime.now(timezone.utc))
    assert next(c for c in request('GET','/api/home')[1]['cameras'] if c['id']=='back')['online']
    print('PASS: home events, threshold, schedule, disabled rule, deduplication, review, validation, heartbeat')
finally:
    request('PUT','/api/home/rule',old)
