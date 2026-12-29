# API and CLI reference

Base URL locally: `http://127.0.0.1:8090`. All responses JSON.

| Method | Path | Description |
|---|---|---|
| GET | `/health` | status, document/chunk/vocabulary counts |
| GET | `/metrics` | index stats plus ask count, hits, hit rate |
| GET | `/documents?limit=&offset=&q=&tag=` | list, paginated and filtered |
| POST | `/documents` | ingest `{doc_id, text, title?, tags?}`; 201 created, 200 replaced |
| POST | `/documents/bulk` | ingest a list; per-item errors reported, valid ones kept |
| GET | `/documents/{id}` | full document |
| DELETE | `/documents/{id}` | delete document and its chunks |
| POST | `/ask` | `{question, top_k?, min_score?}` cited passages or explicit no-match |
| POST | `/seed` | ingest the synthetic demo documents |

Validation failures return 400 `{"error", "code"}`; unknown documents/routes 404.

CLI: `python -m document_qa_api seed|ingest|ask|list|show|delete|stats|serve`.
With no subcommand, `python -m document_qa_api` serves on the configured port.
