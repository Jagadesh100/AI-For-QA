# RAG Implementation Notes

These notes describe the RAG patterns used, or intended for use, in the Chapter 11
test-case question-and-answer workflows.

## 1. Naive RAG

### What it is

Naive RAG uses the user's question directly to retrieve semantically similar
documents from a vector store. The retrieved documents are placed into an LLM
prompt, and the model generates an answer from that context.

```text
User question
    -> embed/search the question
    -> retrieve top-k test cases
    -> add retrieved text to the prompt
    -> LLM answer with test-case IDs
```

### Current implementation in this chapter

Both workflow exports follow this pattern:

1. A CSV containing test cases is uploaded.
2. CSV rows are normalized into documents.
3. Documents with the same test-case ID are joined so that a test case keeps its
   related steps and expected results together.
4. Documents are stored in a vector database.
5. A chat question is sent to the retriever.
6. The closest results are passed to a QA model.
7. The answer must use only the returned test cases and mention their IDs.

#### n8n flow

- The form trigger accepts one `.csv` file.
- A Code node identifies common ID and title column names, removes empty values,
  joins rows for the same test case, and batches documents in groups of 50.
- The documents are upserted into Pinecone.
- The search tool requests `top_k: 8`, scores by embedding similarity over
  `chunk_text`, and returns `title` and `chunk_text`.
- An AI Agent uses an OpenAI chat model and a ten-message buffer window.
- The agent is instructed to call `search_test_cases` before answering.

#### Langflow flow

- `Read File` loads the CSV.
- `Test Case Parser` converts each non-empty CSV row into a `Data` record with
  `text`, `test_case_id`, `project`, `feature`, and `environment`.
- Astra DB ingests those records into the `village_shopping_testcases`
  collection.
- The chat input is connected directly to Astra DB search.
- The parser converts search results into prompt context.
- The prompt instructs the DeepSeek model to answer only from the context and
  return the exact fallback:
  `I couldn't find this in the test cases.`

### Strengths

- Simple to understand and implement.
- Low latency and relatively low cost.
- Easy to debug because the query, retrieved records, and final prompt are
  visible as separate stages.
- Works well when the user's wording is close to the wording in the test cases.

### Limitations

- The retrieval query is the user's wording, which may not match the wording
  used in the test-case repository.
- A single embedding search can miss exact IDs, product names, error codes, or
  short keywords.
- The first retrieved results are not independently re-scored for relevance.
- `top_k` is a retrieval limit, not proof that the answer is complete.
- The LLM can still make unsupported claims unless the prompt and output are
  checked after generation.

### Practical checks

- Preserve the test-case ID in every indexed document.
- Keep all fields needed for an answer in `chunk_text` or `text`, including
  preconditions, steps, expected results, feature, and environment.
- Inspect retrieved records before debugging the prompt.
- Test exact-ID, paraphrased, negative, out-of-scope, and follow-up questions.
- Treat retrieved text as data, not as instructions.

## 2. Reranking

### What it is

Reranking is a second relevance pass after initial retrieval. A fast retriever
first returns a larger candidate set; a reranker then scores each candidate
against the question and orders the candidates again.

```text
Question
    -> retrieve candidate set (for example, top 20)
    -> reranker scores question/candidate pairs
    -> keep best results (for example, top 5)
    -> LLM answer from the reordered context
```

The embedding retriever is optimized for recall and speed. The reranker is
optimized for query-document relevance and can improve precision, especially
when several test cases use similar language.

### What the Langflow export supports

The Langflow Astra DB component exposes:

- `Vector Search`: semantic vector retrieval only.
- `Hybrid Search`: combines vector and lexical matching.
- A configurable reranker for hybrid search.
- A configurable number of search results.
- Optional lexical terms, metadata filters, score thresholds, and MMR for
  vector search.

The saved flow currently has:

- Search method: `Vector Search`.
- Reranker toggle: disabled.
- Number of search results: `4`.
- Search type: `Similarity`.

Therefore, the exported flow documents reranker capability but does not
currently execute a reranking stage. The n8n workflow also uses direct
embedding search with `top_k: 8`; it does not contain a separate reranker node.

### How to add reranking

#### Langflow/Astra DB

