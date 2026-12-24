const $ = selector => document.querySelector(selector);
const escapeHtml = value => String(value).replace(/[&<>"']/g, char => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[char]);
const vectorText = vector => vector.map(n => Number(n).toFixed(4)).join(', ');

function notice(message, error = false) {
  const element = $('#notice');
  element.textContent = message;
  element.className = error ? 'error' : '';
  element.hidden = !message;
}

async function request(url, options) {
  const response = await fetch(url, options);
  const body = await response.json();
  if (!response.ok) throw new Error(body.error || `Request failed (${response.status}).`);
  return body;
}

function showDocument(data) {
  $('#chunk-count').textContent = `${data.chunks.length} CHUNKS`;
  if (!data.chunks.length) return;
  $('#document-summary').textContent = `${data.chunks[0].source} · ${data.chunks.length} chunks · up to ${data.chunkSize} characters, ${data.overlap} overlap`;
  $('#chunks').innerHTML = data.chunks.map(chunk => `<details class="chunk"><summary class="chunk-head"><strong>Chunk ${chunk.id}</strong><span class="chip">PAGE ${chunk.page}</span></summary><p>${escapeHtml(chunk.text)}</p></details>`).join('');
}

$('#pdf').addEventListener('change', event => {
  $('#file-name').textContent = event.target.files[0]?.name || 'Up to 20 MB · selectable text';
});

$('#upload-form').addEventListener('submit', async event => {
  event.preventDefault();
  const button = event.currentTarget.querySelector('button');
  const file = $('#pdf').files[0];
  if (!file) return;
  button.disabled = true;
  notice('Extracting pages, creating chunks, and embedding locally. This may take a few minutes.');
  try {
    const body = new FormData();
    body.append('pdf', file);
    const data = await request('/api/ingest', { method: 'POST', body });
    showDocument(data);
    $('#results').className = 'empty';
    $('#results').innerHTML = '<div class="empty-icon">⌕</div><strong>Ready to search</strong><p>Ask a question to see the top matches.</p>';
    $('#answer').hidden = true;
    notice(`Ingested ${data.chunks.length} chunks locally.`);
  } catch (error) {
    notice(error.message, true);
  } finally {
    button.disabled = false;
  }
});

$('#search-form').addEventListener('submit', async event => {
  event.preventDefault();
  const question = $('#question').value.trim();
  if (!question) return;
  const button = event.currentTarget.querySelector('button');
  button.disabled = true;
  $('#answer').hidden = true;
  notice('Embedding the question and retrieving the closest chunks locally…');
  try {
    const options = { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ question }) };
    const result = await request('/api/search', options);
    $('#results').className = '';
    $('#results').innerHTML = `<div class="section-title"><h3>Top ${result.chunks.length} matches</h3><span class="chip">COSINE SIMILARITY</span></div>
      <p class="muted">The server compares ${result.dimensions}-dimensional vectors. Higher cosine similarity means a closer match; it is not confidence.</p>
      <div class="mono vector">Question vector, first 12 values: [${vectorText(result.queryVectorPreview)}]</div>` +
      result.chunks.map((chunk, index) => `<article class="result"><div class="result-head"><strong>#${index + 1} · Chunk ${chunk.id} · Page ${chunk.page}</strong><span class="score">${chunk.score.toFixed(4)}</span></div>
        <p>${escapeHtml(chunk.text)}</p><div class="mono vector">Chunk vector, first 12 values: [${vectorText(chunk.vectorPreview)}]</div></article>`).join('');
    notice('Top matches retrieved. Generating a local answer…');
    const answer = await request('/api/chat', {
      ...options,
      body: JSON.stringify({ question, documentId: result.documentId, chunkIds: result.chunks.map(chunk => chunk.id) })
    });
    $('#answer-text').textContent = answer.answer;
    $('#answer-model').textContent = `Generated locally with ${answer.model}. Check the cited chunks; answers can be incorrect.`;
    $('#answer').hidden = false;
    notice('Search and answer complete.');
  } catch (error) {
    notice(error.message, true);
  } finally {
    button.disabled = false;
  }
});

$('#weights-button').addEventListener('click', async event => {
  event.currentTarget.disabled = true;
  try {
    const data = await request('/api/model');
    const sample = data.weights.sample;
    $('#weights').textContent = `Embedding model: ${data.embeddingModel}\nChat model: ${data.chatModel}\nParameters: ${data.details.parameter_size || 'not reported'}\nQuantization: ${data.details.quantization_level || 'not reported'}\nTensors: ${data.weights.tensorCount}\n\n` +
      (sample ? `Learned tensor: ${sample.name}\nShape: [${sample.shape.join(', ')}]\nEncoding: ${sample.encoding}\nFirst ${sample.values.length} actual parameter values:\n[${vectorText(sample.values)}]` : data.weights.message);
  } catch (error) {
    $('#weights').textContent = `Unable to inspect weights: ${error.message}`;
  } finally {
    event.currentTarget.disabled = false;
  }
});

request('/api/document').then(showDocument).catch(error => notice(error.message, true));
