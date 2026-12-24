const originalFetch = globalThis.fetch;
globalThis.fetch = async (url, options) => {
  if (!String(url).startsWith('http://127.0.0.1:11434/api/')) return originalFetch(url, options);
  const body = JSON.parse(options.body);
  if (String(url).endsWith('/api/embed')) {
    if (body.model !== 'nomic-embed-text' || body.input.some(text => !/^search_(document|query): /.test(text))) {
      return Response.json({ error: 'Missing Nomic retrieval task prefix' }, { status: 400 });
    }
    const vector = text => {
      const lower = text.toLowerCase();
      return [lower.includes('apple') ? 1 : 0.05, lower.includes('banana') ? 1 : 0.05, lower.includes('cherry') ? 1 : 0.05];
    };
    return Response.json({ embeddings: body.input.map(vector) });
  }
  if (String(url).endsWith('/api/chat')) {
    return Response.json({ message: { content: 'Synthetic answer [Chunk 1, page 1].' } });
  }
  return Response.json({ error: 'Unsupported mock endpoint' }, { status: 404 });
};
