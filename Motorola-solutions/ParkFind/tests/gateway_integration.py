#!/usr/bin/env python3
"""Docker integration: persisted outbox, duplicate conflict and real broker outage."""
import json, subprocess, time, urllib.request, urllib.error, uuid
from datetime import datetime, timezone
GATEWAY='http://localhost:8081'; API='http://localhost:8080'
def request(base,method,path,body=None):
 req=urllib.request.Request(base+path,None if body is None else json.dumps(body).encode(),{'Content-Type':'application/json'},method=method)
 try:
  with urllib.request.urlopen(req,timeout=15) as r:return r.status,json.loads(r.read())
 except urllib.error.HTTPError as e:return e.code,json.loads(e.read())
def wait(predicate,timeout=90):
 end=time.monotonic()+timeout;error=None
 while time.monotonic()<end:
  try:
   if predicate():return
  except (urllib.error.URLError,OSError) as ex:error=ex
  time.sleep(1)
 raise AssertionError(f'timed out waiting; last error={error}')
def cmd(*args):subprocess.run(['docker','compose',*args],check=True,stdout=subprocess.DEVNULL)
def new_event():return {'eventId':str(uuid.uuid4()),'cameraId':'back','type':'heartbeat','occurredAt':datetime.now(timezone.utc).isoformat(),'durationSeconds':0,'plate':None}
def status():return request(GATEWAY,'GET','/status')[1]
def processed(event):return request(API,'GET','/api/events/'+event['eventId'])[0]==200
wait(lambda:request(GATEWAY,'GET','/health')[0]==200)
initial_paused=status()['paused']
try:
 # The simulation pause is durable, as is the queue itself.
 assert request(GATEWAY,'PUT','/connection',{'paused':True})[0]==200
 time.sleep(2)
 baseline=status()['pending'];one=new_event()
 assert request(GATEWAY,'POST','/events',one)[0]==202
 assert request(GATEWAY,'POST','/events',one)[0]==200
 assert request(GATEWAY,'POST','/events',{**one,'cameraId':'front'})[0]==409
 assert status()['pending']==baseline+1
 cmd('restart','gateway');wait(lambda:request(GATEWAY,'GET','/health')[0]==200)
 assert status()['paused'] and status()['pending']==baseline+1
 assert request(GATEWAY,'PUT','/connection',{'paused':False})[0]==200
 wait(lambda:processed(one));wait(lambda:status()['pending']==baseline)
 # Stop the broker, not the gateway or database. Restore it even if a check fails.
 cmd('stop','kafka')
 try:
  wait(lambda:status()['brokerState']=='offline',timeout=35)
  two=new_event();assert request(GATEWAY,'POST','/events',two)[0]==202
  assert status()['pending']>=1
  cmd('restart','gateway');wait(lambda:request(GATEWAY,'GET','/health')[0]==200)
  assert status()['pending']>=1 and not processed(two)
 finally:cmd('start','kafka')
 wait(lambda:processed(two),timeout=120)
 wait(lambda:status()['pending']==baseline,timeout=120)
 print('PASS: durable SQLite enqueue, duplicate/conflict, pause, gateway restart, actual Kafka outage, recovery and processing')
finally:
 request(GATEWAY,'PUT','/connection',{'paused':initial_paused})