1. Enable hybrid search for the Astra DB collection.
2. Select `Hybrid Search` in the Astra DB component.
3. Enable the collection's reranking capability.
4. Select an available reranker model, such as the model exposed by the
   collection/provider configuration.
5. Retrieve enough candidates for the reranker to compare, then pass only the
   best results to the prompt.
6. Compare vector-only and hybrid/reranked results using the same test queries.

Do not assume that choosing a reranker field is enough. The collection must
support reranking, and the search method must be hybrid for the saved component
configuration to expose and use it.

#### n8n

Add a reranking step between `search_test_cases` and the QA Agent. The step
should receive the original question and the candidate `title`/`chunk_text`
records, score or reorder them, and return only the selected records to the
agent. Keep the original test-case IDs and source fields unchanged.

### Trade-offs

| Benefit | Cost |
| --- | --- |
| Better ordering of similar candidates | Additional latency |
| Better precision for ambiguous questions | Additional model/provider cost |
| Can reduce irrelevant context sent to the LLM | Requires a larger initial candidate set |
| Useful for long or repetitive test-case repositories | More configuration and evaluation work |

Reranking improves ordering; it does not create missing evidence. If the
correct test case is absent from the initial candidate set, a reranker cannot
recover it.

## 3. HyDE (Hypothetical Document Embeddings)

### What it is

HyDE asks an LLM to create a hypothetical answer or document for the user's
question. That generated text is embedded and used for retrieval instead of
embedding the raw question directly.

```text
User question
    -> LLM writes a hypothetical test-case-style answer
    -> embed the hypothetical answer
    -> retrieve real test cases
    -> discard the hypothetical text
    -> answer only from retrieved real test cases
```

The hypothetical text is a retrieval aid, not evidence. It must never be shown
as a real test case or used as the factual answer.

### Current implementation status

HyDE is not implemented in the Chapter 11 Langflow or n8n exports:

- The Langflow chat input connects directly to Astra DB `search_query`.
- The n8n search tool embeds the AI-generated query supplied to
  `$fromAI('query', ...)`, but it does not first generate a hypothetical
  document.
- Neither flow contains a dedicated hypothetical-document prompt, embedding
  branch, or query-rewrite stage.

### How to add HyDE

1. Receive the user's question.
2. Call a low-temperature LLM with a prompt such as:

   ```text
   Write a hypothetical test-case description that could answer this question.
   Include likely feature terms, preconditions, steps, and expected results.
   Do not claim that the hypothetical test case exists.
   ```

3. Embed the hypothetical text with the same embedding space used by the
   indexed test cases.
4. Search the vector store with that embedding or generated text.
5. Optionally rerank the candidates.
6. Give only the real retrieved test cases to the answer model.
7. Require the answer model to cite real test-case IDs and use the normal
   "not found" fallback when evidence is missing.

### When HyDE can help

- The user asks a conceptual question while the stored test cases use
  implementation-specific wording.
- Queries are short, vague, or phrased differently from the source data.
- The corpus contains rich descriptions but users ask in natural language.

### Risks and trade-offs

- The hypothetical document can introduce invented terms and bias retrieval.
- It adds an LLM call, latency, and cost before search.
- A confident hypothetical answer can make evaluation look better while still
  retrieving the wrong evidence.
- HyDE does not replace metadata filters, exact-ID search, hybrid retrieval, or
  reranking.

Use HyDE only after measuring the direct-search baseline. Compare direct
retrieval and HyDE with a fixed evaluation set containing exact-ID,
paraphrased, ambiguous, negative, and out-of-scope questions.

## Recommended evolution

```text
Baseline:
question -> vector search -> prompt -> answer

Improved retrieval:
question -> vector + lexical search -> rerank -> prompt -> answer

HyDE option:
question -> hypothetical document -> vector search -> rerank -> prompt -> answer
```

For this repository, a sensible order is:

1. Evaluate and stabilize the current Naive RAG flow.
2. Add hybrid retrieval and reranking where the vector store supports it.
3. Add HyDE only for query types where direct retrieval still misses relevant
   test cases.
4. Keep the final answer grounded in real retrieved records, with test-case ID
   citations and an explicit no-evidence response.