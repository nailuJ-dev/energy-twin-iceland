"""P0.3 canonical deterministic thermal reference simulation. NOT an optimizer."""
import sys, json, math
from datetime import datetime, timedelta, timezone
MODEL_VERSION = 'p0.3.0'
class InputError(ValueError): pass

def finite(value, key, lo=0.0, hi=1e6):
    if type(value) not in (int,float): raise InputError(key+' must be numeric')
    try: n=float(value)
    except (OverflowError, ValueError) as exc: raise InputError(key+' out of range') from exc
    if not math.isfinite(n) or not lo<=n<=hi: raise InputError(key+' out of range')
    return n

def hourly_source_limits(hour, source_ids):
    """Return validated per-source availability in [0, 1] for this UTC hour.

    A value applies to BOTH must-run minimum and maximum output. Absent source
    identifiers imply full availability. This is a dispatch scenario assumption,
    not a source reliability model or automatic reading of uploaded production.
    """
    factors = hour.get('source_availability', {})
    if not isinstance(factors, dict): raise InputError('source_availability must be an object')
    if any(k not in source_ids for k in factors): raise InputError('unknown source availability id')
    return {sid: finite(value, 'source availability', 0.0, 1.0) for sid, value in factors.items()}


def compute(inp):
    if not isinstance(inp,dict) or inp.get('model_version')!=MODEL_VERSION: raise InputError('model_version invalid')
    ss=inp.get('sources'); hours=inp.get('hours'); storage=inp.get('storage')
    if not isinstance(ss,list) or not 1<=len(ss)<=64: raise InputError('sources count')
    if not isinstance(hours,list) or not 1<=len(hours)<=8784: raise InputError('hours count')
    sources=[]; seen=set()
    for s in ss:
        if not isinstance(s,dict): raise InputError('source object')
        sid=s.get('id')
        if not isinstance(sid,str) or not sid or sid in seen: raise InputError('source id')
        seen.add(sid)
        mini=finite(s.get('min_mwth'),'source minimum'); maxi=finite(s.get('max_mwth'),'source maximum')
        cost=finite(s.get('variable_cost_per_mwhth'),'source cost')
        if maxi<=0 or mini>maxi: raise InputError('invalid min/max')
        sources.append((cost,sid,mini,maxi))
    sources.sort()
    if storage is not None and not isinstance(storage,dict): raise InputError('storage object')
    if storage is not None:
        cap=finite(storage.get('capacity_mwhth'),'capacity'); cp=finite(storage.get('charge_mwth'),'charge power')
        dp=finite(storage.get('discharge_mwth'),'discharge power'); ce=finite(storage.get('charge_efficiency'),'charge efficiency')
        de=finite(storage.get('discharge_efficiency'),'discharge efficiency'); soc=finite(storage.get('initial_soc_mwhth'),'initial SOC')
        if cap<=0 or cp<=0 or dp<=0 or not 0.0001<=ce<=1 or not 0.0001<=de<=1 or soc>cap:raise InputError('storage constraints')
    else:cap=cp=dp=soc=0.;ce=de=1.
    totals={k:0. for k in ('demand_mwhth','served_mwhth','unserved_mwhth','generation_mwhth','charged_mwhth','discharged_mwhth','curtailed_mwhth','variable_cost','peak_demand_mwth','max_abs_balance_residual_mwhth','final_soc_mwhth')}
    output=[]; previous=None
    for index,h in enumerate(hours):
        if not isinstance(h,dict):raise InputError('hour object')
        label=h.get('timestamp_utc')
        if not isinstance(label,str) or not label.endswith('Z'):raise InputError('UTC timestamp')
        try: instant=datetime.fromisoformat(label.replace('Z','+00:00'))
        except ValueError as exc:raise InputError('timestamp') from exc
        if instant.tzinfo!=timezone.utc or instant.minute or instant.second or instant.microsecond:raise InputError('UTC hourly alignment')
        if previous is not None and instant-previous!=timedelta(hours=1):raise InputError('missing or repeated hour')
        previous=instant
        demand=finite(h.get('demand_mwth'),'hour demand'); beginning=soc
        factors=hourly_source_limits(h,seen)
        bounds={sid:(mini*factors.get(sid,1.),maxi*factors.get(sid,1.)) for _,sid,mini,maxi in sources}
        dispatch={sid:bounds[sid][0] for _,sid,mini,_ in sources}
        minimum=sum(dispatch.values());charge=discharge=unserved=curtailed=0.
        if minimum>demand:
            surplus=minimum-demand
            charge=min(surplus,cp,max(0.,(cap-soc)/ce))
            soc+=charge*ce;curtailed=max(0.,surplus-charge)
        else:
            residual=demand-minimum
            discharge=min(residual,dp,soc*de)
            soc-=discharge/de; residual-=discharge
            for _,sid,_,maxi in sources:
                if residual<=1e-9:break
                additional=min(max(0.,residual),bounds[sid][1]-dispatch[sid]);dispatch[sid]+=additional;residual-=additional
            unserved=max(0.,residual)
        soc=max(0.,min(cap,soc))
        generation=sum(dispatch.values());served=max(0.,demand-unserved)
        cost=math.fsum(dispatch[sid]*c for c,sid,_,_ in sources)
        balance=generation+discharge+unserved-demand-charge-curtailed
        soc_balance=soc-beginning-charge*ce+discharge/de
        if abs(balance)>1e-6*max(1.,generation,demand) or abs(soc_balance)>1e-6*max(1.,cap):raise ArithmeticError('conservation violation')
        output.append({'timestamp_utc':label,'sources_mwth':dispatch,'demand_mwth':demand,'generation_mwth':generation,'charge_mwth':charge,'discharge_mwth':discharge,'unserved_mwth':unserved,'served_mwth':served,'curtailed_mwth':curtailed,'soc_start_mwhth':beginning,'soc_end_mwhth':soc,'variable_cost':cost,'balance_residual_mwhth':balance})
        for key,value in [('demand_mwhth',demand),('served_mwhth',served),('unserved_mwhth',unserved),('generation_mwhth',generation),('charged_mwhth',charge),('discharged_mwhth',discharge),('curtailed_mwhth',curtailed),('variable_cost',cost)]:totals[key]+=value
        totals['peak_demand_mwth']=max(totals['peak_demand_mwth'],demand)
        totals['max_abs_balance_residual_mwhth']=max(totals['max_abs_balance_residual_mwhth'],abs(balance))
    totals['final_soc_mwhth']=soc
    return {'model_version':MODEL_VERSION,'method':'deterministic_must_run_storage_first_heuristic','status':'infeasible' if totals['unserved_mwhth']>1e-8 else 'feasible','totals':totals,'hours':output,'assumptions':{'timestep_hours':1,'storage_self_discharge_per_hour':0,'storage_ending_state_constraint':'none','source_minimum_semantics':'must_run','production_csv_role':'context_only','price_csv_role':'context_only','optimisation':'not_performed','controller':'not_a_plant_controller'}}

def main():
    try:
        b=sys.stdin.buffer.read(3_000_001)
        if len(b)>3_000_000:raise InputError('3MB input limit')
        result=compute(json.loads(b))
        sys.stdout.write(json.dumps(result,separators=(',',':'),allow_nan=False));return 0
    except (InputError,TypeError,json.JSONDecodeError) as err:
        sys.stderr.write('Invalid simulation input: '+str(err)+'\n');return 2
    except (ArithmeticError,ValueError,OverflowError) as err:
        sys.stderr.write('Numerical failure: '+str(err)+'\n');return 3
if __name__=='__main__':raise SystemExit(main())
