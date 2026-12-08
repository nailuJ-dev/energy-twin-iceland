// Requires real Rust/Axum + SQLite + Python SciPy and compiled React UI; no mocks.
import {test,expect} from '@playwright/test';

test('cold snap scenario preserves baseline, compares strict results and downloads evidence',async({page})=>{
 test.setTimeout(120000);
 await page.goto('/');
 const name=`P05 cold snap ${Date.now()}`;
 await page.getByLabel('Study name').fill(name);
 await page.getByRole('button',{name:'Create study'}).click();
 await expect(page.getByRole('heading',{name})).toBeVisible();
 await page.getByLabel('Source name').fill('Synthetic flexible source');
 await page.getByLabel('Maximum (MWth)').fill('1000');
 await page.getByRole('button',{name:'Add source'}).click();
 await page.getByRole('button',{name:'Generate synthetic year'}).click();
 await expect(page.getByText('Synthetic hourly year saved locally.',{exact:false})).toBeVisible({timeout:60000});
 const scenarios=page.getByRole('region',{name:'P0.5 · Scenario comparison'});
 await scenarios.getByLabel('Horizon').selectOption('24');
 await scenarios.getByLabel('Demand multiplier').fill('1.1');
 await scenarios.getByRole('button',{name:'Run scenario comparison'}).click();
 await expect(scenarios.getByText(/Both strict scenarios certified/)).toBeVisible({timeout:90000});
 await expect(scenarios.getByText('compared',{exact:true}).first()).toBeVisible();
 await expect(scenarios.getByText(/Operating cost delta/)).toBeVisible();
 await scenarios.getByText(/Accessible hourly comparison table/).click();
 await expect(scenarios.getByRole('columnheader',{name:/Reference/}).first()).toBeVisible();
 const download=page.waitForEvent('download');
 await scenarios.getByRole('button',{name:'Export reproducible JSON'}).click();
 expect((await download).suggestedFilename()).toMatch(/^energytwin-scenario-.*\.json$/);
 await page.reload();
 await expect(page.getByRole('region',{name:'P0.5 · Scenario comparison'}).getByText(/Both strict scenarios certified|Reference strict status/)).toBeVisible();
});

test('source outage reports infeasibility and hides strict operating-cost delta',async({page})=>{
 test.setTimeout(120000);
 await page.goto('/');
 const name=`P05 source outage ${Date.now()}`;
 await page.getByLabel('Study name').fill(name);
 await page.getByRole('button',{name:'Create study'}).click();
 await expect(page.getByRole('heading',{name})).toBeVisible();
 await page.getByLabel('Source name').fill('Single heat source');
 await page.getByLabel('Maximum (MWth)').fill('1000');
 await page.getByRole('button',{name:'Add source'}).click();
 await page.getByRole('button',{name:'Generate synthetic year'}).click();
 await expect(page.getByText('Synthetic hourly year saved locally.',{exact:false})).toBeVisible({timeout:60000});
 const scenarios=page.getByRole('region',{name:'P0.5 · Scenario comparison'});
 await scenarios.getByLabel('Variant').selectOption('partial_outage');
 await scenarios.getByLabel('Horizon').selectOption('24');
 await scenarios.getByLabel('Available fraction (0 = complete outage)').fill('0');
 await scenarios.getByRole('button',{name:'Run scenario comparison'}).click();
 await expect(scenarios.getByText(/Strict comparison unavailable/)).toBeVisible({timeout:90000});
 await expect(scenarios.getByText('Not comparable')).toBeVisible();
});
