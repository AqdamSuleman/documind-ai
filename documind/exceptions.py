"""Application errors that callers can handle without a traceback."""


class DocuMindError(Exception):
    """Base exception for expected application failures."""


class ConfigurationError(DocuMindError):
    """Settings could not be read or validated."""
