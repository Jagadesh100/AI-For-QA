export const EMBEDDING_MODEL = 'nomic-embed-text';
export const CHUNK_SIZE = 1100;
export const CHUNK_OVERLAP = 150;

export function chunkPages(pages, size = CHUNK_SIZE, overlap = CHUNK_OVERLAP) {
  if (!Number.isInteger(size) || !Number.isInteger(overlap) || size <= 0 || overlap < 0 || overlap >= size) {
    throw new Error('Chunk size must be positive and overlap must be smaller than the chunk size.');
  }
  const chunks = [];
  for (const [pageIndex, page] of pages.entries()) {
    const text = page.replace(/\s+/g, ' ').trim();
    let start = 0;
    while (start < text.length) {
      let end = Math.min(start + size, text.length);
      if (end < text.length) {
        const boundary = text.lastIndexOf(' ', end);
        if (boundary > start + size / 2) end = boundary;
      }
      const content = text.slice(start, end).trim();
      if (content) chunks.push({ id: chunks.length + 1, page: pageIndex + 1, text: content });
      if (end === text.length) break;
      start = end - overlap;
    }
  }
  return chunks;
}

export function cosineSimilarity(a, b) {
  if (!a.length || a.length !== b.length) throw new Error('Embedding dimensions do not match.');
  let dot = 0;
  let normA = 0;
  let normB = 0;
  for (let i = 0; i < a.length; i++) {
    dot += a[i] * b[i];
    normA += a[i] ** 2;
    normB += b[i] ** 2;
  }
  if (!normA || !normB) throw new Error('Cannot compare a zero-length embedding vector.');
  return dot / Math.sqrt(normA * normB);
}
