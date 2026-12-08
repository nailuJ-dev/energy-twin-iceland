#!/usr/bin/env python3
"""Inspect local Python-only performance. Never conflated with Rust/API/UI latency."""
import argparse
import json
import os
import platform
import statistics
import sys
import time
from datetime import datetime,timedelta,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'services/solver'))
from scenarios import compute
import scipy,numpy


def payload(n):
    t=datetime(2025,1,1,tzinfo=timezone.utc)
    demand=[5. if i%24<10 else 8. for i in range(n)]
    return {'model_version':'p0.5.0','currency':'ISK','dataset_kind':'synthetic',
            'baseline_use_storage':False,
            'sources':[{'id':'geothermal','min_mwth':0.,'max_mwth':6.,'variable_cost_per_mwhth':2.},
                       {'id':'backup','min_mwth':0.,'max_mwth':10.,'variable_cost_per_mwhth':12.}],
            'storage':None,'hours':[{'timestamp_utc':(t+timedelta(hours=i)).strftime('%Y-%m-%dT%H:%M:%SZ'),
                                  'demand_mwth':d} for i,d in enumerate(demand)],
            'variant':{'kind':'partial_outage','source_id':'geothermal','availability_fraction':0.4,
                       'start_hour':max(0,min(12,n-1)),'duration_hours':min(12,n-max(0,min(12,n-1)))}}


def run(horizon,repeats):
    inp=payload(horizon)
    compute(inp) # warm up
    times=[]
    for _ in range(repeats):
        started=time.perf_counter()
        out=compute(inp)
        times.append(round((time.perf_counter()-started)*1000,3))
        assert out['status']=='compared'
        assert out['reference']['solver']['feasible_solution_independently_checked']
        assert out['variant']['solver']['feasible_solution_independently_checked']
    return {'horizon_hours':horizon,'model':'two_sources_no_storage_two_strict_highs_lp_solves',
            'repeat_count':repeats,'warmup':1,'times_ms':times,
            'median_ms':round(statistics.median(times),3),
            'min_ms':min(times),'max_ms':max(times),
            'method':'python_scenarios_compute_only_no_rust_sqlite_http_ui',
            'cpu_model':platform.processor() or 'not reported',
            'platform':platform.platform(),'python':sys.version.split()[0],
            'numpy':numpy.__version__,'scipy':scipy.__version__,
            'cpu_count':os.cpu_count(),
            'dataset':'deterministic_synthetic_no_field_calibration'}

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--hours',type=int,choices=[24,168,8760,8784],default=24)
    parser.add_argument('--repeats',type=int,default=5)
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    if not 1<=args.repeats<=20: parser.error('repeats must be 1..20')
    result=run(args.hours,args.repeats)
    if args.output:
        args.output.parent.mkdir(parents=True,exist_ok=True)
        args.output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))
