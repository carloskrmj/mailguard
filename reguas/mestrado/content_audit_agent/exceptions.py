class AuditAgentError(Exception):
    """Base class for all agent exceptions."""


class InputValidationError(AuditAgentError):
    """Input payload is invalid or incomplete."""


class ScrapingError(AuditAgentError):
    """Web scraping failed after retries."""


class DocumentParsingError(AuditAgentError):
    """Document parsing failed."""


class EmbeddingError(AuditAgentError):
    """Embedding generation failed."""


class LLMError(AuditAgentError):
    """LLM request or response validation failed."""


class PipelineExecutionError(AuditAgentError):
    """Unexpected pipeline execution error."""
