// Requires a running REAL Rust API with Python/SciPy; no API mocking.
import {test,expect} from '@playwright/test';

test('strict optimized dispatch persists, exports and does not fabricate baseline savings',async({page})=>{
 await page.goto('/');
 const study=`P04 ${Date.now()}`;
 await page.getByLabel('Study name').fill(study);
 await page.getByRole('button',{name:'Create study'}).click();
 await expect(page.getByRole('heading',{name:study})).toBeVisible();
 await page.getByRole('button',{name:'Add source'}).click();
 await page.getByRole('button',{name:'Generate synthetic year'}).click();
 await expect(page.getByText('Synthetic hourly year saved locally.',{exact:false})).toBeVisible({timeout:60000});
 const optimization=page.getByRole('region',{name:'P0.4 · Economic dispatch optimization'});
 await optimization.getByLabel('Optimization horizon').selectOption('24');
 await optimization.getByRole('button',{name:'Optimize strict heat dispatch'}).click();
 await expect(optimization.getByText('Optimal strict dispatch certified by solver and physics checks.')).toBeVisible({timeout:60000});
 await expect(optimization.getByText('optimal',{exact:true}).first()).toBeVisible();
 const download=page.waitForEvent('download');
 await optimization.getByRole('button',{name:'Export reproducible JSON'}).click();
 expect((await download).suggestedFilename()).toMatch(/^energytwin-optimization-.*\.json$/);
 await page.reload();
 await expect(page.getByRole('region',{name:'P0.4 · Economic dispatch optimization'}).getByText('optimal',{exact:true}).first()).toBeVisible();
});

test('strictly infeasible optimization clearly labels relaxation',async({page})=>{
 await page.goto('/');
 const study=`P04 shortage ${Date.now()}`;
 await page.getByLabel('Study name').fill(study);
 await page.getByRole('button',{name:'Create study'}).click();
 await expect(page.getByRole('heading',{name:study})).toBeVisible();
 await page.getByLabel('Maximum (MWth)').fill('0.1');
 await page.getByRole('button',{name:'Add source'}).click();
 await page.getByRole('button',{name:'Generate synthetic year'}).click();
 await expect(page.getByText('Synthetic hourly year saved locally.',{exact:false})).toBeVisible({timeout:60000});
 const optimization=page.getByRole('region',{name:'P0.4 · Economic dispatch optimization'});
 await optimization.getByLabel('Optimization horizon').selectOption('24');
 await optimization.getByRole('button',{name:'Optimize strict heat dispatch'}).click();
 await expect(optimization.getByText(/Strict dispatch is infeasible/)).toBeVisible({timeout:60000});
 await expect(optimization.getByText(/NOT a valid operation plan/i)).toBeVisible();
 await expect(optimization.getByText('Not applicable')).toBeVisible();
});
