import test from 'node:test';
import assert from 'node:assert/strict';
import { chunkPages, cosineSimilarity } from '../rag.js';

test('chunks retain page numbers and overlap without crossing pages', () => {
  const chunks = chunkPages(['alpha beta gamma delta epsilon zeta', 'second page'], 20, 5);
  assert.equal(chunks.at(-1).page, 2);
  assert.equal(chunks.at(-1).text, 'second page');
  assert.ok(chunks.filter(chunk => chunk.page === 1).length > 1);
  assert.ok(chunks.every(chunk => chunk.text.length <= 20));
  assert.deepEqual(chunks.map(chunk => chunk.id), chunks.map((_, i) => i + 1));
  assert.throws(() => chunkPages(['x'], 10, 10));
});

test('cosine similarity ranks matching vectors and rejects invalid vectors', () => {
  assert.ok(Math.abs(cosineSimilarity([1, 0], [1, 0]) - 1) < 1e-12);
  assert.ok(Math.abs(cosineSimilarity([1, 0], [0, 1])) < 1e-12);
  assert.throws(() => cosineSimilarity([1], [1, 2]));
  assert.throws(() => cosineSimilarity([0, 0], [1, 0]));
});
