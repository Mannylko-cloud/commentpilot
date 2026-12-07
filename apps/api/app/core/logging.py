"""Logging setup with redaction of secrets.

Redaction happens in the formatter, not in a filter: uvicorn's access formatter
needs ``record.args`` intact, so mutating records would break request logs.
Uvicorn's own formatters are subclassed rather than replaced, so fields such as
``client_addr`` and ``status_code`` keep working.
"""

from __future__ import annotations

import logging
import re

from uvicorn.logging import AccessFormatter as UvicornAccessFormatter
from uvicorn.logging import DefaultFormatter as UvicornDefaultFormatter

REDACTION_PATTERNS = [
    re.compile(r"(access_token=)[^\s&\"']+", re.IGNORECASE),
    re.compile(
        r'("(?:access_token|app_secret|client_secret|api_key|password)"\s*:\s*")[^"]+',
        re.IGNORECASE,
    ),
    re.compile(r"(Bearer\s+)[A-Za-z0-9\-._~+/=]+", re.IGNORECASE),
    re.compile(r"([?&]code=)[^\s&\"']+", re.IGNORECASE),
]

REDACTED = r"\1***"

DEFAULT_FORMAT = "%(asctime)s %(levelname)s %(name)s %(message)s"
ACCESS_FORMAT = '%(levelprefix)s %(client_addr)s - "%(request_line)s" %(status_code)s'
ERROR_FORMAT = "%(levelprefix)s %(message)s"


def redact(text: str) -> str:
    for pattern in REDACTION_PATTERNS:
        text = pattern.sub(REDACTED, text)
    return text


class RedactionFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        return redact(super().format(record))


class RedactingAccessFormatter(UvicornAccessFormatter):
    def formatMessage(self, record: logging.LogRecord) -> str:
        return redact(super().formatMessage(record))


class RedactingDefaultFormatter(UvicornDefaultFormatter):
    def formatMessage(self, record: logging.LogRecord) -> str:
        return redact(super().formatMessage(record))


def configure_logging(level: str = "INFO") -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(RedactionFormatter(DEFAULT_FORMAT))

    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(level)

    # Uvicorn installs its handlers before importing the app. Re-format them in
    # place so secrets in URLs never reach stdout, without losing their fields.
    for existing in logging.getLogger("uvicorn.access").handlers:
        existing.setFormatter(RedactingAccessFormatter(ACCESS_FORMAT))
    for name in ("uvicorn", "uvicorn.error"):
        for existing in logging.getLogger(name).handlers:
            existing.setFormatter(RedactingDefaultFormatter(ERROR_FORMAT))
