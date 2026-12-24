import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtemp, rm, writeFile } from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import { inspectWeights } from '../gguf.js';

test('reads actual float32 weights from a GGUF tensor', async t => {
  const dir = await mkdtemp(path.join(os.tmpdir(), 'rag-gguf-test-'));
  t.after(() => rm(dir, { recursive: true, force: true }));
  const u32 = n => { const b = Buffer.alloc(4); b.writeUInt32LE(n); return b; };
  const u64 = n => { const b = Buffer.alloc(8); b.writeBigUInt64LE(BigInt(n)); return b; };
  const string = s => Buffer.concat([u64(Buffer.byteLength(s)), Buffer.from(s)]);
  const header = Buffer.concat([
    Buffer.from('GGUF'), u32(3), u64(1), u64(0),
    string('norm.weight'), u32(1), u64(2), u32(0), u64(0)
  ]);
  const values = Buffer.alloc(8);
  values.writeFloatLE(0.5, 0);
  values.writeFloatLE(-1.25, 4);
  const filename = path.join(dir, 'model.gguf');
  await writeFile(filename, Buffer.concat([header, Buffer.alloc((32 - header.length % 32) % 32), values]));
  const result = await inspectWeights(filename);
  assert.equal(result.tensorCount, 1);
  assert.equal(result.sample.name, 'norm.weight');
  assert.deepEqual(result.sample.shape, [2]);
  assert.deepEqual(result.sample.values, [0.5, -1.25]);
  await writeFile(filename, 'not a gguf');
  await assert.rejects(inspectWeights(filename), /not a GGUF/);
});
