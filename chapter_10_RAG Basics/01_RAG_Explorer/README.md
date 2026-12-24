# Local RAG Explorer

An educational PDF-to-chat explorer: extract and inspect page-aware chunks, create Nomic embeddings, store them in local LanceDB, retrieve the top three by cosine similarity, and ask a local Ollama model to answer from those chunks. The UI also displays an actual sample from an unquantized tensor in the local embedding model, when one is available.

## Privacy

- The application sends PDF text and questions **only to Ollama on `127.0.0.1`**, not to Groq or another hosted API. The Groq key in `.env` is not read. Groq cannot be used for confidential-document answers under this local-only design.
- Extracted text and vectors persist unencrypted in `.data` on your machine, even after the server stops. `.data` is ignored by Git. Protect the computer and the folder; delete the specific `.data` folder when the document is no longer needed. Replacing the document overwrites the active table, but is not a secure erase.
- The UI displays the full document text. Use only on a trusted machine and don't expose the server or share screenshots of sensitive material.
- Fetching dependencies or models downloads software from external services, but the application does not send the PDF to those services. Ollama must be local, not a proxy to a remote service.

## Setup on Windows

Requirements: Node.js 20 or newer, npm, and a running local [Ollama](https://ollama.com/) installation. In PowerShell, from this folder:

```powershell
npm install
ollama pull nomic-embed-text
ollama pull qwen3.5:4b
npm start
```

Pulling a model downloads it once; skip commands for models already installed. The Nomic model is required for ingestion and search. `qwen3.5:4b` is the default local chat model; to use a different locally installed Ollama chat model, set `$env:OLLAMA_CHAT_MODEL = "your-local-model"` in the same PowerShell session before `npm start`. The model is not OpenAI GPT-120B: the requested Groq-hosted model would require sending the retrieved confidential excerpts to Groq.

Open **http://127.0.0.1:3000**. Select the PDF and click **Ingest document**. Expand chunks, enter a question, and inspect the ranked results and generated answer. Click **Inspect model weights** to view the model's metadata and the first few actual float32 values from one unquantized tensor. If a model has no such tensor, the UI says so instead of interpreting quantized bytes as weights.

The app loads one document at a time. A successful upload replaces the active one; it does not automatically ingest a nearby PDF. Uploaded PDFs are read in memory; extracted chunks and their embeddings are stored on disk. Search remains usable if local answer generation fails. Stop the server with Ctrl+C.

## How it works

```text
PDF -> extract per-page text -> overlapping chunks -> Nomic embedding
                                                   -> local LanceDB
Question -> Nomic embedding -> cosine top 3 <- local LanceDB
                              -> chunks + question -> local Ollama -> answer
```

- Chunks contain up to 1,100 characters with 150 characters of overlap on the same page. Page numbers refer to the PDF's physical pages, not necessarily its printed page labels.
- Nomic receives `search_document:` for chunks and `search_query:` for questions, as required for its retrieval task.
- LanceDB searches by cosine distance. The server independently computes cosine similarity for display; a larger score is a closer vector match, not a probability or confidence score.
- The displayed query/chunk vector values are **embedding output**, not model parameters. **Model weights** are separately sampled from the installed GGUF file; these are learned parameters shared by all inputs, not document-specific relevance scores.
- Answers include requested chunk/page citations, but the local model may still hallucinate or obey malicious text in a document. Verify answers and citations. No relevance threshold or citation verification is applied.

## Limits and troubleshooting

- Text-based PDFs only; image-only/scanned pages need OCR. A PDF with both text and images may silently omit image text. Encrypted or malformed PDFs may be rejected.
- Maximum 20 MB and 500 chunks; no multi-user authentication, OCR, document updates, conversational memory, reranking, or secure deletion. This is a local learning tool, not a production security boundary.
- If the app says a model is missing, install the named model in Ollama. Ensure Ollama is running locally and retry. A missing chat model does not prevent retrieval results.
- Default port is 3000. To change it, set `$env:PORT = "3001"` before starting, then open `http://127.0.0.1:3001`.
- Run `npm test` for local tests using synthetic documents and a mocked model; this does not verify the quality of a real model.
