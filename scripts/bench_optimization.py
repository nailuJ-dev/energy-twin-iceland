"""Reproducible microbenchmark: Python optimizer only, never HTTP/frontend."""
import argparse
import hashlib
import json
import os
import platform
import statistics
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'services/solver'))
from optimise import compute
import numpy, scipy

parser=argparse.ArgumentParser()
parser.add_argument('--hours',type=int,choices=[24,168,8760,8784],default=8760)
parser.add_argument('--repeats',type=int,default=7)
parser.add_argument('--output',type=Path)
args=parser.parse_args()
if not 3 <= args.repeats <= 30:raise SystemExit('repeats must be 3..30')
start=datetime(2024,1,1,tzinfo=timezone.utc)
hours=[]
for i in range(args.hours):
    hours.append({'timestamp_utc':(start+timedelta(hours=i)).strftime('%Y-%m-%dT%H:%M:%SZ'),
                  'demand_mwth':8. if 17<=i%24<22 else 3.})
payload={'model_version':'p0.4.0',
         'sources':[{'id':'geo','min_mwth':0.,'max_mwth':5.,'variable_cost_per_mwhth':10.},
                    {'id':'peak','min_mwth':0.,'max_mwth':6.,'variable_cost_per_mwhth':80.}],
         'storage':{'capacity_mwhth':20.,'charge_mwth':4.,'discharge_mwth':4.,
                    'charge_efficiency':.95,'discharge_efficiency':.9,'initial_soc_mwhth':3.},
         'hours':hours,'dataset_kind':'synthetic','currency':'ISK'}
source=json.dumps(payload,sort_keys=True,separators=(',',':')).encode()
input_hash=hashlib.sha256(source).hexdigest()
compute(payload)
measure=[]; last=None
for _ in range(args.repeats):
    t=time.perf_counter(); last=compute(payload); measure.append(round((time.perf_counter()-t)*1000,3))
assert last['status']=='optimal' and last['totals']['max_abs_balance_residual_mwhth'] < 1e-5
out={'scope':'in-process Python SciPy/HiGHS cost optimization only; excludes process launch/HTTP/DB/UI',
     'timestamp_utc':datetime.now(timezone.utc).isoformat(),'python':platform.python_version(),
     'numpy':numpy.__version__,'scipy':scipy.__version__,'os':platform.platform(),
     'cpu':platform.processor() or 'not reported','cpu_count':os.cpu_count(),
     'hours':args.hours,'sources':2,'storage':True,'seed':'fixed deterministic 24h pattern, no RNG',
     'input_sha256':input_hash,'warmup':1,'repeats':args.repeats,'milliseconds':measure,
     'median_ms':statistics.median(measure),'min_ms':min(measure),'max_ms':max(measure),
     'status':last['status'],'method':last['method'],
     'variable_cost':last['totals']['variable_cost'],
     'reference_cost':last['reference']['reference_variable_cost'],
     'max_abs_balance_residual_mwhth':last['totals']['max_abs_balance_residual_mwhth']}
if args.output:
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out,indent=2))
