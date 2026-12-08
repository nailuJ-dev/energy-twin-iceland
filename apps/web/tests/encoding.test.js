import test from 'node:test';
import assert from 'node:assert/strict';
test('strict UTF-8 decoder rejects malformed client files',()=>{
  const decoder=new TextDecoder('utf-8',{fatal:true});
  assert.throws(()=>decoder.decode(Uint8Array.from([0xc3,0x28])),TypeError);
  assert.equal(decoder.decode(new TextEncoder().encode('temperature_c,MWth\n')), 'temperature_c,MWth\n');
});
