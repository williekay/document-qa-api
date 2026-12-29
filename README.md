# Document Q&A API

I built this because I wanted document Q&A that cannot hallucinate: there is
no LLM in here at all. Documents are chunked and indexed with TF-IDF
(standard library only), a question retrieves the most relevant passages, and
the answer is those passages quoted back with citations like `[doc:fees#0]`.
If nothing matches, it says so instead of inventing an answer.

Python 3.11+, standard library only. No dependencies, no API keys, works offline.

## Architecture

```mermaid
flowchart TD
    A[HTTP client / CLI] --> B[API api.py / CLI cli.py]
    B --> C[Service service.py]
    C --> D[Domain index.py<br/>chunking + TF-IDF]
    C --> E[(SQLite documents storage.py)]
    E -->|rebuild index on startup| D
    C -->|extractive cited passages| A
```

Layers: domain (`index.py`, `seed.py`), service (`service.py`), storage
(`storage.py`, SQLite), API/CLI (`api.py`, `cli.py`), env config, typed
errors, structured JSON logging. Detail in [docs/architecture.md](docs/architecture.md)
and [docs/api.md](docs/api.md).

Features: ingest with titles/tags, bulk ingest with per-item errors,
replace-on-reingest, list with search/tag filtering and pagination,
get/delete, ask with `top_k` and `min_score`, health/metrics with ask hit
rate, and a synthetic seed corpus. Documents persist in SQLite; the index is
rebuilt from storage on startup.

## Quickstart

```bash
python scripts/demo.py
PYTHONPATH=src python -m unittest discover -s tests -v
docker compose up --build   # HTTP API on :8090
```

Docker build and run verified Dec 29, 2026: image `williekay/document-qa-api:local` built from this Dockerfile and the container health endpoint returned 200.

## Usage

```bash
PYTHONPATH=src python -m document_qa_api seed
PYTHONPATH=src python -m document_qa_api ask "How much does the care plan cost per month?"
PYTHONPATH=src python -m document_qa_api list --tag pricing
PYTHONPATH=src python -m document_qa_api ingest refunds ./refunds.txt --tag policy
PYTHONPATH=src python -m document_qa_api serve
```

Real output from the ask above (seeded synthetic documents):

```json
{
  "answer": "The flagship website package starts at 2800 dollars. The care plan costs 250 dollars per month and includes hosting updates and support.",
  "found": true,
  "passages": [
    {"citation": "[doc:fees#0]", "doc_id": "fees", "score": 0.4389,
     "title": "Fees (synthetic)", "text": "The flagship website package starts at..."},
    {"citation": "[doc:hosting#0]", "doc_id": "hosting", "score": 0.2038, "...": "..."}
  ]
}
```

HTTP: `GET /health`, `GET /metrics`, `GET /documents?q=&tag=&limit=&offset=`,
`POST /documents` (201 created / 200 replaced), `POST /documents/bulk`,
`GET|DELETE /documents/{id}`, `POST /ask`, `POST /seed`.
Configuration is env-only; see [.env.example](.env.example).

## Demo results (measured)

`python scripts/demo.py`, re-run for this README. It ingests 6 short synthetic
documents I wrote and asks 6 labelled questions:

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

Honest framing: 6 short documents on distinct topics with questions I wrote
to match them. Top-1 at 100 percent proves the retrieval pipeline works end
to end, not that TF-IDF would hold up on a large overlapping corpus.

33 tests, all passing locally: chunking/tokenizer/index, replace and delete
semantics, validation, bulk partial failure, SQLite persistence across
restart, filtering/pagination, and API/CLI integration.

## Design decisions and tradeoffs

- Documents in SQLite are the source of truth; the TF-IDF index is derived
  and rebuilt on startup. One durable format, no index file to corrupt.
- Re-ingesting a doc_id replaces its chunks. My first version appended,
  which silently duplicated passages; replace semantics are now tested.
- Answers stay extractive. There is no generation step, so there is nothing
  to hallucinate in. The cost is bluntness: quoted passages, not prose.
- IDF rebuilds on every ingest. Correct and simple at this scale, wasteful
  at a large one. I chose correctness over incremental-index complexity.

## Limitations

- TF-IDF is keyword matching. Synonyms and paraphrases with no shared words
  will miss; embeddings would fix that at the cost of a dependency or API.
- Plain text only: no PDF/HTML extraction, no stemming beyond stopwords.
- No auth on the HTTP API; it binds to localhost by default.
- Tag filtering in the repository is done in Python over JSON, fine at this
  scale and honest about it in the code.

## Roadmap

- Optional BM25 scoring alongside TF-IDF, compared on the same labelled set.
- Markdown-aware chunking that keeps headings with their sections.
- A larger labelled evaluation corpus so retrieval numbers mean more.

## License

MIT. See [LICENSE](LICENSE). Changes in [CHANGELOG.md](CHANGELOG.md).
