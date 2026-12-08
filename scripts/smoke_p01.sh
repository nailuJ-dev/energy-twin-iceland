#!/bin/sh
# Start an actual API before this smoke test; do not fake server responses.
set -eu
python3 - <<'PY'
import json, urllib.request, uuid
root='http://127.0.0.1:8080'
def req(path,method='GET',body=None):
    raw=json.dumps(body).encode() if body is not None else None
    with urllib.request.urlopen(urllib.request.Request(root+path, method=method, data=raw,
          headers={'Content-Type':'application/json'} if raw else {}),timeout=5) as resp:
        return resp.status,json.load(resp)
status,created=req('/api/v1/studies','POST',{'name':'Smoke '+str(uuid.uuid4()),'currency':'ISK','timezone':'Atlantic/Reykjavik'})
assert status==201
id=created['id']
status,src=req(f'/api/v1/studies/{id}/sources','POST',{'name':'Test geothermal','kind':'geothermal','min_mwth':0,'max_mwth':6,'variable_cost_per_mwhth':12})
assert status==201
status,detail=req(f'/api/v1/studies/{id}')
assert status==200 and detail['installed_capacity_mwth']==6.0 and detail['simulation_status']=='heuristic_p03_available'
status,export=req(f'/api/v1/studies/{id}/export')
assert status==200 and export==detail
print('PASS: actual localhost API -> persisted SQLite -> config JSON export')
PY
