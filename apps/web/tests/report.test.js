import test from 'node:test';
import assert from 'node:assert/strict';
import {reportUrls} from '../src/reportUtils.js';

test('P0.6 report links include study and run and all four formats',()=>{
 const v=reportUrls('study-a','run-z');
 assert.equal(v.pdf,'/api/v1/studies/study-a/scenarios/run-z/report.pdf');
 assert.equal(v.html,'/api/v1/studies/study-a/scenarios/run-z/report.html');
 assert.equal(v.csv,'/api/v1/studies/study-a/scenarios/run-z/report.csv');
 assert.equal(v.manifest,'/api/v1/studies/study-a/scenarios/run-z/report-manifest.json');
 assert.equal(v.raw,'/api/v1/studies/study-a/scenarios/run-z/export');
});
test('P0.6 identifiers are URL-component encoded and required',()=>{
 assert.match(reportUrls('x&z','foo/bar').pdf,/x%26z\/scenarios\/foo%2Fbar\/report.pdf$/);
 assert.throws(()=>reportUrls('','run'));
 assert.throws(()=>reportUrls('sid',''));
});
