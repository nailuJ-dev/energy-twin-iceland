"""HTTP smoke test against an actually running local Rust API, not a mock."""
import json
import os
from urllib import request, error

BASE=os.environ.get('ENERGYTWIN_BASE_URL','http://127.0.0.1:8080')

def api(method,path,payload=None):
    body=json.dumps(payload).encode() if payload is not None else None
    req=request.Request(BASE+path,method=method,data=body,headers={'Content-Type':'application/json'})
    try:
        with request.urlopen(req,timeout=70) as response:
            return response.status,json.loads(response.read())
    except error.HTTPError as exc:
        raise RuntimeError(f'{method} {path}: {exc.code} {exc.read()[:500]!r}') from exc


def main():
    status,study=api('POST','/api/v1/studies',{'name':'P0.4 smoke (synthetic)','currency':'ISK','timezone':'Atlantic/Reykjavik'})
    assert status==201
    sid=study['id']
    s_path=f'/api/v1/studies/{sid}/sources'
    assert api('POST',s_path,{'name':'Geo','kind':'geothermal','min_mwth':0.,'max_mwth':9.,'variable_cost_per_mwhth':10.})[0]==201
    _,dataset=api('POST',f'/api/v1/studies/{sid}/datasets/synthetic',{'name':'P0.4 synthetic','year':2025,'seed':7})
    url=f'/api/v1/studies/{sid}/optimizations'
    content={'dataset_id':dataset['id'],'max_hours':24,'use_storage':False}
    status,run=api('POST',url,content)
    assert status==201 and run['status']=='optimal',run
    assert len(run['result']['hours'])==24
    assert run['result']['totals']['max_abs_balance_residual_mwhth'] < 1e-5
    second,idempotent=api('POST',url,content)
    assert second==200 and idempotent['id']==run['id']
    r=api('GET',f"{url}/{run['id']}/export")[1]
    assert r['input_sha256']==run['input_sha256']
    print(json.dumps({'status':'PASS','id':run['id'],'cost':run['optimal_cost'],'dataset_kind':'synthetic'},indent=2))

if __name__=='__main__':main()
