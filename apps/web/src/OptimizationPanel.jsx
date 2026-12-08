import {useEffect,useState} from 'react';
import {api} from './api.js';
import {simulationPoints} from './simulationUtils.js';
import {money,finiteMetric,trustworthySavings,outputHours,isDiagnosticsOnly} from './optimizationUtils.js';

export default function OptimizationPanel({studyId,currency,sourceCount,datasetRevision=0,storageConfigured=false}) {
 const [datasets,setDatasets]=useState([]), [datasetId,setDatasetId]=useState('');
 const [runs,setRuns]=useState([]),[runId,setRunId]=useState(''),[current,setCurrent]=useState(null);
 const [horizon,setHorizon]=useState('168'),[useStorage,setUseStorage]=useState(true);
 const [terminal,setTerminal]=useState('free'),[flagged,setFlagged]=useState(false);
 const [busy,setBusy]=useState(false),[error,setError]=useState(''),[message,setMessage]=useState('');
 useEffect(()=>{
   let active=true;
   setCurrent(null);setRunId('');setError('');
   Promise.all([api(`/studies/${encodeURIComponent(studyId)}/datasets`),api(`/studies/${encodeURIComponent(studyId)}/optimizations`)]).then(([d,r])=>{
     if(active){setDatasets(d);setDatasetId(d[0]?.id||'');setRuns(r);setRunId(r[0]?.id||'');}
   }).catch(e=>{if(active)setError(e.message)});
   return()=>{active=false};
 },[studyId,datasetRevision]);
 useEffect(()=>{
   if(!runId){setCurrent(null);return;}
   let active=true;
   api(`/studies/${encodeURIComponent(studyId)}/optimizations/${encodeURIComponent(runId)}`)
     .then(result=>{if(active)setCurrent(result)})
     .catch(e=>{if(active)setError(e.message)});
   return()=>{active=false};
 },[studyId,runId]);
 async function execute(event) {
   event.preventDefault();setError('');setMessage('');setBusy(true);
   try{
     const value=await api(`/studies/${encodeURIComponent(studyId)}/optimizations`,{
       method:'POST',body:{dataset_id:datasetId,max_hours:Number(horizon),use_storage:useStorage&&storageConfigured,
         terminal_soc_policy:useStorage&&storageConfigured?terminal:'free',allow_flagged_data:flagged}
     });
     setCurrent(value);setRunId(value.id);
     setRuns(await api(`/studies/${encodeURIComponent(studyId)}/optimizations`));
     setMessage(value.status==='optimal'?'Optimal strict dispatch certified by solver and physics checks.':
       'Strict dispatch is infeasible. The diagnostic below permits unmet heat and is NOT a valid operation plan.');
   } catch(e){setError(e.message)} finally{setBusy(false)}
 }
 async function download() {
   if(!current)return;
   setError('');
   try{
     const response=await fetch(`/api/v1/studies/${encodeURIComponent(studyId)}/optimizations/${encodeURIComponent(current.id)}/export`,{cache:'no-store'});
     if(!response.ok)throw new Error('Export failed');
     const blob=await response.blob();const url=URL.createObjectURL(blob);
     const link=document.createElement('a');link.href=url;link.download=`energytwin-optimization-${current.id}.json`;
     document.body.append(link);link.click();link.remove();URL.revokeObjectURL(url);
   }catch(e){setError(e.message)}
 }
 const result=current?.result;const diagnostic=isDiagnosticsOnly(result);
 const totals=diagnostic?result?.diagnostic?.totals:result?.totals;
 const plotted=outputHours(result).slice(0,168);
 const peak=Math.max(1,...plotted.flatMap(p=>[p.demand_mwth,p.generation_mwth,p.unserved_mwth]));
 const saving=trustworthySavings(result);
 return <section className="panel" aria-labelledby="optimization-title">
   <h2 id="optimization-title">P0.4 · Economic dispatch optimization</h2>
   <p className="muted">HiGHS minimizes variable heat generation cost while enforcing must-run source limits, storage physics and strict heat service. This is a simplified hourly thermal model—not a calibrated plant controller.</p>
   {error&&<p className="error" role="alert">{error}</p>}
   {message&&<p className={diagnostic?'error':'success-message'} role="status">{message}</p>}
   <form className="editor" onSubmit={execute}>
     <div className="form-grid">
       <label className="field">Hourly dataset<select value={datasetId} required onChange={e=>setDatasetId(e.target.value)}>{datasets.map(d=><option key={d.id} value={d.id}>{d.name} ({d.kind})</option>)}</select></label>
       <label className="field">Optimization horizon<select value={horizon} onChange={e=>setHorizon(e.target.value)}><option value="24">First 24 h</option><option value="168">First 7 days</option><option value="8784">Full available year</option></select></label>
       <label className="field">Storage ending state<select disabled={!useStorage||!storageConfigured} value={terminal} onChange={e=>setTerminal(e.target.value)}><option value="free">Free end SOC</option><option value="at_least_initial">At least initial SOC</option></select></label>
     </div>
     <label className="field"><span><input type="checkbox" checked={useStorage&&storageConfigured} disabled={!storageConfigured} onChange={e=>setUseStorage(e.target.checked)}/> Include storage (untick for a no-storage comparison)</span></label>
     <label className="field"><span><input type="checkbox" checked={flagged} onChange={e=>setFlagged(e.target.checked)}/> Explicitly accept quality-flagged data</span></label>
     {!storageConfigured&&<p className="muted">No thermal storage configured in this study. The optimization will run without storage.</p>}
     <p className="muted">Source costs are fixed per MWhth for this study. Uploaded electricity prices and production profiles are context only; they are not automatically applied to specific equipment. Full-year optimization uses an audited LP; with storage, 24/168 h uses mixed-integer constraints.</p>
     <button type="submit" className="primary" disabled={busy||!datasetId||!sourceCount}>{busy?'Solving…':'Optimize strict heat dispatch'}</button>
   </form>
   {runs.length>0&&<div className="dataset-toolbar"><label className="field">Saved optimization<select value={runId} onChange={e=>setRunId(e.target.value)}>{runs.map(r=><option key={r.id} value={r.id}>{r.created_at} · {r.status} · {r.sample_count} h</option>)}</select></label><button className="secondary" type="button" disabled={!current} onClick={download}>Export reproducible JSON</button></div>}
   {result&&<>
     {diagnostic&&<p role="alert" className="error"><strong>Infeasible strict problem.</strong> The following numbers come from a separate minimum-unserved-energy relaxation. They are NOT optimized costs for a fully supplied site and MUST NOT be interpreted as feasible operation savings.</p>}
     <div className="metrics">
       <div className="metric"><small>Strict result</small><strong>{result.status}</strong></div>
       <div className="metric"><small>{diagnostic?'Diagnostic heat not served':'Unserved heat'}</small><strong>{finiteMetric(totals?.unserved_mwhth)}</strong></div>
       <div className="metric"><small>{diagnostic?'Diagnostic variable cost':'Optimized variable cost'}</small><strong>{money(totals?.variable_cost,currency)}</strong></div>
     </div>
     <div className="metrics">
       <div className="metric"><small>Reference heuristic cost</small><strong>{money(result.reference?.reference_variable_cost,currency)}</strong></div>
       <div className="metric"><small>Comparable cost savings</small><strong>{saving===null?'Not applicable':money(saving,currency)}</strong></div>
       <div className="metric"><small>Final storage state</small><strong>{finiteMetric(totals?.final_soc_mwhth)}</strong></div>
     </div>
     {saving===null&&<p className="disclaimer">No defensible cost saving: {result.reference?.reason||'reference or strict solution is not comparable'}.</p>}
     <p className="muted">Method: {result.method}. SciPy {result.solver?.scipy_version}; terminal SOC: {result.assumptions?.storage_terminal_policy}. Input SHA-256: <code>{current.input_sha256}</code>. Engine SHA-256: <code>{current.engine_sha256}</code>.</p>
     {plotted.length>0&&<div className="chart-container"><svg viewBox="0 0 850 240" role="img" aria-label="First 168 hourly thermal optimization results showing demand, generation and unmet heat. Data table follows."><rect x="36" y="15" width="780" height="195" fill="#f7fafb"/>{[['demand_mwth','#2563eb'],['generation_mwth','#047857'],['unserved_mwth','#b91c1c']].map(([key,color])=><polyline key={key} points={simulationPoints(plotted,key,peak)} fill="none" stroke={color} strokeWidth="2.2"/>)}<text x="36" y="230" fontSize="12">Start · UTC</text><text x="810" y="230" textAnchor="end" fontSize="12">End · UTC</text></svg><p className="muted">Blue: demand · Green: generation · Red: unmet heat (MWth). Full data in JSON export.</p></div>}
     <details><summary>Hourly dispatch table ({Math.min(168,plotted.length)} visible)</summary><div className="table-scroll"><table><thead><tr><th>UTC hour</th><th>Demand MWth</th><th>Generation MWth</th><th>Charge MWth</th><th>Discharge MWth</th><th>Unserved MWth</th><th>Storage SOC MWhth</th><th>Variable cost {currency}</th></tr></thead><tbody>{plotted.map(h=><tr key={h.timestamp_utc}><th scope="row">{h.timestamp_utc}</th>{['demand_mwth','generation_mwth','charge_mwth','discharge_mwth','unserved_mwth','soc_end_mwhth','variable_cost'].map(key=><td key={key}>{Number(h[key]).toFixed(3)}</td>)}</tr>)}</tbody></table></div></details>
   </>}
 </section>;
}
