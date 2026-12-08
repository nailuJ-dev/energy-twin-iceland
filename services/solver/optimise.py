"""P0.4 bounded dispatch optimization using SciPy/HiGHS, not plant control.

Strict service is solved first (no unmet demand allowed). If infeasible, a
separate two-stage diagnostic minimizes unserved energy before minimizing cost.
For <=168 hours, a binary on/off storage mode guarantees no simultaneous
charging/discharging. Longer horizons use an LP with independently checked
non-simultaneity; a failed check is *not* reported as an optimum.
"""
import json
import math
import os
import sys
from dataclasses import dataclass
from pathlib import Path

# Python -I intentionally omits the script directory from sys.path.
sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np
import scipy
from scipy.optimize import Bounds, LinearConstraint, linprog, milp
from scipy.sparse import coo_matrix
from thermal import InputError, compute as reference_simulation, hourly_source_limits

VERSION = "p0.4.0"
TOL = 1e-6
MAX_PROBLEM_VARIABLES = 150_000
MAX_HOURS = 8784
MIP_HOURS = 168


class SolveError(RuntimeError):
    pass


@dataclass
class Model:
    sources: list
    demands: list
    labels: list
    availability: list
    storage: dict | None
    terminal_policy: str
    mode: str
    width: int
    n: int
    A: object
    lower_constraints: np.ndarray
    upper_constraints: np.ndarray
    lower_vars: np.ndarray
    upper_vars: np.ndarray
    integrality: np.ndarray
    c_cost: np.ndarray
    c_shortfall: np.ndarray
    initial_soc: float

    def col(self, hour, offset):
        return hour * self.width + offset


def _parse(inp):
    if not isinstance(inp, dict) or inp.get("model_version") != VERSION:
        raise InputError("P0.4 model_version is required")
    if type(inp.get("use_storage", True)) is not bool:
        raise InputError("use_storage must be a boolean")
    policy = inp.get("terminal_soc_policy", "free")
    if policy not in ("free", "at_least_initial"):
        raise InputError("terminal_soc_policy must be free or at_least_initial")
    baseline_input = dict(inp)
    baseline_input["model_version"] = "p0.3.0"
    if not inp.get("use_storage", True):
        baseline_input["storage"] = None
    # Reuse the same canonical physical validator and reference dispatch.
    reference = reference_simulation(baseline_input)
    sources = sorted(inp["sources"], key=lambda s: s["id"])
    hours = inp["hours"]
    if len(hours) > MAX_HOURS:
        raise InputError("hour limit exceeded")
    n = len(hours)
    with_storage = baseline_input.get("storage")
    if policy == "at_least_initial" and not with_storage:
        raise InputError("terminal SOC policy requires storage")
    if (len(sources) + 6) * n > MAX_PROBLEM_VARIABLES:
        raise InputError("problem too large for a low-resource local solver")
    return sources, hours, with_storage, policy, reference


