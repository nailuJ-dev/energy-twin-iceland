import {useEffect,useState} from 'react';
import {api} from './api.js';
import {chartPoints,metrics,safePositiveInteger,summarizeDataset,validateCsvFile} from './datasetUtils.js';

function LineChart({days,metric}) {
  const points=chartPoints(days,metric);
  if (!points) return <p>No chart data available.</p>;
  const values=days.map(day=>day[metric]);
  const low=Math.min(...values),high=Math.max(...values);
  const unit=metric==='price_avg_per_mwhth'?'/MWhth':metrics[metric].unit;
  return <div className="chart-container">
    <div className="chart-header"><strong>{metrics[metric].label}</strong><small>{low.toFixed(2)} to {high.toFixed(2)} {unit}; {days.length} UTC days</small></div>
    <svg viewBox="0 0 860 310" role="img" aria-label={`${metrics[metric].label} daily profile; ${days.length} days. Values are also tabulated below.`}>
      <rect x="30" y="20" width="800" height="240" fill="#f7fafb" />
      {[20,80,140,200,260].map(y=><line key={y} x1="30" x2="830" y1={y} y2={y} stroke="#dde6e9" strokeWidth="1" />)}
      <polyline points={points.split(' ').map(point=>{const [x,y]=point.split(',').map(Number);return `${x+30},${y+20}`}).join(' ')} fill="none" stroke="#087e75" strokeWidth="2.5" strokeLinejoin="round" />
      <text x="30" y="285" fontSize="13" fill="#536875">{days[0].day_utc}</text>
      <text x="830" y="285" fontSize="13" textAnchor="end" fill="#536875">{days.at(-1).day_utc}</text>
      <text x="35" y="15" fontSize="12" fill="#536875">{high.toFixed(2)} {unit}</text>
    </svg>
  </div>;
}
function SaveCsv({studyId,selected,setError,setNotice}) {
  async function download() {
    setError('');setNotice('');
    try {
      const response=await fetch(`/api/v1/studies/${encodeURIComponent(studyId)}/datasets/${encodeURIComponent(selected.id)}/raw`,{cache:'no-store'});
      if(!response.ok) throw new Error('Raw CSV download failed');
      const blob=await response.blob();
      const url=URL.createObjectURL(blob);
      const a=document.createElement('a');a.href=url;a.download=`energytwin-${selected.id}.csv`;
      document.body.append(a);a.click();a.remove();URL.revokeObjectURL(url);
      setNotice('Original CSV downloaded. Verify redistribution rights before sharing.');
    } catch(e){setError(e.message)}
  }
  return <button type="button" className="secondary" onClick={download}>Download original CSV</button>;
}

