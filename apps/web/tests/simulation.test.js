import test from 'node:test';import assert from 'node:assert/strict';import {simulationPoints,formatEnergy} from '../src/simulationUtils.js';
test('draws deterministic chart coordinates',()=>assert.equal(simulationPoints([{x:0},{x:10}],'x',10),'36.0,210.0 816.0,15.0'));
test('rejects negative or invalid scientific data',()=>assert.throws(()=>simulationPoints([{x:-1}],'x',2)));
test('formatting preserves units',()=>assert.match(formatEnergy({generation_mwhth:2,unserved_mwhth:0,curtailed_mwhth:1}),/2.00 MWhth generated/));