def build_model(sources, hours, storage, terminal_policy):
    n = len(hours)
    s = len(sources)
    cap = float(storage["capacity_mwhth"]) if storage else 0.
    cp = float(storage["charge_mwth"]) if storage else 0.
    dp = float(storage["discharge_mwth"]) if storage else 0.
    ce = float(storage["charge_efficiency"]) if storage else 1.
    de = float(storage["discharge_efficiency"]) if storage else 1.
    initial = float(storage["initial_soc_mwhth"]) if storage else 0.
    binary = bool(storage) and n <= MIP_HOURS
    width = s + (6 if binary else 5)
    nv = n * width
    low = np.zeros(nv, dtype=float)
    high = np.full(nv, np.inf)
    integ = np.zeros(nv, dtype=np.uint8)
    cost = np.zeros(nv)
    shortfall = np.zeros(nv)
    rr = []
    cc = []
    vv = []
    lr = []
    ur = []

    def add(entries, lower, upper):
        row = len(lr)
        for col, coefficient in entries:
            rr.append(row)
            cc.append(col)
            vv.append(float(coefficient))
        lr.append(float(lower))
        ur.append(float(upper))

    for t, hour in enumerate(hours):
        base = t * width
        factors = hourly_source_limits(hour, {src['id'] for src in sources})
        demand = float(hour["demand_mwth"])
        for j, source in enumerate(sources):
            factor = factors.get(source["id"], 1.)
            low[base + j] = float(source["min_mwth"]) * factor
            high[base + j] = float(source["max_mwth"]) * factor
            cost[base + j] = float(source["variable_cost_per_mwhth"])
        charge, discharge, soc, curtailed, unmet = [base + s + j for j in range(5)]
        high[charge], high[discharge], high[soc] = cp, dp, cap
        # Each hourly curtailment and unmet value is bounded by known heat rates.
        high[curtailed] = sum(float(x["max_mwth"]) for x in sources) + dp
        high[unmet] = demand
        # Small strictly positive regularization breaks equal-cost degeneracies
        # without being presented as a physical energy price.
        cost[charge] = cost[discharge] = 1e-7
        shortfall[unmet] = 1.
        heat = [(base + j, 1.) for j in range(s)]
        heat += [(discharge, 1.), (unmet, 1.), (charge, -1.), (curtailed, -1.)]
        add(heat, demand, demand)
        state = [(soc, 1.), (charge, -ce), (discharge, 1. / de)]
        if t:
            state.append(((t - 1) * width + s + 2, -1.))
        add(state, initial if t == 0 else 0., initial if t == 0 else 0.)
        if binary:
            switch = base + s + 5
            high[switch] = 1.
            integ[switch] = 1
            add([(charge, 1.), (switch, -cp)], -np.inf, 0.)
            add([(discharge, 1.), (switch, dp)], -np.inf, dp)
    if terminal_policy == "at_least_initial" and storage:
        add([((n - 1) * width + s + 2, 1.)], initial, np.inf)
    matrix = coo_matrix((vv, (rr, cc)), shape=(len(lr), nv)).tocsr()
    return Model(sources, [h["demand_mwth"] for h in hours], [h["timestamp_utc"] for h in hours],
                 [hourly_source_limits(h,{src["id"] for src in sources}) for h in hours],
                 storage, terminal_policy, "milp" if binary else "lp", width, n, matrix,
                 np.asarray(lr), np.asarray(ur), low, high, integ, cost, shortfall, initial)


def solve(model, objective, allow_unserved, shortfall_ceiling=None):
    s = len(model.sources)
    lb = model.lower_vars.copy()
    ub = model.upper_vars.copy()
    if not allow_unserved:
        for t in range(model.n):
            ub[model.col(t, s + 4)] = 0.
    A, lcon, ucon = model.A, model.lower_constraints, model.upper_constraints
    if shortfall_ceiling is not None:
        from scipy.sparse import vstack, csr_matrix
        short = csr_matrix(model.c_shortfall.reshape(1, -1))
        A = vstack([A, short], format="csr")
        lcon = np.append(lcon, -np.inf)
        ucon = np.append(ucon, shortfall_ceiling)
    limit = float(os.environ.get("ENERGYTWIN_HIGHS_TIME_LIMIT", "14"))
    if not math.isfinite(limit) or limit < 0.5 or limit > 60:
        raise InputError("invalid solver time limit")
    if model.mode == "milp":
        result = milp(c=objective, integrality=model.integrality,
                      bounds=Bounds(lb, ub),
                      constraints=LinearConstraint(A, lcon, ucon),
                      options={"time_limit": limit, "mip_rel_gap": 1e-7, "presolve": True})
    else:
        # LP formulation is sparse; use the HiGHS backend rather than dense matrices.
        equality = np.isfinite(lcon) & np.isfinite(ucon) & (lcon == ucon)
        inequality = np.isfinite(ucon) & ~equality
        # lower-only constraints are sign-flipped into <= form.
        lower_only = np.isfinite(lcon) & ~equality
        from scipy.sparse import vstack
        blocks = []
        values = []
        if np.any(inequality):
            blocks.append(A[inequality]); values.extend(ucon[inequality])
        if np.any(lower_only):
            blocks.append(-A[lower_only]); values.extend(-lcon[lower_only])
        A_ub = vstack(blocks, format="csr") if blocks else None
        result = linprog(objective, A_ub=A_ub,
                         b_ub=np.array(values) if blocks else None,
                         A_eq=A[equality], b_eq=lcon[equality],
                         bounds=list(zip(lb, ub)), method="highs",
                         options={"time_limit": limit, "presolve": True})
    return result


