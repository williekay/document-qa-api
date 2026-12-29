# Architecture

| Layer | Module | Responsibility |
|---|---|---|
| API | `api.py` | HTTP routes, query parsing, error mapping; `DocumentQA` facade |
| CLI | `cli.py` | seed, ingest, ask, list, show, delete, stats, serve |
| Service | `service.py` | validation, bulk ingest, ask metrics, index lifecycle |
| Domain | `index.py`, `seed.py` | chunking, tokenizer, TF-IDF index; synthetic seed docs |
| Storage | `storage.py` | SQLite document repository (upsert, filter, paginate) |
| Cross-cutting | `config.py`, `errors.py`, `logging_conf.py` | env config, typed errors, JSON logs |

Decisions:

- Documents are the source of truth in SQLite; the TF-IDF index is derived
  and rebuilt from storage on startup. That keeps exactly one durable format.
- Re-ingesting a doc_id replaces its chunks. The first version appended,
  which silently duplicated passages; replace semantics are now tested.
- Answers stay extractive. The service returns quoted passages with
  citations and an explicit no-match answer; there is no generation step to
  hallucinate in.
- IDF rebuilds on every ingest. Correct and simple at this scale; the
  tradeoff is documented in the README limitations.
