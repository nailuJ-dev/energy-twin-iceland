export function legacyStorageComparison(input) {
  return input?.variant?.kind==='add_storage' && input.variant.storage?.initial_soc_mwhth!==0;
}
/** P0.5 pure helpers: an infeasible cost is never a strict comparison. */
export function strictCostDelta(result) {
  if (!result || result.status !== 'compared' ||
      result.summary?.strictly_comparable_operating_cost !== true) return null;
  const value=result.summary?.variable_cost_delta;
  return typeof value === 'number' && Number.isFinite(value) ? value : null;
}
export function scenarioHours(solution) {
  if (!solution) return [];
  return solution.status==='optimal' ? solution.hours || [] : solution.diagnostic?.hours || [];
}
export function pairedSeries(result, metric, offset=0, count=168) {
  if (!['demand_mwth','generation_mwth','unserved_mwth','soc_end_mwhth'].includes(metric))
    throw new Error('Invalid chart metric');
  const first=scenarioHours(result?.reference), second=scenarioHours(result?.variant);
  if (first.length!==second.length) return [];
  const from=Math.max(0,Math.floor(offset));
  return first.slice(from,from+count).map((row,i)=>({
    timestamp_utc:row.timestamp_utc,
    baseline:row[metric],variant:second[from+i]?.[metric],
    valid:row.timestamp_utc===second[from+i]?.timestamp_utc
  })).filter(row=>row.valid && Number.isFinite(row.baseline) && Number.isFinite(row.variant));
}
export function buildVariant(kind, input, sources=[]) {
  const value=(name,lower=0,upper=1e6,strict=false)=>{
    const raw=input[name];
    if (raw==='' || raw===null || raw===undefined)throw new Error(`${name} is required`);
    const n=Number(raw);
    if (!Number.isFinite(n)||n<lower||n>upper||(strict&&n===lower))throw new Error(`Invalid ${name}`);
    return n;
  };
  const index=(name)=>{const n=value(name,0,8784);if(!Number.isInteger(n))throw new Error(`${name} must be an integer`);return n};
  if(kind==='cold_snap')return {kind,demand_multiplier:value('demand_multiplier',1,3,true),start_hour:index('start_hour'),duration_hours:index('duration_hours')};
  if(kind==='demand_change')return {kind,demand_multiplier:value('demand_multiplier',.25,2.5)};
  if(kind==='partial_outage'){
    if (!sources.some(s=>s.id===input.source_id))throw new Error('Select a valid source');
    return {kind,source_id:input.source_id,availability_fraction:value('availability_fraction',0,1),start_hour:index('start_hour'),duration_hours:index('duration_hours')};
  }
  if(kind==='add_storage') {
    const fields=['capacity_mwhth','charge_mwth','discharge_mwth','charge_efficiency','discharge_efficiency','initial_soc_mwhth'];
    const storage=Object.fromEntries(fields.map(k=>[k,value(k,0,['charge_efficiency','discharge_efficiency'].includes(k)?1:1e6,k!=='initial_soc_mwhth')]));
    if(storage.initial_soc_mwhth!==0)throw new Error('Added storage must start empty to avoid unpriced initial energy');
    if(storage.charge_efficiency<0.0001||storage.discharge_efficiency<0.0001)throw new Error('Storage efficiency must be at least 0.0001');
    return {kind,storage};
  }
  throw new Error('Unsupported scenario');
}
export function svgPoints(rows,key,maxValue){
  if(!rows.length)return '';
  return rows.map((row,index)=>`${(36+(rows.length===1?0:index*780/(rows.length-1))).toFixed(2)},${(210-195*row[key]/maxValue).toFixed(2)}`).join(' ');
}
