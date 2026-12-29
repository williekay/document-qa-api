import sys

from .api import serve
from .cli import main
from .config import Config

if __name__ == "__main__":
    if len(sys.argv) > 1:
        raise SystemExit(main())
    cfg = Config.from_env()
    serve(cfg.host, cfg.port)
