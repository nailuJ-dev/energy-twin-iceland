import {useEffect,useState} from 'react';
import {api} from './api.js';
import {money,finiteMetric} from './optimizationUtils.js';
import {buildVariant,legacyStorageComparison,strictCostDelta,pairedSeries,svgPoints,scenarioHours} from './scenarioUtils.js';
import {reportUrls} from './reportUtils.js';

const defaults={demand_multiplier:'1.25',source_id:'',availability_fraction:'0',start_hour:'0',duration_hours:'24',
 capacity_mwhth:'20',charge_mwth:'4',discharge_mwth:'4',charge_efficiency:'0.95',discharge_efficiency:'0.95',initial_soc_mwhth:'0'};
const labels={cold_snap:'Cold snap (demand multiplier)',demand_change:'Demand change (all hours)',
 partial_outage:'Partial or complete heat-source outage',add_storage:'Add thermal storage vs none'};
const plots={demand_mwth:'Demand (MWth)',generation_mwth:'Heat generation (MWth)',
 unserved_mwth:'Unserved heat (MWth)',soc_end_mwhth:'Stored heat (MWhth)'};

function Field({caption,name,form,change,min='0',max,step='any'}){
 return <label className="field"><span>{caption}</span><input name={name} type="number" required min={min} max={max} step={step} value={form[name]??''} onChange={change}/></label>;
}

