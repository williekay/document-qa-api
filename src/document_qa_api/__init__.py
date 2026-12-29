"""Document Q&A: TF-IDF retrieval, extractive cited answers. No LLM."""
from .api import DocumentQA
from .errors import DocumentQAError, NotFoundError, ValidationError
from .index import Chunk, TfidfIndex, chunk_text
from .service import DocumentQAService

__all__ = ["DocumentQA", "DocumentQAService", "Chunk", "TfidfIndex",
           "chunk_text", "DocumentQAError", "ValidationError", "NotFoundError"]
__version__ = "0.2.0"
