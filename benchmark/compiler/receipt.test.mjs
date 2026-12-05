import test from 'node:test';
import assert from 'node:assert/strict';
import { compareReceipts } from './receipt.mjs';
const a = Object.freeze({schema:1, compiler_tree:'a'.repeat(40), source_digest:'b'.repeat(64), output_digest:'c'.repeat(64), profile_digest:'d'.repeat(64), environment_digest:'e'.repeat(64), flags_digest:'f'.repeat(64), mode:'jvm', session:'cold', outcome:'passed', executed:true, exit_code:0, elapsed_ns:100, peak_rss_bytes:80});
const b = Object.freeze({...a, compiler_tree:'b'.repeat(40), mode:'native', elapsed_ns:50, peak_rss_bytes:20});
test('eligible paired samples', () => assert.deepEqual(compareReceipts(a,b), {time_ratio:2,rss_ratio:4}));
for (const [key,value] of Object.entries({source_digest:'0'.repeat(64), output_digest:'0'.repeat(64), profile_digest:'0'.repeat(64), environment_digest:'0'.repeat(64), flags_digest:'0'.repeat(64), session:'warm', outcome:'not_executed', executed:false, exit_code:1, elapsed_ns:0, peak_rss_bytes:undefined, compiler_tree:'bad', mode:'unknown', schema:2})) {
  test(`reject ${key} mismatch/invalid value`, () => assert.throws(() => compareReceipts(a,{...b,[key]:value})));
}
test('reject coercible non-string identity', () => assert.throws(() => compareReceipts(a,{...b,compiler_tree:[b.compiler_tree]})));
test('reject unsafe numeric duration', () => assert.throws(() => compareReceipts(a,{...b,elapsed_ns:Number.MAX_SAFE_INTEGER+1})));
