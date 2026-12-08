#!/usr/bin/env python3
"""Real localhost HTTP smoke for P0.5. Requires started Rust API; never a mock."""
import json
import os
from urllib import request,error

BASE=os.environ.get('ENERGYTWIN_BASE_URL','http://127.0.0.1:8080')

def api(method,path,payload=None,expected=None):
    data=json.dumps(payload).encode() if payload is not None else None
    req=request.Request(BASE+path,method=method,data=data,headers={'Content-Type':'application/json'})
    try:
        with request.urlopen(req,timeout=150) as resp:
            response=resp.status,json.loads(resp.read())
    except error.HTTPError as exc:
        code=exc.code
        raise RuntimeError(f'{method} {path}: unexpected {code}: {exc.read()[:800]!r}') from exc
    if expected and response[0]!=expected: raise AssertionError((method,path,response[0],expected))
    return response


def main():
    _,study=api('POST','/api/v1/studies',{'name':'P05 synthetic scenario smoke','currency':'ISK','timezone':'Atlantic/Reykjavik'},201)
    sid=study['id']
    _,src=api('POST',f'/api/v1/studies/{sid}/sources',{
        'name':'Thermal source','kind':'geothermal','min_mwth':0.,'max_mwth':1000.,
        'variable_cost_per_mwhth':4.},201)
    _,data=api('POST',f'/api/v1/studies/{sid}/datasets/synthetic',{'name':'P05 deterministic year','year':2025,'seed':25},201)
    url=f'/api/v1/studies/{sid}/scenarios'
    payload={'dataset_id':data['id'],'max_hours':24,'baseline_use_storage':False,
             'variant':{'kind':'demand_change','demand_multiplier':1.1}}
    _,run=api('POST',url,payload,201)
    assert run['status']=='compared' and run['result']['model_version']=='p0.5.0'
    assert run['result']['summary']['strictly_comparable_operating_cost']
    assert run['result']['summary']['variable_cost_delta']>0
    assert run['result']['reference']['totals']['unserved_mwhth']<1e-5
    _,again=api('POST',url,payload,200)
    assert run['id']==again['id']
    _,exported=api('GET',f"{url}/{run['id']}/export",None,200)
    assert exported['input_sha256']==run['input_sha256']
    outage={'dataset_id':data['id'],'max_hours':24,'baseline_use_storage':False,
            'variant':{'kind':'partial_outage','source_id':src['id'],
                       'availability_fraction':0.,'start_hour':0,'duration_hours':24}}
    _,bad=api('POST',url,outage,201)
    assert bad['status']=='not_strictly_comparable' and bad['variable_cost_delta'] is None
    assert bad['result']['variant']['diagnostic']['totals']['unserved_mwhth']>0
    print(json.dumps({'smoke':'PASS','source':'actual localhost Rust API','study_id':sid,
                      'strict_run_id':run['id'],'infeasible_run_id':bad['id']},indent=2))

if __name__=='__main__':main()
