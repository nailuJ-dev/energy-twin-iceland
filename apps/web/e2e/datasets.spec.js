import {test,expect} from '@playwright/test';
import {fileURLToPath} from 'node:url';
import {resolve,dirname} from 'node:path';

const fixture=resolve(dirname(fileURLToPath(import.meta.url)),'../../../samples/gaps-and-outliers.csv');
async function newStudy(page){
  await page.goto('/');
  const name=`Dataset E2E ${Date.now()}`;
  await page.getByLabel('Study name').fill(name);
  await page.getByRole('button',{name:'Create study'}).click();
  await expect(page.getByRole('heading',{name})).toBeVisible();
}
test('synthetic year is persisted, charted and paginated',async({page})=>{
  await newStudy(page);
  await page.getByRole('button',{name:'Generate synthetic year'}).click();
  await expect(page.getByText('Synthetic hourly year saved locally.',{exact:false})).toBeVisible({timeout:60000});
  await expect(page.getByText(/8760 observed hourly rows/)).toBeVisible();
  await expect(page.getByRole('img',{name:/Average demand daily profile/})).toBeVisible();
  await page.getByRole('button',{name:'Next week'}).click();
  await expect(page.getByText('169–336 of 8760')).toBeVisible();
  await page.reload();
  await expect(page.getByText(/8760 observed hourly rows/)).toBeVisible();
  const download=page.waitForEvent('download');
  await page.getByRole('button',{name:'Download original CSV'}).click();
  expect((await download).suggestedFilename()).toMatch(/^energytwin-.*\.csv$/);
});
test('CSV gaps and outliers display without interpolation',async({page})=>{
  await newStudy(page);
  await page.getByLabel('CSV file (up to 1.6 MB)').setInputFiles(fixture);
  await page.getByRole('button',{name:'Import and validate CSV'}).click();
  await expect(page.getByText(/4 observed hourly rows; 2 missing hours; 1 flagged rows/)).toBeVisible();
  await expect(page.getByText('temperature_outlier')).toBeVisible();
  await expect(page.getByText('USER-IMPORTED DATA — NOT INDEPENDENTLY VERIFIED')).toBeVisible();
});
