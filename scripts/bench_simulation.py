"""Microbenchmark only Python compute (not HTTP, DB, UI, optimization)."""
import sys,json,platform,statistics,time,argparse
from datetime import datetime,timedelta,timezone
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'services/solver'))
from thermal import compute
p=argparse.ArgumentParser();p.add_argument('--hours',type=int,choices=[24,168,8760,8784],default=8760);p.add_argument('--repeats',type=int,default=7);args=p.parse_args()
if not 3<=args.repeats<=30:raise SystemExit('repeats must be in [3,30]')
start=datetime(2024,1,1,tzinfo=timezone.utc)
model={'model_version':'p0.3.0','sources':[{'id':'base','min_mwth':3,'max_mwth':5,'variable_cost_per_mwhth':12},{'id':'backup','min_mwth':0,'max_mwth':5,'variable_cost_per_mwhth':30}],'storage':{'capacity_mwhth':20,'charge_mwth':3,'discharge_mwth':3,'charge_efficiency':.95,'discharge_efficiency':.9,'initial_soc_mwhth':10},'hours':[{'timestamp_utc':(start+timedelta(hours=i)).strftime('%Y-%m-%dT%H:%M:%SZ'),'demand_mwth':6+(i%24)*.05} for i in range(args.hours)]}
compute(model);measure=[]
for _ in range(args.repeats):
 t=time.perf_counter();v=compute(model);measure.append(round((time.perf_counter()-t)*1e3,4))
 assert v['totals']['max_abs_balance_residual_mwhth']<1e-6
r={'scope':'in-process Python thermal compute; excludes worker spawn/serialization, HTTP, DB, UI and optimisation','date_utc':datetime.now(timezone.utc).isoformat(),'python':platform.python_version(),'platform':platform.platform(),'hours':args.hours,'sources':2,'warmup':1,'repetitions':args.repeats,'milliseconds':measure,'median_ms':statistics.median(measure),'min_ms':min(measure),'max_ms':max(measure),'balance_residual_mwhth':v['totals']['max_abs_balance_residual_mwhth']}
dst=Path(__file__).resolve().parents[1]/'benchmarks/raw/p03-python-thermal-8760.json';dst.parent.mkdir(parents=True,exist_ok=True);dst.write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
