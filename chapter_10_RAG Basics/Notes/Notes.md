# RAG (Retrieval-Augmented Generation) — Interview-Ready Notes

> **One-liner:** RAG is a pattern that lets an LLM answer using *your* data by **retrieving** relevant context first, **augmenting** the prompt with it, and then **generating** an answer grounded in that context.

---

## 1. What is RAG?

**RAG = Retrieval-Augmented Generation.** Instead of relying only on what the LLM learned during training, RAG fetches relevant documents at query time and passes them to the LLM as context.

**Why it exists (the problem it solves):**
- LLMs have a **knowledge cutoff** — they don't know recent or private data.
- LLMs **hallucinate** when they don't know something.
- Fine-tuning is expensive and slow to update; RAG updates instantly by changing the data store.
- RAG gives **citations / traceability** — you can show which source the answer came from.

**Analogy:** An open-book exam. The LLM is the student; the vector database is the textbook index; RAG is the student looking up the right page before answering.

**RAG vs Fine-tuning (common interview question):**

| Aspect | RAG | Fine-tuning |
|---|---|---|
| Purpose | Add *knowledge* / fresh data | Change *behavior* / style / format |
| Cost | Low, no retraining | High, needs GPU + data |
| Freshness | Real-time (update the index) | Stale until retrained |
| Hallucination | Reduced (grounded in sources) | Not directly reduced |
| Citations | Yes | No |
| Best for | Q&A over docs, support bots, enterprise search | Tone, classification, domain jargon |

---

## 2. The RAG Pipeline (two phases)

RAG has **two phases**:

1. **Ingestion (offline / indexing)** — prepare and store your data.
2. **Retrieval + Augmentation + Generation (online / query time)** — answer the user's question.

```mermaid
flowchart LR
    subgraph ING["1. INGESTION (offline)"]
        A[Documents<br/>PDF, HTML, DB, API] --> B[Load / Parse]
        B --> C[Chunk / Split]
        C --> D[Embed chunks]
        D --> E[(Vector Database)]
    end

    subgraph QRY["2. QUERY TIME (online)"]
        Q[User Question] --> QE[Embed question]
        QE --> R[Retrieve top-k<br/>similar chunks]
        E -.similarity search.-> R
        R --> AUG[Augment prompt<br/>context + question]
        AUG --> G[LLM Generation]
        G --> ANS[Grounded Answer<br/>+ citations]
    end
```

---

## 3. Ingestion

**Definition:** Ingestion is the **offline pipeline** that turns raw source data into a searchable vector index. It runs once (and again whenever data changes).

**Steps:**

1. **Load / Collect** — pull data from sources: PDFs, Word docs, web pages, Confluence/Jira, databases, APIs, CSV, emails.
2. **Parse / Extract** — convert to clean text. Handle tables, images (OCR), headers/footers, code blocks.
3. **Clean / Normalize** — remove boilerplate, fix encoding, deduplicate.
4. **Chunk / Split** — break long documents into smaller pieces (e.g., 200–1000 tokens) with some **overlap** (e.g., 10–20%) so meaning isn't cut at boundaries.
   - Why chunk? Embeddings have token limits; smaller chunks give more precise retrieval; the LLM context window is limited.
   - Strategies: fixed-size, recursive character splitting, sentence/paragraph-aware, semantic chunking, document-structure-aware (by heading).
5. **Embed** — convert each chunk into a vector using an embedding model.
6. **Store** — save vectors + metadata (source, page, title, timestamp) in a **vector database**.
7. **(Optional) Index** — build ANN index (HNSW, IVF) for fast similarity search.

**Interview tip:** Mention **metadata** — storing source/title/date lets you filter and cite. Mention **incremental re-ingestion** — only re-embed changed documents.

---

## 4. Retrieval

**Definition:** Retrieval is finding the **most relevant chunks** for the user's question from the vector store.

**How it works:**
1. Embed the user's question with the **same embedding model** used at ingestion.
2. Search the vector DB for the **top-k** most similar vectors (nearest neighbors).
3. Return the matching chunks (text + metadata).

