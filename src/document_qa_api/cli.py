"""CLI: seed | ingest | ask | list | show | delete | stats | serve."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .api import serve
from .config import Config
from .errors import DocumentQAError
from .service import DocumentQAService, dumps


def build_parser():
    parser = argparse.ArgumentParser(prog="document-qa-api",
                                     description="Extractive document Q&A (TF-IDF)")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("seed", help="ingest the synthetic demo documents")
    ingest = sub.add_parser("ingest", help="ingest a text file")
    ingest.add_argument("doc_id")
    ingest.add_argument("file")
    ingest.add_argument("--title", default="")
    ingest.add_argument("--tag", action="append", default=[])
    ask = sub.add_parser("ask", help="ask a question")
    ask.add_argument("question")
    ask.add_argument("--top-k", type=int, default=3)
    ask.add_argument("--min-score", type=float, default=0.0)
    listing = sub.add_parser("list", help="list documents")
    listing.add_argument("--limit", type=int, default=50)
    listing.add_argument("--offset", type=int, default=0)
    listing.add_argument("--q")
    listing.add_argument("--tag")
    show = sub.add_parser("show", help="show one document")
    show.add_argument("doc_id")
    delete = sub.add_parser("delete", help="delete one document")
    delete.add_argument("doc_id")
    sub.add_parser("stats", help="index and ask metrics")
    serve_cmd = sub.add_parser("serve", help="run the HTTP API")
    serve_cmd.add_argument("--host")
    serve_cmd.add_argument("--port", type=int)
    return parser


def main(argv=None, service=None):
    args = build_parser().parse_args(argv)
    config = Config.from_env()
    if args.command == "serve":  # pragma: no cover
        serve(args.host or config.host, args.port or config.port,
              service=service)
        return 0
    owned = service is None
    service = service or DocumentQAService.from_config(config)
    try:
        if args.command == "seed":
            print(dumps(service.seed()))
        elif args.command == "ingest":
            text = Path(args.file).read_text(encoding="utf-8")
            print(dumps(service.ingest(args.doc_id, text, args.title, args.tag)))
        elif args.command == "ask":
            print(dumps(service.ask(args.question, args.top_k, args.min_score)))
        elif args.command == "list":
            print(dumps(service.list_documents(args.limit, args.offset,
                                               args.q, args.tag)))
        elif args.command == "show":
            print(dumps(service.get_document(args.doc_id)))
        elif args.command == "delete":
            print(dumps(service.delete_document(args.doc_id)))
        elif args.command == "stats":
            print(dumps(service.metrics()))
    except (DocumentQAError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    finally:
        if owned:
            service.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
