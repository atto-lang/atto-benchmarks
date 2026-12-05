import test from 'node:test';
import assert from 'node:assert/strict';
import { cases, run_pilot } from './scalar-pilot.mjs';
test('fixed corpus uses lossless process exit range and unique sources', () => {
  assert.equal(cases.length,6);
  assert.equal(new Set(cases.map(c=>c.id)).size,cases.length);
  assert.ok(cases.every(c=>Number.isInteger(c.expected)&&c.expected>=0&&c.expected<=127));
  assert.deepEqual(cases.map(c=>c.expected),[7,9,3,12,0,127]);
});
test('unknown mode and relative compiler rejected',()=>{
  assert.throws(()=>run_pilot('unknown','/bin/true'));
  assert.throws(()=>run_pilot('java','true'));
});
test('zero exit cannot stand in for compilation or guest result',()=>{
  assert.throws(()=>run_pilot('java','/bin/true'));
  assert.throws(()=>run_pilot('rust-wasm','/bin/true'));
  assert.throws(()=>run_pilot('llvm-native','/bin/true'));
});
test('missing or failing process cannot pass',()=>{
  assert.throws(()=>run_pilot('java','/nonexistent/atto-pilot-compiler'));
  assert.throws(()=>run_pilot('java','/bin/false'));
});
