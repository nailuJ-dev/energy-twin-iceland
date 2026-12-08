"""P0.5 evidence-first thermal scenario comparisons, NOT plant dispatch advice.

Only explicit deterministic perturbations are applied. Each scenario is solved
independently using the SAME P0.4 strict optimization/physics-audit code. An
infeasible run never contributes an alleged saving or a feasible cost delta.
"""
import copy
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from optimise import compute as optimize, InputError, SolveError

VERSION = 'p0.5.0'
ALLOWED_VARIANTS = ('cold_snap', 'demand_change', 'partial_outage', 'add_storage')


def number(value, field, low, high, *, strict_low=False):
    if type(value) not in (float, int) or not math.isfinite(value):
        raise InputError(f'{field} must be finite and numeric')
    if not (low < value <= high if strict_low else low <= value <= high):
        raise InputError(f'{field} outside permitted range [{low},{high}]')
    return float(value)


def integer(value, field, low, high):
    if type(value) is not int or value < low or value > high:
        raise InputError(f'{field} outside permitted integer bounds')
    return value


def keys(obj, allowed, required, context):
    if not isinstance(obj, dict) or set(obj) - set(allowed) or set(required) - set(obj):
        raise InputError(f'invalid {context} fields')


def window(variant, hours):
    raw_start = variant.get('start_hour')
    start = integer(0 if raw_start is None else raw_start, 'start_hour', 0, hours - 1)
    raw_duration = variant.get('duration_hours')
    duration = integer(hours - start if raw_duration is None else raw_duration, 'duration_hours', 1, hours - start)
    return start, start + duration


def storage_spec(raw):
    fields = ('capacity_mwhth','charge_mwth','discharge_mwth',
              'charge_efficiency','discharge_efficiency','initial_soc_mwhth')
    keys(raw, fields, fields, 'added storage')
    data = {k: number(raw[k], k, 0, 1e6, strict_low=k not in ('initial_soc_mwhth',))
            for k in fields}
    for k in ('charge_efficiency','discharge_efficiency'):
        if data[k] > 1: raise InputError('storage efficiency cannot exceed 1')
    if data['initial_soc_mwhth'] > data['capacity_mwhth']:
        raise InputError('initial SOC exceeds capacity')
    return data


def changed_inputs(inp):
    keys(inp, ('model_version','study_id','dataset_id','dataset_sha256','dataset_kind',
               'currency','allow_flagged_data','hours','sources','storage',
               'baseline_use_storage','terminal_soc_policy','variant'),
         ('model_version','hours','sources','variant','baseline_use_storage'), 'scenario input')
    if inp.get('model_version') != VERSION: raise InputError('P0.5 model_version required')
    if type(inp['baseline_use_storage']) is not bool: raise InputError('baseline_use_storage boolean required')
    policy = inp.get('terminal_soc_policy','free')
    if policy not in ('free','at_least_initial'): raise InputError('terminal SOC policy invalid')
    original_storage = inp.get('storage')
    if not inp['baseline_use_storage'] or not original_storage:
        if policy == 'at_least_initial': raise InputError('terminal policy requires baseline storage')
        base_storage = None
    else:
        base_storage = original_storage
    hours = inp['hours']
    if not isinstance(hours,list) or not 1 <= len(hours) <= 8784:
        raise InputError('invalid scenario horizon')
    variant = inp['variant']
    if not isinstance(variant,dict) or variant.get('kind') not in ALLOWED_VARIANTS:
        raise InputError('unknown scenario variant')
    kind = variant['kind']
    scenarios = {'model_version':'p0.4.0','sources':copy.deepcopy(inp['sources']),
                 'hours':copy.deepcopy(hours), 'storage':base_storage,
                 'use_storage':base_storage is not None,'terminal_soc_policy':policy,
                 'dataset_kind':inp.get('dataset_kind','unknown'),
                 'currency':inp.get('currency','UNSPECIFIED')}
    changed = copy.deepcopy(scenarios)
    assumptions = []
    if kind == 'cold_snap':
        keys(variant, ('kind','demand_multiplier','start_hour','duration_hours'),
             ('kind','demand_multiplier'), kind)
        multiplier = number(variant['demand_multiplier'],'demand_multiplier',1.,3.,strict_low=True)
        start, end = window(variant,len(hours))
        for i in range(start,end):
            new = float(changed['hours'][i]['demand_mwth']) * multiplier
            if not math.isfinite(new) or new > 1e6: raise InputError('scaled demand exceeds model bounds')
            changed['hours'][i]['demand_mwth'] = new
        assumptions.append('Cold snap is a user-specified demand multiplier, not a weather-to-demand forecast')
        assumptions.append(f'UTC hour indices [{start},{end}) multiplied by {multiplier:g}')
    elif kind == 'demand_change':
        keys(variant, ('kind','demand_multiplier'),('kind','demand_multiplier'),kind)
        multiplier = number(variant['demand_multiplier'],'demand_multiplier',0.25,2.5)
        for h in changed['hours']:
            new = float(h['demand_mwth']) * multiplier
            if not math.isfinite(new) or new > 1e6: raise InputError('scaled demand exceeds model bounds')
            h['demand_mwth'] = new
        assumptions.append(f'All hours use demand multiplier {multiplier:g}, no forecast calibration')
    elif kind == 'partial_outage':
        keys(variant, ('kind','source_id','availability_fraction','start_hour','duration_hours'),
             ('kind','source_id','availability_fraction'),kind)
        sid = variant['source_id']
        if type(sid) is not str or sid not in {s['id'] for s in changed['sources']}:
            raise InputError('outage source_id must match a study source')
        fraction = number(variant['availability_fraction'],'availability_fraction',0.,1.)
        start, end = window(variant,len(hours))
        for i in range(start,end):
            previous = changed['hours'][i].setdefault('source_availability',{})
            previous[sid] = min(fraction, previous.get(sid,1.))
        assumptions.append(f'Source {sid} available at {fraction:g} of minimum AND maximum from hour {start} to {end-1}')
        assumptions.append('No repair, ramp, temperature or probabilistic reliability model')
    else:
        keys(variant, ('kind','storage'),('kind','storage'),kind)
        if scenarios['storage'] is not None:
            raise InputError('add_storage requires a no-storage baseline')
        changed['storage'] = storage_spec(variant['storage'])
        if changed['storage']['initial_soc_mwhth'] != 0.:
            raise InputError('Added storage must start empty to avoid unpriced initial energy')
        changed['use_storage'] = True
        assumptions.append('Storage is added to a no-storage reference; CAPEX and maintenance are excluded')
        assumptions.append('Added storage starts empty; terminal SOC is free and leftover energy is not credited')
    return scenarios,changed,assumptions


