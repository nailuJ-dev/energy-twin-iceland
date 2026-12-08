#!/usr/bin/env python3
"""Generate illustrative synthetic report fixture using the real P0.5 solver."""
import hashlib
import csv
import io
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'services'/'solver'))
from scenarios import compute


def csv_from_hours(hours):
    buf=io.StringIO(newline='')
    writer=csv.writer(buf,lineterminator='\n')
    writer.writerow(['timestamp','demand_mwth','production_mwth','temperature_c','price_per_mwhth'])
    for item in hours:
        writer.writerow([item['timestamp_utc'],item['demand_mwth'],0,0,0])
    return buf.getvalue()


def make_bundle(infeasible=False):
    time=datetime(2025,2,1,tzinfo=timezone.utc)
    src=[{'id':'geo','name':'Reykjavík geothermal','kind':'geothermal','min_mwth':0.,'max_mwth':4.,'variable_cost_per_mwhth':900.},
         {'id':'backup','name':'Reserve heating','kind':'boiler','min_mwth':0.,'max_mwth':8.,'variable_cost_per_mwhth':3000.}]
    hours=[{'timestamp_utc':(time+timedelta(hours=i)).strftime('%Y-%m-%dT%H:%M:%SZ'),
            'demand_mwth':2. if i%6<4 else 7.} for i in range(24)]
    dataset_sha=hashlib.sha256(csv_from_hours(hours).encode('utf-8')).hexdigest()
    engine=hashlib.sha256()
    for name in ('scenarios.py','optimise.py','thermal.py'):
        code=(ROOT/'services'/'solver'/name).read_bytes()
        engine.update(len(code).to_bytes(8,'little'))
        engine.update(code)
    case={'model_version':'p0.5.0','study_id':'demo-study-id','dataset_id':'demo-dataset-id',
          'dataset_sha256':dataset_sha,'dataset_kind':'synthetic','currency':'ISK','allow_flagged_data':False,
          'sources':src,'hours':hours,'storage':None,'baseline_use_storage':False,
          'terminal_soc_policy':'free',
          'variant':{'kind':'partial_outage','source_id':'geo','availability_fraction':0.0,'start_hour':0,'duration_hours':24} if infeasible else
                    {'kind':'demand_change','demand_multiplier':1.25}}
    if infeasible:
        case['sources']=src[:1]
    result=compute(case)
    def digest(x):
        return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
    return {'schema_version':'p0.6.0','study':{'id':'demo-study-id','name':'Illustrative Reykjavík heat site',
        'timezone':'Atlantic/Reykjavik','currency':'ISK'},
       'run':{'id':'demo-run-infeasible' if infeasible else 'demo-run-feasible',
              'study_id':'demo-study-id','dataset_id':'demo-dataset-id','created_at':'2026-11-19T14:00:00Z',
              'sample_count':len(hours),'dataset_sha256':dataset_sha,'input_sha256':digest(case),
              'engine_sha256':engine.hexdigest(),'model_version':'p0.5.0','scenario_kind':case['variant']['kind'],
              'status':result['status'],'input':case,'result':result}}


def main():
    (ROOT/'tests'/'fixtures'/'p06-source-24h.csv').write_text(
        csv_from_hours(make_bundle(False)['run']['input']['hours']),encoding='utf-8')
    for inf in (False,True):
        path=ROOT/'tests'/'fixtures'/('p06-infeasible.json' if inf else 'p06-feasible.json')
        path.write_text(json.dumps(make_bundle(inf),ensure_ascii=False,separators=(',',':'),sort_keys=True),encoding='utf-8')
        print(path, path.stat().st_size)

if __name__=='__main__':main()
