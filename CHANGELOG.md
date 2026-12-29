# Changelog

## 0.2.0
- Layered architecture: domain index, service, SQLite document repository,
  HTTP API, CLI subcommands.
- Persistence: documents survive restart; index rebuilds from SQLite.
- Re-ingesting a doc_id now replaces chunks instead of duplicating them.
- Bulk ingest with per-item errors, list filtering/pagination, get/delete,
  min_score on ask, health/metrics endpoints, synthetic seed command.
- Env config, typed errors, structured JSON logging.
- Dockerfile, docker-compose, Makefile, `.env.example`, docs.
- Tests expanded from 12 to 33.

## 0.1.0
- TF-IDF chunk index, extractive cited answers, health/documents/ask API, demo.
