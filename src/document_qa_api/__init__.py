"""Document Q&A: TF-IDF retrieval, extractive cited answers. No LLM."""
from .api import DocumentQA
from .index import Chunk, TfidfIndex, chunk_text
__all__ = ["DocumentQA","Chunk","TfidfIndex","chunk_text"]
