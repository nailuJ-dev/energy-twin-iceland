import {test} from 'node:test';
import assert from 'node:assert/strict';
import {buildVariant,legacyStorageComparison,pairedSeries,strictCostDelta,scenarioHours,svgPoints} from '../src/scenarioUtils.js';
test('strict paired costs only when both are proven feasible',()=>{
 assert.equal(strictCostDelta({status:'compared',summary:{strictly_comparable_operating_cost:true,variable_cost_delta:-20}}),-20);
 assert.equal(strictCostDelta({status:'not_strictly_comparable',summary:{strictly_comparable_operating_cost:false,variable_cost_delta:20}}),null);
 assert.equal(strictCostDelta({status:'compared',summary:{strictly_comparable_operating_cost:true,variable_cost_delta:NaN}}),null);
});
test('outage requires a real study source',()=>{
 assert.throws(()=>buildVariant('partial_outage',{source_id:'wrong',availability_fraction:'0',start_hour:'0',duration_hours:'1'},[{id:'ok'}]));
 assert.deepEqual(buildVariant('partial_outage',{source_id:'ok',availability_fraction:'0.3',start_hour:'1',duration_hours:'2'},[{id:'ok'}]),
  {kind:'partial_outage',source_id:'ok',availability_fraction:0.3,start_hour:1,duration_hours:2});
});
test('invalid or unsafe numeric forms rejected',()=>{
 assert.throws(()=>buildVariant('cold_snap',{demand_multiplier:'',start_hour:'0',duration_hours:'24'}));
 assert.throws(()=>buildVariant('cold_snap',{demand_multiplier:'NaN',start_hour:'0',duration_hours:'24'}));
 assert.throws(()=>buildVariant('partial_outage',{source_id:'a',availability_fraction:'0.8',start_hour:'1.5',duration_hours:'24'},[{id:'a'}]));
});
test('scenario charts align by UTC timestamp and do not impute missing points',()=>{
 const base={status:'optimal',hours:[{timestamp_utc:'a',demand_mwth:2},{timestamp_utc:'b',demand_mwth:3}]};
 const variant={status:'optimal',hours:[{timestamp_utc:'a',demand_mwth:3},{timestamp_utc:'other',demand_mwth:4}]};
 assert.deepEqual(pairedSeries({reference:base,variant},'demand_mwth'),[{timestamp_utc:'a',baseline:2,variant:3,valid:true}]);
 assert.equal(scenarioHours({status:'infeasible',diagnostic:{hours:[{x:1}]}}).length,1);
 assert.ok(svgPoints([{baseline:1,variant:2}],'baseline',2));
});

test('added storage rejects free initial energy',()=>{
 const storage={capacity_mwhth:'5',charge_mwth:'2',discharge_mwth:'2',charge_efficiency:'.95',discharge_efficiency:'.95',initial_soc_mwhth:'3'};
 assert.throws(()=>buildVariant('add_storage',storage),/start empty/);
 assert.equal(buildVariant('add_storage',{...storage,initial_soc_mwhth:'0'}).storage.initial_soc_mwhth,0);
});

test('legacy preloaded storage is flagged before reporting',()=>{
 assert.equal(legacyStorageComparison({variant:{kind:'add_storage',storage:{initial_soc_mwhth:3}}}),true);
 assert.equal(legacyStorageComparison({variant:{kind:'add_storage',storage:{initial_soc_mwhth:0}}}),false);
});