**Similarity metrics:**
- **Cosine similarity** — angle between vectors (most common for text).
- **Dot product** — magnitude-sensitive; used by some models.
- **Euclidean (L2) distance** — straight-line distance.

**Search types:**
- **Dense retrieval** — vector/semantic similarity (captures meaning, synonyms).
- **Sparse retrieval** — keyword-based (BM25, TF-IDF) — good for exact terms, IDs, names.
- **Hybrid retrieval** — combine dense + sparse, then merge with **Reciprocal Rank Fusion (RRF)**. Best in practice.
- **Reranking** — retrieve a larger candidate set (e.g., top 50), then a **cross-encoder reranker** re-scores to top 5 for precision.

**Key knobs:** `top_k`, similarity threshold, chunk size, metadata filters (e.g., `date > 2024`, `department = HR`).

**Common failure:** bad retrieval = bad answer. "Garbage in, garbage out." Retrieval quality is the #1 lever in RAG.

---

## 5. Augmentation

**Definition:** Augmentation is **injecting the retrieved context into the prompt** sent to the LLM.

**Typical prompt structure:**

```text
System: Answer ONLY using the context below. If the answer is not in the
context, say "I don't know." Cite sources as [1], [2].

Context:
[1] <retrieved chunk 1>
[2] <retrieved chunk 2>
[3] <retrieved chunk 3>

User question: <question>
```

**What augmentation does:**
- Grounds the model in facts (reduces hallucination).
- Provides fresh/private knowledge.
- Enables citations.
- Lets you control tone/format via instructions.

**Techniques:**
- **Prompt stuffing** — put chunks directly in the prompt (simple, most common).
- **Context compression** — summarize/trim chunks to fit the window.
- **Query rewriting / expansion** — rephrase the question for better retrieval (multi-query).
- **HyDE** — generate a hypothetical answer, embed it, and retrieve with that.
- **Re-ranking + dedup** — keep only the best, non-redundant chunks.

**Interview tip:** Mention **context window limits** and **lost-in-the-middle** — LLMs attend best to the start/end of long context, so order matters.

---

## 6. Generation

**Definition:** Generation is the LLM producing the **final answer** using the augmented prompt.

**What happens:**
- The LLM reads the question + retrieved context and writes a natural-language answer.
- With good instructions it **stays grounded**, **cites sources**, and **admits when it doesn't know**.

**Quality controls:**
- **Grounding instructions** — "answer only from context."
- **Citations** — map answer claims to chunk IDs.
- **Guardrails** — refuse out-of-scope questions, block prompt injection from retrieved content.
- **Post-checks** — faithfulness/groundedness evaluation, hallucination detection.
- **Streaming** — stream tokens to the user for UX.

**Evaluation metrics (RAG triad):**
- **Context relevance** — are retrieved chunks relevant to the question?
- **Faithfulness / groundedness** — is the answer supported by the context?
- **Answer relevance** — does the answer actually address the question?
- Tools: RAGAS, TruLens, DeepEval, LangSmith.

---

## 7. Embeddings

**Definition:** An **embedding** is a dense vector (list of numbers, e.g., 384–3072 dimensions) that represents the **meaning** of text. Similar meanings → vectors close together in space.

**Why they matter:** They turn text into math so a computer can measure **semantic similarity** — "car" and "automobile" are close even though the words differ.

**Key properties:**
- Fixed-size vector per input.
- Same model must be used for ingestion and query.
- Distance = similarity (cosine/dot/L2).
- Multilingual and multimodal variants exist.

### Types of embeddings

