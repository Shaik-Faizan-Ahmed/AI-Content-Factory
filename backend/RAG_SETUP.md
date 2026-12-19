# Local hybrid retrieval setup

Nova's research pipeline uses SerpAPI for web search and runs passage retrieval locally. The local retriever combines BM25 keyword ranking with sentence-transformer embeddings and reciprocal-rank fusion. It does not require a vector database or send passage embeddings to a hosted embedding API.

## Install

From the backend's active Python environment, install the dependencies:

```powershell
pip install -r requirements.txt
```

The `sentence-transformers` package installs the local embedding runtime. On the first research run, the default model, `sentence-transformers/all-MiniLM-L6-v2`, must be available in the local Hugging Face cache. The first download requires an internet connection; later runs use the cached model. CPU inference is supported, though the first model load can take a while.

To select another locally available SentenceTransformers model, set this in `backend/.env`:

```env
RAG_EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
RAG_EMBEDDING_REVISION=c9745ed1d9f207416be6d2e6f8de32d1f16199bf
```

To require cache-only loading and skip all model download attempts, set:

```env
RAG_EMBEDDING_OFFLINE=1
```

With this enabled, a missing or incomplete local model cache produces a retrieval warning and the system falls back to BM25.

The model and revision are pinned by default for repeatable local results. Changing either may require downloading it and checking its language coverage and retrieval quality. The default model is intended for English text.

## Web search

Set `SERPAPI_RAG_KEY` or `SERPAPI_KEY` in `backend/.env` for web search. Local embeddings do not make web search offline: SerpAPI still needs internet access and a valid key.

If the embedding runtime or model cannot load, retrieval falls back to BM25 keyword ranking and records a warning in project state. If web search or page extraction yields little or no evidence, the workflow continues with an explicit warning rather than silently claiming that the output is source-verified.

## Evidence and limits

Retrieved pages are divided into overlapping passages. The best passages are selected using lexical and semantic ranking and passed to the research and CIG generators with stable source and passage IDs. The CIG validator checks that quoted text occurs in its cited passage. This proves traceability of the quotation, not that the passage logically supports the claim. Semantic claim verification and a reproducible retrieval-quality benchmark remain separate future work.