def simple_summary(result):
    strict = result['status'] == 'optimal'
    totals = result['totals'] if strict else result['diagnostic']['totals']
    return {'status': result['status'], 'strictly_feasible': strict,
            'demand_mwhth':totals['demand_mwhth'],
            'served_mwhth':totals['served_mwhth'],
            'unserved_mwhth':totals['unserved_mwhth'],
            'peak_demand_mwth':totals['peak_demand_mwth'],
            'variable_cost':totals['variable_cost'] if strict else None,
            'diagnostic_cost_not_feasible': None if strict else totals['variable_cost'],
            'end_soc_mwhth':totals['final_soc_mwhth'],
            'max_abs_balance_residual_mwhth':totals['max_abs_balance_residual_mwhth']}


def compute(inp):
    reference_in, variant_in, notes = changed_inputs(inp)
    base = optimize(reference_in)
    variant = optimize(variant_in)
    baseline = simple_summary(base)
    comparison = simple_summary(variant)
    comparable = baseline['strictly_feasible'] and comparison['strictly_feasible']
    delta = (comparison['variable_cost'] - baseline['variable_cost']) if comparable else None
    summary = {'reference':baseline,'variant':comparison,
               'strictly_comparable_operating_cost':comparable,
               'variable_cost_delta':delta,
               'cost_delta_pct':(100*delta/baseline['variable_cost'] if comparable and baseline['variable_cost']>0 else None),
               'demand_delta_mwhth':comparison['demand_mwhth']-baseline['demand_mwhth'],
               'unserved_delta_mwhth':comparison['unserved_mwhth']-baseline['unserved_mwhth'],
               'peak_demand_delta_mwth':comparison['peak_demand_mwth']-baseline['peak_demand_mwth'],
               'warning':'Cost difference is an operating-cost delta between DIFFERENT scenarios, not optimization savings or investment ROI. CAPEX, OPEX, financing and plant calibration excluded.',
               'infeasible_warning': None if comparable else 'At least one strict scenario is infeasible: no strictly comparable cost delta; displayed diagnostics permit heat deficits.'}
    return {'model_version':VERSION,'status':'compared' if comparable else 'not_strictly_comparable',
            'scenario_kind':inp['variant']['kind'],'summary':summary,
            'reference':base,'variant':variant,'notes':notes,
            'provenance':{'dataset_sha256':inp.get('dataset_sha256'), 'currency':inp.get('currency'),
                          'dataset_kind':inp.get('dataset_kind'),
                          'assumptions': 'hourly single thermal bus, static source costs, no plant control',
                          'optimizer_version':'p0.4.0'}}


def main():
    try:
        raw=sys.stdin.buffer.read(3_000_001)
        if len(raw)>3_000_000: raise InputError('3MB input limit')
        result=compute(json.loads(raw))
        output=json.dumps(result,separators=(',',':'),allow_nan=False).encode()
        if len(output)>48*1024*1024: raise SolveError('48MiB output limit')
        sys.stdout.buffer.write(output)
        return 0
    except (InputError,ValueError,TypeError,KeyError,json.JSONDecodeError) as exc:
        sys.stderr.write(f'Invalid scenario input: {exc}\n');return 2
    except (SolveError,OverflowError,ArithmeticError) as exc:
        sys.stderr.write(f'Scenario not certified: {exc}\n');return 3

if __name__ == '__main__':raise SystemExit(main())