| Type | What it embeds | Example models |
|---|---|---|
| **Text / Dense** | Words, sentences, paragraphs | OpenAI `text-embedding-3-small/large`, Cohere Embed, Voyage, BGE, E5, Sentence-BERT |
| **Sparse** | Learned term weights (keyword-like) | SPLADE, BM25 (classic sparse) |
| **Multimodal** | Text + image + audio in one space | CLIP, ImageBind, Gemini embeddings, Cohere Embed v4 |
| **Image** | Images | CLIP, ResNet features |
| **Code** | Source code | CodeBERT, Voyage-code, OpenAI embeddings |
| **Graph / Node** | Graph nodes/edges | Node2Vec, GraphSAGE |
| **ColBERT / late-interaction** | Token-level multi-vectors | ColBERT, ColBERTv2 |

**By dimension / compression:** full-precision vs **quantized** (int8, binary) embeddings for cheaper storage.

### Free vs Paid embedding models

| Tier | Examples | Notes |
|---|---|---|
| **Free / Open-source (self-host)** | BGE, E5, Sentence-BERT (`all-MiniLM-L6-v2`), Nomic Embed, Jina, Instructor, GTE, CLIP | Run locally; cost = your compute/GPU. Great for privacy. |
| **Free tier (hosted)** | Google Gemini embeddings (free tier), Cohere trial, Hugging Face Inference (limited), Ollama local models | Rate-limited free tiers. |
| **Paid (API)** | OpenAI `text-embedding-3-*`, Cohere Embed, Voyage AI, Google Vertex embeddings, AWS Bedrock (Titan/Cohere) | Pay per token; higher quality/managed. |

**Interview tip:** "Free vs paid" is really **open-source/self-hosted vs hosted API**. Open-source is free to use but you pay in infrastructure; hosted APIs are paid but zero-ops.

---

## 8. Vector Databases

**Definition:** A **vector database** stores embeddings and performs fast **nearest-neighbor (ANN) search** — "find the vectors closest to this query vector" — at scale, with metadata filtering and CRUD.

**Why not a normal DB?** SQL can't efficiently do "find the 5 most similar vectors among 10 million." Vector DBs use **ANN indexes** (HNSW, IVF, PQ) to make it fast.

**Core features:** similarity search (cosine/dot/L2), metadata filtering, hybrid search, CRUD/upsert, namespaces/collections, scaling, persistence.

**ANN index types (good to name-drop):**
- **HNSW** — graph-based, fast, high memory (most popular).
- **IVF / IVF-PQ** — cluster + product quantization, memory-efficient.
- **Flat / brute force** — exact but slow; fine for small data.

### Types of vector databases

| Type | Examples | Free / Paid |
|---|---|---|
| **Dedicated vector DB (open-source, self-host)** | Qdrant, Milvus, Weaviate, Chroma, LanceDB, Vespa, Vald | Free (self-host); paid managed cloud |
| **Dedicated vector DB (managed/cloud)** | Pinecone, Zilliz Cloud, Qdrant Cloud, Weaviate Cloud, Milvus/Zilliz | Paid (some free tiers) |
| **Vector search extension in existing DB** | pgvector (Postgres), Redis (RediSearch), Elasticsearch/OpenSearch, MongoDB Atlas Vector Search, Cassandra, ClickHouse | Free if self-host; paid managed |
| **In-memory / lightweight (dev & local)** | FAISS (library, not a DB), Chroma, LanceDB, SQLite-vec | Free |
| **Search-engine based** | Elasticsearch, OpenSearch, Vespa, Typesense | Free self-host / paid cloud |
| **Cloud data-platform native** | Pinecone, Azure AI Search, AWS OpenSearch/Kendra, Google Vertex AI Vector Search | Paid (some free tiers) |

**FAISS note:** FAISS is a **library** for similarity search, not a full database (no persistence/CRUD server). Interviewers like this distinction.

### Free vs Paid vector DBs

| Tier | Examples |
|---|---|
| **Free / Open-source (self-host)** | Qdrant, Milvus, Weaviate, Chroma, LanceDB, pgvector, FAISS, Vespa, OpenSearch |
| **Free tier (managed)** | Pinecone (starter), Qdrant Cloud (free tier), Weaviate Cloud (sandbox), Zilliz (free tier), MongoDB Atlas (free cluster), Supabase (pgvector free tier) |
| **Paid (managed/enterprise)** | Pinecone (paid plans), Zilliz Cloud, Qdrant Cloud, Weaviate Cloud, Azure AI Search, Vertex AI Vector Search, AWS OpenSearch |

