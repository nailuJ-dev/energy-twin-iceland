import test from 'node:test';
import assert from 'node:assert/strict';
import {money,finiteMetric,trustworthySavings,outputHours,isDiagnosticsOnly} from '../src/optimizationUtils.js';

test('never display misleading savings for non-optimal dispatch',()=>{
 assert.equal(trustworthySavings({status:'infeasible',reference:{comparable:true,cost_saving:5}}),null);
 assert.equal(trustworthySavings({status:'optimal',reference:{comparable:false,cost_saving:5}}),null);
 assert.equal(trustworthySavings({status:'optimal',reference:{comparable:true,cost_saving:5}}),5);
});
test('preserves a zero cost-saving and rejects NaNs',()=>{
 assert.equal(trustworthySavings({status:'optimal',reference:{comparable:true,cost_saving:0}}),0);
 assert.equal(trustworthySavings({status:'optimal',reference:{comparable:true,cost_saving:NaN}}),null);
 assert.equal(money(null),'Not available');
 assert.equal(finiteMetric(Infinity),'Not available');
});
test('strict infeasible outputs are diagnostic, never an optimum',()=>{
 const r={status:'infeasible',hours:[],diagnostic:{hours:[{demand_mwth:5}]}};
 assert.ok(isDiagnosticsOnly(r));
 assert.equal(outputHours(r).length,1);
 assert.equal(outputHours({status:'optimal',hours:[{demand_mwth:1}]}).length,1);
});