def _checked_result(model, res, diagnostic):
    if res.status != 0 or res.x is None:
        raise SolveError("No certified optimal solution available")
    x = np.asarray(res.x)
    if x.shape != model.lower_vars.shape or not np.all(np.isfinite(x)):
        raise SolveError("Nonfinite solution")
    s, n = len(model.sources), model.n
    totals = {k: 0. for k in ("demand_mwhth", "served_mwhth", "unserved_mwhth", "generation_mwhth",
                                 "charged_mwhth", "discharged_mwhth", "curtailed_mwhth", "variable_cost",
                                 "peak_demand_mwth", "max_abs_balance_residual_mwhth", "final_soc_mwhth")}
    data = []
    previous = model.initial_soc
    ce = model.storage["charge_efficiency"] if model.storage else 1.
    de = model.storage["discharge_efficiency"] if model.storage else 1.
    cap = model.storage["capacity_mwhth"] if model.storage else 0.
    cp = model.storage["charge_mwth"] if model.storage else 0.
    dp = model.storage["discharge_mwth"] if model.storage else 0.
    for t in range(n):
        base = t * model.width
        dispatch = {source["id"]: float(x[base + i]) for i, source in enumerate(model.sources)}
        charge, discharge, soc, curtailed, unmet = [float(x[base + s + j]) for j in range(5)]
        demand = float(model.demands[t])
        generation = math.fsum(dispatch.values())
        balance = generation + discharge + unmet - demand - charge - curtailed
        state_error = soc - previous - charge * ce + discharge / de
        # Each tolerance uses its own physical scale. Storage capacity must not
        # weaken the independent check of the heat bus or source bounds.
        def tolerance(*values):
            return 2e-6 + 1e-8 * max(1., *(abs(v) for v in values))
        heat_tol = tolerance(generation, demand, charge, discharge, curtailed)
        state_tol = tolerance(soc, previous, charge * ce, discharge / de)
        if (abs(balance) > heat_tol or abs(state_error) > state_tol or
            charge > 2e-6 and discharge > 2e-6 or
            any(v < -2e-6 for v in (charge, discharge, curtailed, unmet, soc)) or
            unmet > demand + tolerance(demand) or
            (not diagnostic and unmet > 2e-6) or
            soc > cap + tolerance(cap) or charge > cp + tolerance(cp) or discharge > dp + tolerance(dp)):
            raise SolveError("Returned solution fails independent physics validation")
        for i, source in enumerate(model.sources):
            p = dispatch[source["id"]]
            factor = model.availability[t].get(source["id"], 1.)
            lo, hi = source["min_mwth"] * factor, source["max_mwth"] * factor
            if p < lo - tolerance(lo) or p > hi + tolerance(hi):
                raise SolveError("Source bounds violated")
        cost = math.fsum(dispatch[source["id"]] * source["variable_cost_per_mwhth"] for source in model.sources)
        for key, value in (("demand_mwhth", demand), ("served_mwhth", demand - unmet),
                           ("unserved_mwhth", unmet), ("generation_mwhth", generation),
                           ("charged_mwhth", charge), ("discharged_mwhth", discharge),
                           ("curtailed_mwhth", curtailed), ("variable_cost", cost)):
            totals[key] += value
        totals["peak_demand_mwth"] = max(totals["peak_demand_mwth"], demand)
        totals["max_abs_balance_residual_mwhth"] = max(totals["max_abs_balance_residual_mwhth"], abs(balance))
        data.append({"timestamp_utc": model.labels[t], "sources_mwth": dispatch,
                     "demand_mwth": demand, "generation_mwth": generation,
                     "served_mwth": demand-unmet, "unserved_mwth": unmet,
                     "charge_mwth": charge, "discharge_mwth": discharge,
                     "curtailed_mwth": curtailed, "soc_start_mwhth": previous,
                     "soc_end_mwhth": soc, "variable_cost": cost,
                     "balance_residual_mwhth": balance})
        previous = soc
    totals["final_soc_mwhth"] = previous
    if model.terminal_policy == "at_least_initial" and previous < model.initial_soc - 1e-5:
        raise SolveError("Terminal state violated")
    if not diagnostic and totals["unserved_mwhth"] > 1e-5:
        raise SolveError("Strict service is not satisfied")
    if totals["served_mwhth"] < -1e-5:
        raise SolveError("Negative served energy")
    return {"totals": totals, "hours": data}