**How to choose (interview answer):**
- **Already on Postgres?** → pgvector (simplest).
- **Need scale + managed?** → Pinecone / Qdrant Cloud / Zilliz.
- **Self-host + privacy?** → Qdrant / Milvus / Weaviate.
- **Local dev / prototype?** → Chroma / FAISS / LanceDB.
- **Hybrid keyword + vector?** → Elasticsearch/OpenSearch or Qdrant/Weaviate hybrid.

---

## 9. Quick Interview Q&A

**Q: What is RAG in one sentence?**
A: Retrieval-Augmented Generation is a technique where an LLM retrieves relevant documents from an external knowledge base and uses them as context to generate a grounded, up-to-date answer.

**Q: What are the two phases of RAG?**
A: Ingestion (offline: load → chunk → embed → store) and query-time (online: embed query → retrieve → augment → generate).

**Q: Why chunk documents?**
A: Embedding models and LLM context windows have limits; smaller chunks improve retrieval precision and fit the context. Overlap preserves meaning across boundaries.

**Q: What is an embedding?**
A: A dense numeric vector representing the meaning of text, so semantic similarity becomes vector distance.

**Q: What is a vector database?**
A: A database optimized to store embeddings and run fast approximate nearest-neighbor (ANN) search with metadata filtering.

**Q: Dense vs sparse retrieval?**
A: Dense = semantic vectors (meaning); sparse = keyword weights (BM25). Hybrid combines both, often with RRF, then reranks.

**Q: How do you reduce hallucination in RAG?**
A: Strong grounding instructions, citations, relevance thresholds, reranking, "I don't know" fallback, and faithfulness evaluation.

**Q: RAG vs fine-tuning?**
A: RAG adds knowledge/freshness cheaply with citations; fine-tuning changes behavior/style and is costly. Often used together.

**Q: What is the RAG triad?**
A: Context relevance, faithfulness (groundedness), answer relevance.

**Q: Name 3 open-source vector DBs and 2 managed ones.**
A: Open-source: Qdrant, Milvus, Weaviate (also Chroma, pgvector). Managed: Pinecone, Zilliz Cloud (also Qdrant Cloud, Weaviate Cloud).

**Q: What is HNSW?**
A: Hierarchical Navigable Small World — a graph-based ANN index that gives fast, high-recall similarity search at the cost of memory.

**Q: What is reranking?**
A: A second-stage cross-encoder that re-scores retrieved candidates for higher precision before sending the best few to the LLM.

**Q: What is HyDE?**
A: Hypothetical Document Embeddings — generate a fake answer, embed it, and use it to retrieve real documents.

**Q: What metadata should you store with chunks?**
A: Source, title, page/section, timestamp, author, access level — for filtering, citations, and freshness.

**Q: What are common RAG failure modes?**
A: Bad chunking, poor retrieval (wrong top-k), context overflow, lost-in-the-middle, stale index, prompt injection via retrieved content, no citations.

---

## 10. Cheat Sheet

| Term | Meaning |
|---|---|
| **RAG** | Retrieve → Augment → Generate |
| **Ingestion** | Offline: load, parse, chunk, embed, store |
| **Retrieval** | Find top-k similar chunks for the query |
| **Augmentation** | Inject retrieved context into the prompt |
| **Generation** | LLM writes grounded answer with citations |
| **Embedding** | Vector representation of meaning |
| **Vector DB** | Store + ANN search over embeddings |
| **Chunking** | Splitting docs into embeddable pieces with overlap |
| **Top-k** | Number of chunks retrieved |
| **Reranker** | Cross-encoder that re-scores candidates |
| **Hybrid search** | Dense + sparse combined (RRF) |
| **HNSW / IVF** | ANN index algorithms |
| **RAG triad** | Context relevance, faithfulness, answer relevance |
