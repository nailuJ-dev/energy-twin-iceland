import {useEffect, useState} from 'react';
import {api,finiteNumber} from './api.js';
import DatasetsPanel from './DatasetsPanel.jsx';
import SimulationPanel from './SimulationPanel.jsx';
import OptimizationPanel from './OptimizationPanel.jsx';
import ScenariosPanel from './ScenariosPanel.jsx';

const sourceTypes = [
  ['geothermal','Geothermal'],['boiler','Boiler'],['heat_pump','Heat pump'],['other','Other source']
];
const initially = {name:'',currency:'ISK',timezone:'Atlantic/Reykjavik'};
const sourceEmpty = {name:'',kind:'geothermal',min_mwth:'0',max_mwth:'5',variable_cost_per_mwhth:'0'};
const storageEmpty = {capacity_mwhth:'20',charge_mwth:'4',discharge_mwth:'4',charge_efficiency:'0.95',discharge_efficiency:'0.95',initial_soc_mwhth:'0'};
function FormField({label, name, type='text', value, onChange, min, step, required=true, hint, children}) {
  return <label className="field"><span>{label}</span>{children || <input required={required} name={name} type={type} min={min} step={step} value={value} onChange={onChange} />}{hint&&<small>{hint}</small>}</label>;
}
function ErrorMessage({message}) {return message ? <div role="alert" className="error">{message}</div> : null;}
function BusyButton({busy,children}) {return <button className="primary" type="submit" disabled={busy}>{busy?'Saving…':children}</button>}

