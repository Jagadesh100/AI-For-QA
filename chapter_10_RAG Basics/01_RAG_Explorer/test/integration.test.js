import test from 'node:test';
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { mkdtemp, rm } from 'node:fs/promises';
import net from 'node:net';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.dirname(path.dirname(fileURLToPath(import.meta.url)));

function syntheticPdf() {
  const objects = [
    '<< /Type /Catalog /Pages 2 0 R >>',
    '<< /Type /Pages /Kids [3 0 R 4 0 R 5 0 R] /Count 3 >>',
    '<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 6 0 R >> >> /Contents 7 0 R >>',
    '<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 6 0 R >> >> /Contents 8 0 R >>',
    '<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 6 0 R >> >> /Contents 9 0 R >>',
    '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>',
    ...['apple red fruit', 'banana yellow fruit', 'cherry red fruit'].map(text => {
      const stream = `BT /F1 12 Tf 72 720 Td (${text}) Tj ET`;
      return `<< /Length ${Buffer.byteLength(stream)} >>\nstream\n${stream}\nendstream`;
    })
  ];
  let contents = '%PDF-1.4\n';
  const offsets = [0];
  for (const [i, object] of objects.entries()) {
    offsets.push(Buffer.byteLength(contents));
    contents += `${i + 1} 0 obj\n${object}\nendobj\n`;
  }
  const xref = Buffer.byteLength(contents);
  contents += `xref\n0 ${offsets.length}\n0000000000 65535 f \n`;
  contents += offsets.slice(1).map(offset => `${String(offset).padStart(10, '0')} 00000 n \n`).join('');
  contents += `trailer\n<< /Size ${offsets.length} /Root 1 0 R >>\nstartxref\n${xref}\n%%EOF\n`;
  return Buffer.from(contents);
}

async function unusedPort() {
  const server = net.createServer();
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  const port = server.address().port;
  await new Promise(resolve => server.close(resolve));
  return port;
}

test('PDF ingestion, persistence, cosine top three, local chat and validation', async t => {
  const data = await mkdtemp(path.join(os.tmpdir(), 'rag-explorer-test-'));
  const port = await unusedPort();
  const base = `http://127.0.0.1:${port}`;
  let server;
  let log = '';
  async function start() {
    server = spawn(process.execPath, ['--import', './test/mock-ollama.js', 'server.js'], {
      cwd: root, env: { ...process.env, PORT: String(port), RAG_DATA_DIR: data }, stdio: ['ignore', 'pipe', 'pipe']
    });
    server.stdout.on('data', chunk => { log += chunk; });
    server.stderr.on('data', chunk => { log += chunk; });
    for (let i = 0; i < 80; i++) {
      if (server.exitCode !== null) throw new Error(`Server exited: ${log}`);
      try { if ((await fetch(`${base}/api/document`)).ok) return; } catch { /* Startup in progress. */ }
      await new Promise(resolve => setTimeout(resolve, 100));
    }
    throw new Error(`Server did not start: ${log}`);
  }
  async function stop() {
    if (server && server.exitCode === null) {
      server.kill();
      await new Promise(resolve => server.once('exit', resolve));
    }
  }
  t.after(async () => { await stop(); await rm(data, { recursive: true, force: true }); });
  await start();
  const form = new FormData();
  form.append('pdf', new Blob([syntheticPdf()], { type: 'application/pdf' }), 'synthetic.pdf');
  const upload = await fetch(`${base}/api/ingest`, { method: 'POST', body: form });
  assert.equal(upload.status, 200, await upload.clone().text());
  const document = await upload.json();
  assert.equal(document.chunks.length, 3);
  assert.deepEqual(document.chunks.map(chunk => chunk.page), [1, 2, 3]);
  const options = { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ question: 'banana' }) };
  const response = await fetch(`${base}/api/search`, options);
  assert.equal(response.status, 200, await response.clone().text());
  const results = await response.json();
  assert.equal(results.chunks.length, 3);
  assert.equal(results.chunks[0].page, 2);
  assert.ok(results.chunks[0].score > results.chunks[1].score);
  assert.equal(results.dimensions, 3);
  const chatOptions = { ...options, body: JSON.stringify({
    question: 'banana', documentId: results.documentId, chunkIds: results.chunks.map(chunk => chunk.id)
  }) };
  const chat = await fetch(`${base}/api/chat`, chatOptions);
  assert.equal(chat.status, 200);
  assert.match((await chat.json()).answer, /Synthetic answer/);
  assert.equal((await fetch(`${base}/api/search`, { ...options, body: JSON.stringify({ question: '' }) })).status, 400);
  assert.equal((await fetch(`${base}/api/chat`, options)).status, 400);
  assert.equal((await fetch(`${base}/api/chat`, { ...options, body: JSON.stringify({
    question: 'banana', documentId: 'stale-document', chunkIds: [1]
  }) })).status, 409);
  assert.equal((await fetch(`${base}/api/document`, { headers: { Origin: 'https://example.com' } })).status, 403);
  await stop();
  await start();
  const restored = await (await fetch(`${base}/api/document`)).json();
  assert.equal(restored.chunks.length, 3);
});
