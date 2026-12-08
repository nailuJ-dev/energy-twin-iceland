#!/usr/bin/env python3
"""Raw, CPU-only P0.6 report benchmarks; no server/browsers and no field data."""
from __future__ import annotations
import hashlib
import json
import platform
import statistics
import sys
import time
from datetime import datetime,timedelta,timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'services'/'reports'))
sys.path.insert(0,str(ROOT/'services'/'solver'))
from render import render, canonical
from scenarios import compute
from build_p06_fixture import make_bundle, csv_from_hours


def bench(hours,formats,repeat):
    bundle=make_bundle()
    if hours!=24:
        source=bundle['run']['input']
        start=datetime(2025,1,1,tzinfo=timezone.utc)
        source['hours']=[{'timestamp_utc':(start+timedelta(hours=i)).strftime('%Y-%m-%dT%H:%M:%SZ'),
                          'demand_mwth':3.+(3. if i%24>=16 else 0.)} for i in range(hours)]
        bundle['run']['sample_count']=hours
        digest=hashlib.sha256(csv_from_hours(source['hours']).encode('utf-8')).hexdigest()
        source['dataset_sha256']=digest
        bundle['run']['dataset_sha256']=digest
        bundle['run']['input_sha256']=hashlib.sha256(canonical(source)).hexdigest()
        bundle['run']['result']=compute(source)
        bundle['run']['status']=bundle['run']['result']['status']
    outputs={}
    for kind in formats:
        render(bundle,kind)  # single warmup, not included in samples
        samples=[]
        for _ in range(repeat):
            t=time.perf_counter()
            output=render(bundle,kind)
            samples.append((time.perf_counter()-t)*1000)
        outputs[kind]={'ms':[round(x,3) for x in samples], 'median_ms':round(statistics.median(samples),3),
                       'min_ms':round(min(samples),3), 'max_ms':round(max(samples),3),
                       'output_bytes':len(output), 'output_sha256':hashlib.sha256(output).hexdigest()}
    import scipy,reportlab
    return {'stage':'p0.6','measurement':'Python report worker in-process; NOT the API/SQLite/browser path',
            'input_kind':'synthetic_from_real_P0.5_solver','hours':hours,'source_count':2,
            'repetitions':repeat,'warmups':1,'concurrency':1,'currency':'ISK',
            'python':sys.version.split()[0],'scipy':scipy.__version__,'reportlab':reportlab.Version,
            'OS':platform.platform(),'CPU':platform.processor() or 'not reported',
            'report_bundle_sha256':hashlib.sha256(canonical(bundle)).hexdigest(),
            'results':outputs, 'warning':'Small n, no p95/p99. Solver creation, dependency install, HTTP, database, PDF visual inspection and browser excluded.'}


def main():
    dest=ROOT/'benchmarks'/'raw';dest.mkdir(parents=True,exist_ok=True)
    for hours in (24,168,8760):
        r=bench(hours,('html','pdf','csv','manifest'),3)
        p=dest/f'p06-report-{hours}.json'
        p.write_text(json.dumps(r,indent=2,ensure_ascii=False)+'\n')
        print('hours',hours,'medians', {k:v['median_ms'] for k,v in r['results'].items()})

if __name__=='__main__':main()