def compute(inp):
    sources, hours, storage, terminal_policy, reference = _parse(inp)
    model = build_model(sources, hours, storage, terminal_policy)
    strict = solve(model, model.c_cost, False)
    if strict.status not in (0, 2):
        raise SolveError(f"Strict solver did not finish with optimality or proven infeasibility (status {strict.status})")
    info = {"method": "highs_milp" if model.mode == "milp" else "highs_lp_independently_audited",
            "scipy_version": scipy.__version__, "status_code": int(strict.status),
            "mip_gap": (float(strict.mip_gap) if model.mode == "milp" and getattr(strict, "mip_gap", None) is not None else None),
            "strict_proven_infeasible": bool(strict.status == 2),
            "feasible_solution_independently_checked": False}
    baseline = reference["totals"]
    eligible = reference["status"] == "feasible" and (terminal_policy == "free" or
        reference["totals"]["final_soc_mwhth"] >= model.initial_soc - 1e-5)
    comparison = {"reference_method": reference["method"], "reference_status": reference["status"],
                  "reference_variable_cost": baseline["variable_cost"],
                  "reference_unserved_mwhth": baseline["unserved_mwhth"],
                  "reference_terminal_soc_mwhth": baseline["final_soc_mwhth"],
                  "comparable": bool(eligible), "cost_saving": None, "cost_saving_pct": None,
                  "reason": None if eligible else "Reference does not satisfy the strict service/terminal constraints"}
    assumptions = {"timestep_hours": 1, "source_minimum_semantics": "must_run",
                   "storage_self_discharge_per_hour": 0,
                   "storage_terminal_policy": terminal_policy,
                   "storage_simultaneous_charge_discharge": "binary_prohibited" if model.mode == "milp" else "audited_lp",
                   "uploaded_production_and_price": "context_only_not_plant_equipment_limits_or_tariffs",
                   "availability_factors": "explicit_hourly_must_run_and_maximum_multipliers",
                   "variable_cost_currency": inp.get("currency", "UNSPECIFIED"),
                   "objective": "min_variable_generation_cost_with_small_cycling_tie_breaker",
                   "controller": "not_for_plant_control", "synthetic_data": inp.get("dataset_kind") == "synthetic"}
    if strict.status == 0:
        solution = _checked_result(model, strict, False)
        info["feasible_solution_independently_checked"] = True
        cost = solution["totals"]["variable_cost"]
        if eligible:
            saving = baseline["variable_cost"] - cost
            if saving < -1e-4 * max(1.,baseline["variable_cost"]):
                raise SolveError("Optimized solution cost exceeds feasible reference")
            comparison["cost_saving"] = max(0., saving)
            comparison["cost_saving_pct"] = (100. * saving / baseline["variable_cost"] if baseline["variable_cost"]>0 else None)
        return {"model_version": VERSION,"method": info["method"],"status": "optimal", "solver": info,
                "totals":solution["totals"],"hours":solution["hours"],"diagnostic":None,
                "reference":comparison,"assumptions":assumptions}
    # Strict model is infeasible. Solve a *separate* diagnostic with unmet heat
    # permitted. First minimize unmet energy, then cost within the optimum bound.
    phase1 = solve(model, model.c_shortfall, True)
    if phase1.status != 0 or phase1.x is None:
        raise SolveError("Proven strict infeasibility but diagnostic minimum-unserved solve failed")
    min_unmet = float(model.c_shortfall @ phase1.x)
    phase2 = solve(model, model.c_cost, True, shortfall_ceiling=min_unmet + 1e-7)
    if phase2.status != 0 or phase2.x is None:
        raise SolveError("Minimum-unserved diagnostic cost optimization failed")
    diagnostic = _checked_result(model, phase2, True)
    if abs(diagnostic["totals"]["unserved_mwhth"] - min_unmet) > max(1e-5, 1e-9 * abs(min_unmet)):
        raise SolveError("Diagnostic violates independently checked shortfall optimum")
    info["diagnostic_unserved_minimum_mwhth"] = min_unmet
    info["feasible_solution_independently_checked"] = True  # applies to relaxed diagnostic only
    comparison["comparable"] = False
    comparison["reason"] = "Strict dispatch infeasible; diagnostic permits unserved heat"
    return {"model_version":VERSION,"method":info["method"],"status":"infeasible", "solver":info,
            "totals":None,"hours":[],"diagnostic":{"status":"minimum_unserved_relaxation",
                "totals":diagnostic["totals"], "hours":diagnostic["hours"],
                "warning":"NOT a strictly feasible operation plan"},
            "reference":comparison,"assumptions":assumptions}


def main():
    try:
        data = sys.stdin.buffer.read(3_000_001)
        if len(data)>3_000_000:
            raise InputError("3 MB input limit")
        value = compute(json.loads(data))
        sys.stdout.write(json.dumps(value,separators=(",",":"),allow_nan=False))
        return 0
    except (InputError, ValueError, TypeError, json.JSONDecodeError) as exc:
        sys.stderr.write("Invalid optimization input: " + str(exc) + "\n")
        return 2
    except (SolveError, ArithmeticError, OverflowError) as exc:
        sys.stderr.write("Optimization not certified: " + str(exc) + "\n")
        return 3


if __name__=="__main__":
    raise SystemExit(main())