export default function DatasetsPanel({studyId,currency,timezone,onDatasetsChanged}) {
  const [datasets,setDatasets]=useState([]);
  const [selectedId,setSelectedId]=useState('');
  const [overview,setOverview]=useState(null);
  const [series,setSeries]=useState(null);
  const [offset,setOffset]=useState(0);
  const [metric,setMetric]=useState('demand_avg_mwth');
  const [year,setYear]=useState('2025');
  const [seed,setSeed]=useState('42');
  const [syntheticName,setSyntheticName]=useState('Iceland illustrative hourly year');
  const [csvName,setCsvName]=useState('Imported demand and production profile');
  const [sourceNote,setSourceNote]=useState('');
  const [file,setFile]=useState(null);
  const [busy,setBusy]=useState(false);
  const [loading,setLoading]=useState(true);
  const [error,setError]=useState('');
  const [notice,setNotice]=useState('');
  const selected=datasets.find(d=>d.id===selectedId);
  useEffect(()=>{
    let active=true;
    setDatasets([]);setSelectedId('');setOverview(null);setSeries(null);setLoading(true);
    api(`/studies/${encodeURIComponent(studyId)}/datasets`).then(rows=>{
      if(!active)return;
      setDatasets(rows);setSelectedId(rows[0]?.id||'');
    }).catch(e=>{if(active)setError(e.message)}).finally(()=>{if(active)setLoading(false)});
    return ()=>{active=false};
  },[studyId]);
  useEffect(()=>{
    if(!selectedId){setOverview(null);return;}
    let active=true;setOverview(null);
    api(`/studies/${encodeURIComponent(studyId)}/datasets/${encodeURIComponent(selectedId)}/overview`)
      .then(data=>{if(active)setOverview(data)}).catch(e=>{if(active)setError(e.message)});
    return ()=>{active=false};
  },[studyId,selectedId]);
  useEffect(()=>{
    if(!selectedId){setSeries(null);return;}
    let active=true;setSeries(null);
    api(`/studies/${encodeURIComponent(studyId)}/datasets/${encodeURIComponent(selectedId)}/series?offset=${offset}&limit=168`)
      .then(data=>{if(active)setSeries(data)}).catch(e=>{if(active)setError(e.message)});
    return ()=>{active=false};
  },[studyId,selectedId,offset]);
  async function run(callback,success){
    setBusy(true);setError('');setNotice('');
    try {
      const created=await callback();
      const rows=await api(`/studies/${encodeURIComponent(studyId)}/datasets`);
      setDatasets(rows);setOffset(0);setSelectedId(created.id);setNotice(success);onDatasetsChanged?.();
    } catch(e){setError(e.message)} finally{setBusy(false)}
  }
  function generate(e){
    e.preventDefault();
    run(()=>api(`/studies/${encodeURIComponent(studyId)}/datasets/synthetic`,{
      method:'POST',body:{name:syntheticName,year:safePositiveInteger(year,{min:2000,max:2099}),seed:safePositiveInteger(seed,{min:0,max:1_000_000_000})}
    }),'Synthetic hourly year saved locally. No real Icelandic measurement was used.');
  }
  function importData(e){
    e.preventDefault();
    run(async()=>{
      validateCsvFile(file);
      const raw=new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(await file.arrayBuffer());
      return api(`/studies/${encodeURIComponent(studyId)}/datasets/import`,{
        method:'POST',body:{name:csvName,filename:file.name,source_note:sourceNote,csv:raw}
      });
    },'UTF-8 CSV imported; timestamps normalized to UTC and original content preserved.');
  }
  async function deleteSelected(){
    if(!selected || !window.confirm(`Permanently delete dataset "${selected.name}" and all its hourly records?`))return;
    setBusy(true);setError('');setNotice('');
    try {
      await api(`/studies/${encodeURIComponent(studyId)}/datasets/${encodeURIComponent(selected.id)}`,{method:'DELETE'});
      const rows=await api(`/studies/${encodeURIComponent(studyId)}/datasets`);
      setDatasets(rows);setSelectedId(rows[0]?.id||'');setOffset(0);
      setNotice('Dataset and samples deleted from this local study.');onDatasetsChanged?.();
    }catch(e){setError(e.message)}finally{setBusy(false)}
  }
  return <section className="panel" aria-labelledby="dataset-title">
    <div className="panel-head"><div><h2 id="dataset-title">Hourly datasets</h2><p>Preserved provenance, quality checks and daily/weekly inspection. No simulated dispatch.</p></div></div>
    {error&&<div role="alert" className="error">{error}</div>}
    {notice&&<p role="status" className="success-message">{notice}</p>}
    <div className="dataset-forms">
      <form onSubmit={generate} className="editor dataset-form">
        <h3>Generate illustrative synthetic year</h3>
        <label className="field">Dataset name<input required value={syntheticName} onChange={e=>setSyntheticName(e.target.value)} maxLength={120}/></label>
        <div className="dataset-input-row"><label className="field">Year<input required type="number" min="2000" max="2099" value={year} onChange={e=>setYear(e.target.value)}/></label>
          <label className="field">Seed (0–1 billion)<input required type="number" min="0" max="1000000000" value={seed} onChange={e=>setSeed(e.target.value)}/></label></div>
        <p className="muted">8,760 or 8,784 hourly observations with fixed seed; illustrative, not calibrated.</p>
        <button className="primary" type="submit" disabled={busy}>{busy?'Processing…':'Generate synthetic year'}</button>
      </form>
      <form onSubmit={importData} className="editor dataset-form">
        <h3>Import hourly CSV</h3>
        <label className="field">Dataset name<input required value={csvName} onChange={e=>setCsvName(e.target.value)} maxLength={120}/></label>
        <label className="field">CSV file (up to 1.6 MB)<input type="file" accept=".csv,text/csv" required onChange={e=>setFile(e.target.files?.[0]||null)}/></label>
        <label className="field">Source note / data provenance<textarea rows={2} maxLength={300} value={sourceNote} onChange={e=>setSourceNote(e.target.value)} placeholder="Provenance, acquisition date, rights checked separately"/></label>
        <p className="muted">Headers: <code>timestamp,demand_mwth,production_mwth,temperature_c,price_per_mwhth</code>. Timestamps need an explicit UTC offset.</p>
        <button className="primary" type="submit" disabled={busy}>{busy?'Processing…':'Import and validate CSV'}</button>
      </form>
    </div>
    {loading?<p role="status">Loading datasets…</p>:!datasets.length?<p className="disclaimer">No hourly datasets yet. Generate a year or import your own CSV to view the first real data-quality results.</p>:<>
      <div className="dataset-toolbar">
        <label className="field">Selected dataset<select value={selectedId} onChange={e=>{setSelectedId(e.target.value);setOffset(0)}}>{datasets.map(d=><option key={d.id} value={d.id}>{d.name} — {d.kind==='synthetic'?'Synthetic':'User-imported (unverified)'}</option>)}</select></label>
        {selected&&<div className="dataset-actions"><SaveCsv studyId={studyId} selected={selected} setError={setError} setNotice={setNotice}/><button type="button" className="secondary danger" disabled={busy} onClick={deleteSelected}>Delete dataset</button></div>}
      </div>
      {selected&&<>
        <p className="disclaimer"><strong>{selected.kind==='synthetic'?'SYNTHETIC DATA':'USER-IMPORTED DATA — NOT INDEPENDENTLY VERIFIED'}</strong> · {summarizeDataset(selected)}. All times normalized to UTC; study timezone: {timezone}.</p>
        <dl className="dataset-provenance"><div><dt>Source</dt><dd>{selected.source_note||'No note supplied'}</dd></div><div><dt>Coverage UTC</dt><dd>{selected.start_utc} — {selected.end_utc}</dd></div><div><dt>SHA-256 of original CSV</dt><dd><code>{selected.sha256}</code></dd></div>{selected.seed&&<div><dt>Generator</dt><dd>{selected.generator_version}; seed {selected.seed}</dd></div>}</dl>
        {!overview?<p role="status">Loading daily overview…</p>:<>
          <div className="dataset-toolbar"><label className="field">Daily chart measure<select value={metric} onChange={e=>setMetric(e.target.value)}>{Object.entries(metrics).map(([key,m])=><option key={key} value={key}>{m.label} ({key==='price_avg_per_mwhth'?currency+'/MWhth':m.unit})</option>)}</select></label></div>
          <LineChart days={overview.days} metric={metric}/>
          <p className="muted">Each chart point is a UTC-day average, not an hourly reading. Missing hours are not interpolated. The hourly table below shows original normalized values.</p>
          <details><summary>Daily aggregated data (tabular alternative)</summary><div className="table-scroll dataset-table"><table><thead><tr><th>UTC day</th><th>Observed hours</th><th>Avg demand MWth</th><th>Max demand MWth</th><th>Avg production MWth</th><th>Avg temp °C</th><th>Avg price {currency}/MWhth</th></tr></thead><tbody>{overview.days.map(d=><tr key={d.day_utc}><th scope="row">{d.day_utc}</th><td>{d.hours_observed}</td><td>{d.demand_avg_mwth.toFixed(3)}</td><td>{d.demand_max_mwth.toFixed(3)}</td><td>{d.production_avg_mwth.toFixed(3)}</td><td>{d.temperature_avg_c.toFixed(2)}</td><td>{d.price_avg_per_mwhth.toFixed(2)}</td></tr>)}</tbody></table></div></details>
        </>}
        <div className="dataset-toolbar"><h3>Hourly inspection — UTC</h3><div className="pager"><button className="secondary" type="button" disabled={offset===0} onClick={()=>setOffset(Math.max(0,offset-168))}>Previous week</button><span>{offset+1}–{Math.min(offset+168,selected.sample_count)} of {selected.sample_count}</span><button className="secondary" type="button" disabled={offset+168>=selected.sample_count} onClick={()=>setOffset(offset+168)}>Next week</button></div></div>
        {!series?<p role="status">Loading hourly series…</p>:<div className="table-scroll dataset-table"><table><thead><tr><th>UTC hour</th><th>Demand MWth</th><th>Production MWth</th><th>Temperature °C</th><th>Price {currency}/MWhth</th><th>Quality flags</th></tr></thead><tbody>{series.samples.map(s=><tr key={s.timestamp_utc}><th scope="row">{s.timestamp_utc}</th><td>{s.demand_mwth.toFixed(3)}</td><td>{s.production_mwth.toFixed(3)}</td><td>{s.temperature_c.toFixed(2)}</td><td>{s.price_per_mwhth.toFixed(2)}</td><td>{s.flags||'—'}</td></tr>)}</tbody></table></div>}
      </>}
    </>}
  </section>;
}
