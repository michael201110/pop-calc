// Run against the actual Pages binary. No network or provider account needed.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import create from '../build-pages/calculator.js';

const wasmBinary = readFileSync(new URL('../build-pages/calculator.wasm',import.meta.url));
const wasm = await create({wasmBinary});
wasm._boot();
const dispatch = wasm.cwrap('dispatch','string',['string']);
const run = cmd => JSON.parse(dispatch(cmd));
const tap = n => run('tap ' + n);

function openTile() {
  run('apps');
  run('apps next');
  run('apps next');
  tap(25); // Wrap to the final tile on the last page.
  return tap(49);
}
run('calc 2+3*4');
assert.equal(openTile().page,'tutor');
assert.equal(tap(42).tutor_draft,'2+3*4 = 14');
tap(5);
tap(41);
run('tutor set 2x+5=17');
assert.equal(tap(25).tutor_mode,0);
const first = tap(49).tutor_request;
assert.ok(first);
assert.equal(tap(34).tutor_request,0);
const next = tap(49).tutor_request;
assert.ok(next > first);
assert.equal(run('tutor ' + first + ' part stale').tutor_answer,'');
run('tutor ' + next + ' part Subtract ');
run('tutor ' + next + ' part five.');
assert.equal(run('tutor ' + next + ' done').tutor_count,1);
tap(49);
run('tutor type Why?');
assert.equal(tap(49).tutor_context,'2x+5=17\nSubtract five.');
tap(34);
tap(5);
assert.equal(tap(37).tutor_view,3);
assert.equal(tap(49).tutor_answer,'Subtract five.');
tap(5);
assert.equal(tap(35).tutor_item,3);
tap(5);
assert.equal(tap(36).tutor_item,4);
assert.equal(run('tutor set ' + 'x'.repeat(410)).tutor_draft.length,360);
const pending = tap(49).tutor_request;
assert.ok(pending);
assert.equal(run('exam').restricted,true);
assert.notEqual(run('tutor').page,'tutor');
assert.notEqual(openTile().page,'tutor');
assert.equal(run('tutor ' + pending + ' part stale').tutor_answer,undefined);
console.log('Tutor preview tests passed');
