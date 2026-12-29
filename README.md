# Document Q&A API

I built this because I wanted document Q&A that cannot hallucinate: there is no
LLM in here at all. Documents are chunked and indexed with TF-IDF (standard
library only), a question retrieves the most relevant passages, and the answer
is those passages quoted back with citations like `[doc:fees#0]`. If nothing
matches, it says so instead of inventing an answer.

## Architecture

- `src/document_qa_api/index.py`: overlapping word-window chunking, tokenizer
  with stopword removal, TF-IDF index, cosine-similarity search.
- `src/document_qa_api/api.py`: `DocumentQA` with an offline-testable
  `handle(method, path, body) -> (status, dict)` core (`GET /health`,
  `POST /documents`, `POST /ask`) plus an `http.server` adapter.
- `scripts/demo.py`: ingests 6 short docs I wrote, asks 6 labelled questions.

## Quickstart

```bash
python scripts/demo.py
PYTHONPATH=src python -m unittest discover -s tests -v
```

Python 3.11+, standard library only. No dependencies, no API keys, works offline.

## Demo results (measured)

`python scripts/demo.py`:

```
Document Q&A demo: 6 docs ingested, 6 chunks indexed
  [HIT] How much does the care plan cost per month?        [doc:fees#0] score=0.439
  [HIT] How long does a website project take to launch?    [doc:timeline#0] score=0.419
  [HIT] What does the warranty cover?                      [doc:warranty#0] score=0.264
  [HIT] Are daily backups and SSL included in hosting?     [doc:hosting#0] score=0.599
  [HIT] Can customers book appointments online...?         [doc:booking#0] score=0.459
  [HIT] How do nearby customers find the business...?      [doc:seo#0] score=0.529
Retrieval: top-1 hit on 6/6 labelled questions (100.0%)
```

Honest framing: 6 short documents on distinct topics with questions I wrote to
match them. Top-1 at 100 percent proves the retrieval pipeline works end to
end, not that TF-IDF would hold up on a large overlapping corpus.

Run the HTTP server with `PYTHONPATH=src python -m document_qa_api` (port 8090).

12 unit tests, all passing.

## Limitations

- TF-IDF is keyword matching. Synonyms and paraphrases with no shared words
  will miss; embeddings would fix that at the cost of a dependency or API.
- Answers are quoted passages, not composed sentences. Readable, but blunt.
- The index rebuilds IDF on every ingest, which is fine at this scale and
  wasteful at a large one.
- No persistence, no auth on the HTTP adapter, plain text documents only.

## License

MIT. See [LICENSE](LICENSE).
