import test from 'node:test';
import assert from 'node:assert/strict';
import {finiteNumber} from '../src/api.js';

test('finiteNumber accepts valid physical inputs',()=>{
  assert.equal(finiteNumber('2.5',{strictlyPositive:true}),2.5);
  assert.equal(finiteNumber('0'),0);
});
test('finiteNumber rejects invalid values before request',()=>{
  for (const raw of ['',null,undefined,'NaN','Infinity','-1','hello']) {
    assert.throws(()=>finiteNumber(raw,{min:0}));
  }
  assert.throws(()=>finiteNumber('0',{strictlyPositive:true}));
});
test('finiteNumber rejects whitespace and non-form values',()=>{
  for(const raw of ['   ','\t',true,false,[],{}]) assert.throws(()=>finiteNumber(raw));
});