export default function ScenariosPanel({studyId,currency,sourceCount=0,sources=[],storageConfigured=false,datasetRevision=0}){
 const [datasets,setDatasets]=useState([]),[datasetId,setDatasetId]=useState('');
 const [runs,setRuns]=useState([]),[runId,setRunId]=useState(''),[current,setCurrent]=useState(null);
 const [horizon,setHorizon]=useState('168'),[variantKind,setVariantKind]=useState('cold_snap');
 const [baselineStorage,setBaselineStorage]=useState(true),[terminal,setTerminal]=useState('free'),[flagged,setFlagged]=useState(false);
 const [form,setForm]=useState(defaults),[metric,setMetric]=useState('demand_mwth'),[viewStart,setViewStart]=useState(0);
 const [busy,setBusy]=useState(false),[error,setError]=useState(''),[notice,setNotice]=useState('');
 useEffect(()=>{
  let active=true;
  setError('');setCurrent(null);setRunId('');setViewStart(0);
  Promise.all([api(`/studies/${encodeURIComponent(studyId)}/datasets`),api(`/studies/${encodeURIComponent(studyId)}/scenarios`)]).then(([d,r])=>{
   if(active){setDatasets(d);setDatasetId(d[0]?.id||'');setRuns(r);setRunId(r[0]?.id||'');}
  }).catch(e=>{if(active)setError(e.message)});
  return()=>{active=false};
 },[studyId,datasetRevision]);
 useEffect(()=>{
  if(!runId){setCurrent(null);return;}
  let active=true;
  api(`/studies/${encodeURIComponent(studyId)}/scenarios/${encodeURIComponent(runId)}`)
   .then(d=>{if(active){setCurrent(d);setViewStart(0)}})
   .catch(e=>{if(active)setError(e.message)});
  return()=>{active=false};
 },[studyId,runId]);
 useEffect(()=>{
  if(sources.length&&(!form.source_id||!sources.some(s=>s.id===form.source_id)))
   setForm(old=>({...old,source_id:sources[0].id}));
 },[sources]);
 function change(e){setForm(f=>({...f,[e.target.name]:e.target.value}));}
 async function execute(e){
  e.preventDefault();setBusy(true);setError('');setNotice('');
  try{
   const params=buildVariant(variantKind,form,sources);
   const payload={dataset_id:datasetId,max_hours:Number(horizon),allow_flagged_data:flagged,
    baseline_use_storage:storageConfigured&&baselineStorage&&variantKind!=='add_storage',
    terminal_soc_policy:storageConfigured&&baselineStorage&&variantKind!=='add_storage'?terminal:'free',
    variant:params};
   const result=await api(`/studies/${encodeURIComponent(studyId)}/scenarios`,{method:'POST',body:payload});
   setCurrent(result);setRunId(result.id);setViewStart(0);
   setRuns(await api(`/studies/${encodeURIComponent(studyId)}/scenarios`));
   setNotice(result.status==='compared'?'Both strict scenarios certified. Operating-cost difference is ready.':
    'At least one strict dispatch is infeasible. Diagnosis is shown; no comparable cost difference.');
  }catch(e){setError(e.message)}finally{setBusy(false)}
 }
 async function exportRun(){
  if(!current)return;
  try{
   const response=await fetch(`/api/v1/studies/${encodeURIComponent(studyId)}/scenarios/${encodeURIComponent(current.id)}/export`,{cache:'no-store'});
   if(!response.ok)throw new Error('Export failed');
   const blob=await response.blob();const url=URL.createObjectURL(blob);
   const a=document.createElement('a');a.href=url;a.download=`energytwin-scenario-${current.id}.json`;
   document.body.append(a);a.click();a.remove();URL.revokeObjectURL(url);
  }catch(e){setError(e.message)}
 }
 const result=current?.result;
 const stats=result?.summary;
 const legacy=legacyStorageComparison(current?.input);
 const costDelta=legacy?null:strictCostDelta(result);
 const hoursCount=scenarioHours(result?.reference).length;
 const maxOffset=Math.max(0,hoursCount-168);
 const windowed=pairedSeries(result,metric,Math.min(maxOffset,viewStart));
 const maximum=Math.max(1,...windowed.flatMap(v=>[v.baseline,v.variant]));
 return <section className="panel" aria-labelledby="scenarios-title">
  <h2 id="scenarios-title">P0.5 · Scenario comparison</h2>
  <p className="muted">Compare the same hourly study under one explicit, documented perturbation. Both cases use the strict P0.4 solver; no plant control, weather forecasting or full investment economics.</p>
  {error&&<p className="error" role="alert">{error}</p>}
  {notice&&<p role="status" className={stats?.strictly_comparable_operating_cost?'success-message':'disclaimer'}>{notice}</p>}
  <form className="editor" onSubmit={execute}>
   <div className="form-grid">
    <label className="field">Hourly dataset<select value={datasetId} required onChange={e=>setDatasetId(e.target.value)}>{datasets.map(d=><option key={d.id} value={d.id}>{d.name} ({d.kind})</option>)}</select></label>
    <label className="field">Horizon<select value={horizon} onChange={e=>setHorizon(e.target.value)}><option value="24">24 h</option><option value="168">168 h</option><option value="8784">Full year (8760/8784 h)</option></select></label>
    <label className="field">Variant<select value={variantKind} onChange={e=>{setVariantKind(e.target.value);setNotice('')}}>{Object.entries(labels).map(([k,label])=><option key={k} value={k}>{label}</option>)}</select></label>
    {(variantKind==='cold_snap'||variantKind==='demand_change')&&<Field caption="Demand multiplier" name="demand_multiplier" form={form} change={change} min={variantKind==='cold_snap'?'1.001':'0.25'} max={variantKind==='cold_snap'?'3':'2.5'}/>}
    {variantKind==='partial_outage'&&<>
     <label className="field">Unavailable source<select value={form.source_id} onChange={change} name="source_id" required>{sources.map(s=><option key={s.id} value={s.id}>{s.name}</option>)}</select></label>
     <Field caption="Available fraction (0 = complete outage)" name="availability_fraction" form={form} change={change} min="0" max="1"/>
    </>}
    {(variantKind==='cold_snap'||variantKind==='partial_outage')&&<>
     <Field caption="Start hour index (UTC, zero based)" name="start_hour" form={form} change={change} min="0" max={String(Number(horizon)-1)} step="1"/>
     <Field caption="Duration (hours)" name="duration_hours" form={form} change={change} min="1" max={horizon} step="1"/>
    </>}
    {variantKind==='add_storage'&&<>
     <Field caption="Added storage capacity (MWhth)" name="capacity_mwhth" form={form} change={change}/>
     <Field caption="Max charge (MWth)" name="charge_mwth" form={form} change={change}/>
     <Field caption="Max discharge (MWth)" name="discharge_mwth" form={form} change={change}/>
     <Field caption="Charge efficiency (0–1)" name="charge_efficiency" form={form} change={change} max="1"/>
     <Field caption="Discharge efficiency (0–1)" name="discharge_efficiency" form={form} change={change} max="1"/>
     <p className="muted">Added storage starts empty (0 MWhth); no free stored heat is assumed.</p>
    </>}
    <label className="field">Baseline terminal SOC<select disabled={!storageConfigured||!baselineStorage||variantKind==='add_storage'} value={terminal} onChange={e=>setTerminal(e.target.value)}><option value="free">Free terminal energy</option><option value="at_least_initial">At least initial energy</option></select></label>
   </div>
   {variantKind!=='add_storage'&&<label className="field"><span><input type="checkbox" disabled={!storageConfigured} checked={storageConfigured&&baselineStorage} onChange={e=>setBaselineStorage(e.target.checked)}/> Use configured study storage in both cases</span></label>}
   {variantKind==='add_storage'&&<p className="disclaimer">Baseline is explicitly without storage; the variant adds the configured capacity. Investment cost, maintenance and financing are not included.</p>}
   <label className="field"><span><input type="checkbox" checked={flagged} onChange={e=>setFlagged(e.target.checked)}/> Explicitly accept datasets with outlier quality flags</span></label>
   <p className="muted">Cold snap changes hourly demand by a multiplier, not weather or network physics. Outage fractions multiply both source minimum and maximum output. All prices remain static per thermal MWh.</p>
   <button className="primary" type="submit" disabled={busy||!datasetId||!sourceCount}>{busy?'Solving reference and variant…':'Run scenario comparison'}</button>
  </form>
  {runs.length>0&&<div className="dataset-toolbar"><label className="field">Saved comparison<select value={runId} onChange={e=>setRunId(e.target.value)}>{runs.map(r=><option key={r.id} value={r.id}>{r.created_at} · {labels[r.scenario_kind]} · {r.status}</option>)}</select></label><button type="button" className="secondary" disabled={!current} onClick={exportRun}>Export reproducible JSON</button></div>}
  {current&&legacy&&<p role="alert" className="error">Historical comparison contains unpriced initial heat. Re-run with empty added storage before using costs or reports. Raw JSON remains available.</p>}
  {current&&!legacy&&<section className="report-exports" aria-label="P0.6 consultant report outputs">
   <div><strong>P0.6 · Consultant report</strong><p className="muted">Exports use the stored scenario snapshot without rerunning optimization. PDF is produced offline; HTML includes printable charts and no external assets. Unfeasible results remain diagnostic.</p></div>
   <nav className="report-actions" aria-label="Export report formats">
    <a className="secondary" href={reportUrls(studyId,current.id).html} target="_blank" rel="noopener noreferrer">Preview HTML report</a>
    <a className="secondary" href={reportUrls(studyId,current.id).pdf} download>Download PDF</a>
    <a className="secondary" href={reportUrls(studyId,current.id).csv} download>Download hourly CSV</a>
    <a className="secondary" href={reportUrls(studyId,current.id).manifest} download>Download provenance manifest</a>
   </nav><p className="disclaimer">Operational-cost delta only; no CAPEX, maintenance, tax, funding or ROI claim. Check dataset rights and scientific assumptions before sharing externally.</p>
  </section>}
  {result&&<>
   {!stats?.strictly_comparable_operating_cost&&<p role="alert" className="error"><strong>Strict comparison unavailable.</strong> At least one scenario is infeasible. Cost diagnostics permit unmet demand; do not treat them as feasible costs or savings.</p>}
   <div className="metrics">
    <div className="metric"><small>Reference strict status</small><strong>{stats?.reference?.status}</strong></div>
    <div className="metric"><small>Variant strict status</small><strong>{stats?.variant?.status}</strong></div>
    <div className="metric"><small>Operating cost delta (variant − reference)</small><strong>{costDelta===null?'Not comparable':money(costDelta,currency)}</strong></div>
   </div>
   <div className="table-scroll"><table><caption>Strict scenario comparison for {current.sample_count} UTC hours; differences are variant minus reference.</caption><thead><tr><th scope="col">Metric</th><th scope="col">Reference</th><th scope="col">Variant</th></tr></thead><tbody>
    {[
      ['Demand','demand_mwhth','MWhth'],['Heat served','served_mwhth','MWhth'],
      ['Heat unserved (diagnostic if infeasible)','unserved_mwhth','MWhth'],['Peak demand','peak_demand_mwth','MWth'],
      ['End of storage','end_soc_mwhth','MWhth']
    ].map(([label,key,unit])=><tr key={key}><th scope="row">{label}</th><td>{finiteMetric(stats?.reference?.[key],unit)}</td><td>{finiteMetric(stats?.variant?.[key],unit)}</td></tr>)}
    <tr><th scope="row">Strict variable cost ({currency})</th><td>{legacy?'Rerun required':money(stats?.reference?.variable_cost,currency)}</td><td>{legacy?'Rerun required':money(stats?.variant?.variable_cost,currency)}</td></tr>
   </tbody></table></div>
   <p className="disclaimer">{stats?.warning} {stats?.infeasible_warning||''}</p>
   <p className="muted">Scenario assumptions: {result.notes?.join(' · ')}. Dataset provenance: {result.provenance?.dataset_kind}. Input SHA-256: <code>{current.input_sha256}</code>. Engine SHA-256: <code>{current.engine_sha256}</code>.</p>
   {windowed.length>0&&<div className="chart-container">
    <div className="chart-header"><strong>Reference vs variant</strong><label className="field">Metric<select value={metric} onChange={e=>setMetric(e.target.value)}>{Object.entries(plots).map(([key,label])=><option value={key} key={key}>{label}</option>)}</select></label><label className="field">UTC start hour index<input type="number" min="0" max={maxOffset} step="24" value={viewStart} onChange={e=>setViewStart(Math.min(maxOffset,Math.max(0,Number(e.target.value)||0)))}/></label></div>
    <svg viewBox="0 0 850 240" role="img" aria-label={`${plots[metric]}, dotted grey reference and solid blue variant for ${windowed[0].timestamp_utc} through ${windowed.at(-1).timestamp_utc}; data table follows`}>
     <rect x="36" y="15" width="780" height="195" fill="#f7fafb"/>
     <polyline points={svgPoints(windowed,'baseline',maximum)} fill="none" stroke="#64748b" strokeDasharray="7 5" strokeWidth="2.5"/>
     <polyline points={svgPoints(windowed,'variant',maximum)} fill="none" stroke="#2563eb" strokeWidth="2.4"/>
     <text x="36" y="229" fontSize="11">{windowed[0].timestamp_utc} UTC</text>
     <text x="812" y="229" textAnchor="end" fontSize="11">{windowed.at(-1).timestamp_utc} UTC</text>
    </svg>
    <p className="muted">Dashed grey: reference · Solid blue: variant. When infeasible, plotted values are diagnostic only. Full series available via export.</p>
    <details><summary>Accessible hourly comparison table ({windowed.length} rows)</summary><div className="table-scroll dataset-table"><table><thead><tr><th>Timestamp (UTC)</th><th>Reference ({plots[metric]})</th><th>Variant ({plots[metric]})</th></tr></thead><tbody>{windowed.map(row=><tr key={row.timestamp_utc}><th scope="row">{row.timestamp_utc}</th><td>{row.baseline.toFixed(3)}</td><td>{row.variant.toFixed(3)}</td></tr>)}</tbody></table></div></details>
   </div>}
  </>}
 </section>;
}
