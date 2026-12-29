"""Typed errors mapped to HTTP statuses in the API layer."""


class DocumentQAError(Exception):
    status = 500
    code = "document_qa_error"


class ValidationError(DocumentQAError):
    status = 400
    code = "validation_error"


class NotFoundError(DocumentQAError):
    status = 404
    code = "not_found"


class ConfigError(DocumentQAError):
    status = 500
    code = "config_error"
