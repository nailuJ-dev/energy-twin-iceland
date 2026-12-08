import {test,expect} from '@playwright/test';
test('simulate reference thermal balance and persist after reload',async({page})=>{
 await page.goto('/');const name=`P03 ${Date.now()}`;
 await page.getByLabel('Study name').fill(name);await page.getByRole('button',{name:'Create study'}).click();await expect(page.getByRole('heading',{name})).toBeVisible();
 await page.getByRole('button',{name:'Add source'}).click();await expect(page.getByText('Heat source saved.')).toBeVisible();
 await page.getByRole('button',{name:'Generate synthetic year'}).click();await expect(page.getByText('Synthetic hourly year saved locally.',{exact:false})).toBeVisible({timeout:60000});
 await page.getByLabel('Horizon').selectOption('24');await page.getByRole('button',{name:'Run thermal balance'}).click();
 await expect(page.getByText(/Reference simulation served|Strict service infeasible/)).toBeVisible({timeout:45000});
 await expect(page.getByRole('heading',{name:'Thermal balance · P0.3'})).toBeVisible();
 await page.reload();await expect(page.getByText(/MWhth generated/)).toBeVisible();
});
