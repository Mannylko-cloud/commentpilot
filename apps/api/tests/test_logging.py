from __future__ import annotations

import logging

from app.core.logging import RedactionFormatter, redact


def test_redact_query_and_json_secrets() -> None:
    assert "SECRETVALUE" not in redact("GET /cb?access_token=SECRETVALUE&x=1")
    assert "SECRETVALUE" not in redact('{"access_token": "SECRETVALUE"}')
    assert "SECRETVALUE" not in redact("Authorization: Bearer SECRETVALUE")
    assert "SECRETVALUE" not in redact("/callback?code=SECRETVALUE")


def test_formatter_keeps_uvicorn_access_fields() -> None:
    formatter = RedactionFormatter("%(message)s")
    record = logging.LogRecord(
        name="uvicorn.access",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg='%s - "%s %s" %s',
        args=("127.0.0.1", "GET", "/cb?access_token=SECRETVALUE", "200"),
        exc_info=None,
    )
    output = formatter.format(record)
    assert "200" in output
    assert "SECRETVALUE" not in output