export default function App() {
  const [studies,setStudies]=useState([]);
  const [datasetRevision,setDatasetRevision]=useState(0);
  const [id,setId]=useState('');
  const [detail,setDetail]=useState(null);
  const [newStudy,setNewStudy]=useState(initially);
  const [source,setSource]=useState(sourceEmpty);
  const [storage,setStorage]=useState(storageEmpty);
  const [error,setError]=useState('');
  const [notice,setNotice]=useState('');
  const [busy,setBusy]=useState(false);
  const [loading,setLoading]=useState(true);
  const [storageEdited,setStorageEdited]=useState(false);

  async function refreshList() { const rows=await api('/studies');setStudies(rows);return rows; }
  async function refreshDetail(studyId) {
    if (!studyId) {setDetail(null);return;}
    const doc=await api(`/studies/${encodeURIComponent(studyId)}`);
    setDetail(doc);
    setStorageEdited(false);
    setStorage(doc.storage ? Object.fromEntries(Object.entries(doc.storage).filter(([k])=>k!=='study_id').map(([k,v])=>[k,String(v)])) : storageEmpty);
  }
  useEffect(()=>{
    let active=true;
    api('/studies').then(rows=>{
      if (!active)return;
      setStudies(rows);
      if (rows.length) setId(rows[0].id);
    }).catch(e=>{if(active)setError(e.message)}).finally(()=>{if(active)setLoading(false)});
    return ()=>{active=false};
  },[]);
  useEffect(()=>{
    let active=true;
    if (!id) {setDetail(null);return;}
    setDetail(null);
    api(`/studies/${encodeURIComponent(id)}`).then(doc=>{
      if(!active)return;
      setDetail(doc);
      setStorageEdited(false);
      setStorage(doc.storage ? Object.fromEntries(Object.entries(doc.storage).filter(([k])=>k!=='study_id').map(([k,v])=>[k,String(v)])) : storageEmpty);
    }).catch(e=>{if(active)setError(e.message)});
    return ()=>{active=false};
  },[id]);
  function onChangeForm(setter) {return e=>setter(previous=>({...previous,[e.target.name]:e.target.value}));}
  async function action(fn,success) {
    setBusy(true);setError('');setNotice('');
    try {await fn();setNotice(success);} catch(e){setError(e.message);} finally{setBusy(false)}
  }
  function createStudy(e){
    e.preventDefault();
    action(async()=>{
      const created=await api('/studies',{method:'POST',body:newStudy});
      await refreshList();
      setId(created.id);setNewStudy(initially);
    },'Study created and saved locally.');
  }
  function createSource(e){
    e.preventDefault();
    action(async()=>{
      const payload={...source,min_mwth:finiteNumber(source.min_mwth),max_mwth:finiteNumber(source.max_mwth,{strictlyPositive:true}),variable_cost_per_mwhth:finiteNumber(source.variable_cost_per_mwhth)};
      await api(`/studies/${encodeURIComponent(id)}/sources`,{method:'POST',body:payload});
      setSource(sourceEmpty);await refreshDetail(id);
    },'Heat source saved.');
  }
  function removeSource(sourceId) {
    if(!window.confirm('Remove this heat source from the study?'))return;
    action(async()=>{
      await api(`/studies/${encodeURIComponent(id)}/sources/${encodeURIComponent(sourceId)}`,{method:'DELETE'});
      await refreshDetail(id);
    },'Source removed.');
  }
  function saveStorage(e){
    e.preventDefault();
    action(async()=>{
      const payload=Object.fromEntries(Object.entries(storage).map(([k,v])=>[k,finiteNumber(v,{strictlyPositive:k!=='initial_soc_mwhth'})]));
      await api(`/studies/${encodeURIComponent(id)}/storage`,{method:'PUT',body:payload});
      await refreshDetail(id);
    },'Storage configuration saved.');
  }
  async function downloadExport(){
    setError('');setNotice('');
    try{
      const data=await api(`/studies/${encodeURIComponent(id)}/export`);
      const blob=new Blob([JSON.stringify(data,null,2)],{type:'application/json'});
      const url=URL.createObjectURL(blob);
      const anchor=document.createElement('a');anchor.href=url;anchor.download=`energytwin-${id}.json`;
      document.body.append(anchor);anchor.click();anchor.remove();URL.revokeObjectURL(url);
      setNotice('Configuration exported. This is not a simulation report.');
    }catch(e){setError(e.message)}
  }
  return <div className="app-shell">
    <a className="skip-link" href="#main-content">Skip to study content</a>
    <header className="topbar"><div className="brand"><span className="brandmark">ET</span><div><strong>EnergyTwin Iceland</strong><small>Thermal study workspace · P0.8 candidate</small></div></div><span className="offline-pill">Local-first · No cloud required</span></header>
    <div className="layout">
      <aside className="sidebar" aria-label="Study navigation">
        <div className="section-kicker">WORKSPACE</div>
        <h2>Studies</h2>
        {loading?<p role="status">Loading local studies…</p>:studies.length===0?<p className="muted">No studies yet. Create your first study.</p>:<nav aria-label="Saved studies">{studies.map(s=><button key={s.id} className={'study-nav '+(s.id===id?'selected':'')} type="button" disabled={busy} aria-current={s.id===id?'page':undefined} onClick={()=>{setId(s.id);setError('');setNotice('')}}><span>{s.name}</span><small>{s.currency} · {s.timezone}</small></button>)}</nav>}
        <form className="sidebar-form" onSubmit={createStudy}>
          <h3>New study</h3>
          <FormField label="Study name" name="name" value={newStudy.name} onChange={onChangeForm(setNewStudy)}/>
          <FormField label="Currency" name="currency" value={newStudy.currency} onChange={onChangeForm(setNewStudy)}><select name="currency" value={newStudy.currency} onChange={onChangeForm(setNewStudy)}><option>ISK</option><option>EUR</option><option>USD</option><option>NOK</option><option>DKK</option><option>SEK</option><option>GBP</option></select></FormField>
          <FormField label="IANA timezone" name="timezone" value={newStudy.timezone} onChange={onChangeForm(setNewStudy)} hint="Example: Atlantic/Reykjavik"/>
          <BusyButton busy={busy}>Create study</BusyButton>
        </form>
      </aside>
      <main id="main-content" className="content" tabIndex={-1}>
        <ErrorMessage message={error}/>
        {notice&&<p role="status" className="success-message">{notice}</p>}
        {!id?<div className="empty-state"><h1>Build a documented thermal energy study</h1><p>Create a study to configure multiple heat sources and thermal storage. P0.3 includes reference simulation and P0.4 adds HiGHS optimization. P0.5 compares configurable scenarios; P0.6 exports consultant reports and evidence. Hourly data ingestion is available after creating a study.</p></div>:!detail||detail.study.id!==id?<p role="status">Loading study…</p>:<>
          <div className="page-head"><div><div className="section-kicker">THERMAL ENERGY STUDY</div><h1>{detail.study.name}</h1><p className="muted">{detail.study.timezone} · {detail.study.currency} · Hourly data and reference simulation</p></div><button type="button" className="secondary" onClick={downloadExport}>Export configuration JSON</button></div>
          <div className="metrics"><div className="metric"><small>Installed thermal capacity</small><strong>{detail.installed_capacity_mwth.toLocaleString(undefined,{maximumFractionDigits:3})} <span>MWth</span></strong></div><div className="metric"><small>Heat sources</small><strong>{detail.sources.length}</strong></div><div className="metric"><small>Thermal storage</small><strong>{detail.storage?`${detail.storage.capacity_mwhth} MWhth`:'Not configured'}</strong></div></div>
          <p className="disclaimer"><strong>Model status: P0.3 reference heuristic available.</strong> Installed capacity is a sum of declared maxima, not a dispatch result, guaranteed heat output or validated saving.</p>
          <section className="panel" aria-labelledby="sources-title"><div className="panel-head"><div><h2 id="sources-title">Heat sources</h2><p>Static nameplate parameters, in thermal units.</p></div></div>
            {detail.sources.length===0?<p className="muted">No heat sources configured.</p>:<div className="table-scroll"><table><thead><tr><th scope="col">Source</th><th scope="col">Type</th><th scope="col">Min MWth</th><th scope="col">Max MWth</th><th scope="col">{detail.study.currency}/MWhth</th><th scope="col">Action</th></tr></thead><tbody>{detail.sources.map(s=><tr key={s.id}><th scope="row">{s.name}</th><td>{sourceTypes.find(x=>x[0]===s.kind)?.[1]||s.kind}</td><td>{s.min_mwth}</td><td>{s.max_mwth}</td><td>{s.variable_cost_per_mwhth}</td><td><button type="button" className="text-button" disabled={busy} onClick={()=>removeSource(s.id)} aria-label={`Remove ${s.name}`}>Remove</button></td></tr>)}</tbody></table></div>}
            <form className="editor" onSubmit={createSource}><h3>Add a heat source</h3><div className="form-grid"><FormField label="Source name" name="name" value={source.name} onChange={onChangeForm(setSource)}/><FormField label="Source type" name="kind" value={source.kind} onChange={onChangeForm(setSource)}><select name="kind" value={source.kind} onChange={onChangeForm(setSource)}>{sourceTypes.map(([value,label])=><option key={value} value={value}>{label}</option>)}</select></FormField><FormField label="Minimum (MWth)" name="min_mwth" type="number" min="0" step="any" value={source.min_mwth} onChange={onChangeForm(setSource)}/><FormField label="Maximum (MWth)" name="max_mwth" type="number" min="0.00001" step="any" value={source.max_mwth} onChange={onChangeForm(setSource)}/><FormField label={`Variable cost (${detail.study.currency}/MWhth)`} name="variable_cost_per_mwhth" type="number" min="0" step="any" value={source.variable_cost_per_mwhth} onChange={onChangeForm(setSource)}/></div><BusyButton busy={busy}>Add source</BusyButton></form>
          </section>
          <section className="panel" aria-labelledby="storage-title"><h2 id="storage-title">Thermal storage</h2><p className="muted">Optional static storage definition. P0.3 calculates reference storage trajectories.</p>
            <form className="editor" onSubmit={saveStorage}><div className="form-grid">{[
              ['capacity_mwhth','Capacity (MWhth)'],['charge_mwth','Charge limit (MWth)'],['discharge_mwth','Discharge limit (MWth)'],['charge_efficiency','Charge efficiency (0–1)'],['discharge_efficiency','Discharge efficiency (0–1)'],['initial_soc_mwhth','Initial energy (MWhth)']
            ].map(([key,label])=><FormField key={key} label={label} name={key} type="number" min="0" step="any" value={storage[key]??''} onChange={e=>{onChangeForm(setStorage)(e);setStorageEdited(true)}} />)}</div><BusyButton busy={busy}>Save storage</BusyButton>{storageEdited&&<p className="muted">Unsaved storage changes</p>}</form>
          </section>
          <DatasetsPanel key={id} studyId={id} currency={detail.study.currency} timezone={detail.study.timezone} onDatasetsChanged={()=>setDatasetRevision(x=>x+1)} />
          <SimulationPanel key={id} studyId={id} currency={detail.study.currency} sourceCount={detail.sources.length} datasetRevision={datasetRevision} />
          <OptimizationPanel key={id} studyId={id} currency={detail.study.currency} sourceCount={detail.sources.length} datasetRevision={datasetRevision} storageConfigured={Boolean(detail.storage)} />
          <ScenariosPanel key={id} studyId={id} currency={detail.study.currency} sourceCount={detail.sources.length} sources={detail.sources} storageConfigured={Boolean(detail.storage)} datasetRevision={datasetRevision} />
        </>}
      </main>
    </div>
    <footer>EnergyTwin Iceland · Open source · Apache-2.0 · P0.6 consultant reports · no plant control</footer>
  </div>;
}
