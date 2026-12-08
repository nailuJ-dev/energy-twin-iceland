import {test,expect} from '@playwright/test';

/** P0.6 real local API + real HiGHS worker + report renderer E2E, no mock responses. */
test('HTML/PDF/CSV/manifest exports a saved P0.5 run',async ({request,page})=>{
 async function send(path,data){
  const response=await request.post(`/api/v1${path}`,{data});
  expect(response.status()).toBe(201);
  return response.json();
 }
 const study=await send('/studies',{name:'P0.6 report browser test',currency:'ISK',timezone:'Atlantic/Reykjavik'});
 await send(`/studies/${study.id}/sources`,{name:'Geothermal',kind:'geothermal',min_mwth:0,max_mwth:1000,variable_cost_per_mwhth:100});
 const dataset=await send(`/studies/${study.id}/datasets/synthetic`,{name:'P0.6 synthetic dataset',year:2025,seed:21});
 const scenario=await send(`/studies/${study.id}/scenarios`,{dataset_id:dataset.id,max_hours:24,
  baseline_use_storage:false,variant:{kind:'demand_change',demand_multiplier:1.1}});
 expect(scenario.status).toBe('compared');
 const uri=`/api/v1/studies/${study.id}/scenarios/${scenario.id}`;
 const html=await request.get(`${uri}/report.html`);
 expect(html.ok()).toBeTruthy();
 expect(html.headers()['content-security-policy']).toContain('sandbox');
 expect(await html.text()).toContain('P0.6 report browser test');
 const pdf=await request.get(`${uri}/report.pdf`);
 expect(pdf.ok()).toBeTruthy();
 expect((await pdf.body()).subarray(0,5).toString()).toBe('%PDF-');
 const csv=await request.get(`${uri}/report.csv`);
 expect(csv.ok()).toBeTruthy();
 expect((await csv.text()).trim().split('\n')).toHaveLength(25);
 const manifest=await request.get(`${uri}/report-manifest.json`);
 expect(manifest.ok()).toBeTruthy();
 expect((await manifest.json()).input_sha256).toBe(scenario.input_sha256);
 await page.goto('/');
 await page.getByRole('button',{name:'P0.6 report browser test'}).click();
 await expect(page.getByRole('link',{name:'Download PDF'})).toBeVisible();
 await expect(page.getByRole('link',{name:'Preview HTML report'})).toHaveAttribute('href',`${uri}/report.html`);
});
