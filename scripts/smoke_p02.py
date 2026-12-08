#!/usr/bin/env python3
"""Real P0.2 HTTP smoke. Requires a running local Rust backend; never mocks it.
Run `make demo` in another terminal, then `python3 scripts/smoke_p02.py`.
Creates an ephemeral study and datasets in local SQLite (not a production client DB).
"""
from __future__ import annotations
import json
import sys
import urllib.error
import urllib.request
import uuid
from pathlib import Path

HOST='http://127.0.0.1:8080'
ROOT=Path(__file__).resolve().parents[1]

def call(method,path,payload=None):
    body=None if payload is None else json.dumps(payload).encode('utf-8')
    req=urllib.request.Request(HOST+path,data=body,method=method,
        headers={'Content-Type':'application/json','Origin':HOST})
    try:
        with urllib.request.urlopen(req,timeout=90) as response:
            raw=response.read()
            if response.headers.get('Content-Type','').startswith('text/csv'):
                return response.status,raw.decode('utf-8')
            return response.status,json.loads(raw) if raw else None
    except urllib.error.HTTPError as e:
        try: result=json.loads(e.read())
        except (ValueError,UnicodeError): result=None
        return e.code,result

def main():
    status,_=call('GET','/health')
    assert status==200,'Rust server must be running'
    name='Smoke P0.2 '+str(uuid.uuid4())
    status,study=call('POST','/api/v1/studies',{'name':name,'currency':'ISK','timezone':'Atlantic/Reykjavik'})
    assert status==201,(status,study)
    sid=study['id']; base=f'/api/v1/studies/{sid}/datasets'
    status,d=call('POST',base+'/synthetic',{'name':'Leap test','year':2024,'seed':42})
    assert status==201 and d['sample_count']==8784 and d['gap_hours']==0,(status,d)
    did=d['id']
    status,ov=call('GET',f'{base}/{did}/overview')
    assert status==200 and len(ov['days'])==366
    status,series=call('GET',f'{base}/{did}/series?offset=8778&limit=6')
    assert status==200 and len(series['samples'])==6
    status,original=call('GET',f'{base}/{did}/raw')
    assert status==200 and len(original.splitlines())==8785
    example=(ROOT/'samples/gaps-and-outliers.csv').read_text()
    status,data=call('POST',base+'/import',{'name':'QC fixture','filename':'test.csv','source_note':'synthetic smoke fixture','csv':example})
    assert status==201 and data['sample_count']==4 and data['gap_hours']==2 and data['outlier_count']==1,(status,data)
    status,listed=call('GET',base)
    assert status==200 and len(listed)==2
    status,_=call('DELETE',f'{base}/{data["id"]}')
    assert status==204
    status,_=call('GET',f'{base}/{data["id"]}/overview')
    assert status==404
    status,_=call('GET',f'/api/v1/studies/foreign-study/datasets/{did}/raw')
    assert status==404
    print('P0.2 HTTP smoke PASS: study, 8784 hours, 366 days, pagination, original, QC, delete and study scope.')
    print('IMPORTANT: smoke study remains in local SQLite; use a disposable test workspace.')

if __name__=='__main__':
    try:main()
    except Exception as e:
        print('P0.2 HTTP smoke FAILED or NOT EXECUTED:',e,file=sys.stderr)
        sys.exit(1)
