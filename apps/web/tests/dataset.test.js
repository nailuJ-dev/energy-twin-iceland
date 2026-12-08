import test from 'node:test';
import assert from 'node:assert/strict';
import {chartPoints,safePositiveInteger,validateCsvFile,summarizeDataset} from '../src/datasetUtils.js';
test('rejects bad synthetic generator settings',()=>{
  assert.equal(safePositiveInteger('2025',{min:2000,max:2099}),2025);
  for(const value of ['NaN','2.5','-1','', '2e3','9007199254740993'])
    assert.throws(()=>safePositiveInteger(value,{min:0,max:1000000000}));
});
test('CSV limits enforce safe local import size',()=>{
  assert.throws(()=>validateCsvFile({name:'bad.txt',size:50}));
  assert.throws(()=>validateCsvFile({name:'dataset.csv',size:2000000}));
  assert.doesNotThrow(()=>validateCsvFile({name:'dataset.csv',size:1000}));
});
test('chart points handle constant and varying values',()=>{
  assert.equal(chartPoints([{demand_avg_mwth:5},{demand_avg_mwth:5}],'demand_avg_mwth'),'0.00,240.00 800.00,240.00');
  assert.equal(chartPoints([{demand_avg_mwth:1},{demand_avg_mwth:5}],'demand_avg_mwth'),'0.00,240.00 800.00,0.00');
});
test('quality summary does not imply synthetic data are measured',()=>{
  assert.match(summarizeDataset({sample_count:8760,gap_hours:3,outlier_count:2}),/3 missing hours/);
});
