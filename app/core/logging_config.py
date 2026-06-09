"""
app/core/logging_config.py
──────────────────────────
Centralised logging setup.

Why structured / JSON logging?
• Log aggregation tools (Datadog, ELK, Loki) parse JSON natively.
• Every log entry carries consistent fields: timestamp, level, logger,
  message, and any extra context — making filtering / alerting easy.
• In development we fall back to human-readable coloured text.

Call `setup_logging()` once at application startup (in main.py).
After that, every module simply does:

    import logging
    logger = logging.getLogger(__name__)
    logger.info("Document uploaded", extra={"doc_id": "abc123"})
"""

from __future__ import annotations

import logging
import logging.config
import sys
from pathlib import Path
from typing import Any, Dict


class JsonFormatter(logging.Formatter):
    """
    Emit log records as single-line JSON objects.

    Output example:
        {"time": "2024-01-15T10:30:00Z", "level": "INFO",
         "logger": "app.services.document", "message": "Document uploaded",
         "doc_id": "abc-123"}
    """

    def format(self, record: logging.LogRecord) -> str:  # noqa: A003
        import json
        from datetime import datetime, timezone

        log_entry: Dict[str, Any] = {
            "time": datetime.fromtimestamp(
                record.created, tz=timezone.utc
            ).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        # Attach any extra= fields the caller provided
        reserved = {
            "name", "msg", "args", "levelname", "levelno", "pathname",
            "filename", "module", "exc_info", "exc_text", "stack_info",
            "lineno", "funcName", "created", "msecs", "relativeCreated",
            "thread", "threadName", "processName", "process", "message",
            "taskName",
        }
        for key, value in record.__dict__.items():
            if key not in reserved:
                log_entry[key] = value

        # Attach exception info if present
        if record.exc_info:
            log_entry["exception"] = self.formatException(record.exc_info)

        return json.dumps(log_entry, default=str)


def setup_logging(
    level: str = "INFO",
    fmt: str = "json",
    log_file: Path | None = None,
) -> None:
    """
    Configure the root logger and all handlers.

    Args:
        level:    Logging level string ("DEBUG", "INFO", …).
        fmt:      "json" for structured output, "text" for human-readable.
        log_file: Optional path to a rotating file handler destination.
    """
    # Ensure log directory exists
    if log_file:
        log_file = Path(log_file)
        log_file.parent.mkdir(parents=True, exist_ok=True)

    # ── Formatters ────────────────────────────────────────────────────────
    text_formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
    )
    json_formatter = JsonFormatter()

    chosen_formatter = json_formatter if fmt == "json" else text_formatter

    # ── Handlers ──────────────────────────────────────────────────────────
    handlers: list[logging.Handler] = []

    # Console (stdout)
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(chosen_formatter)
    handlers.append(console_handler)

    # Rotating file (optional)
    if log_file:
        from logging.handlers import RotatingFileHandler

        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=10 * 1024 * 1024,  # 10 MB per file
            backupCount=5,
            encoding="utf-8",
        )
        file_handler.setFormatter(json_formatter)  # Always JSON in files
        handlers.append(file_handler)

    # ── Root logger ───────────────────────────────────────────────────────
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        handlers=handlers,
        force=True,  # Override any previously set handlers
    )

    # ── Suppress noisy third-party loggers ───────────────────────────────
    for noisy_logger in (
        "uvicorn.access",        # Per-request HTTP logs (too verbose)
        "sqlalchemy.engine",     # SQL echo handled by DATABASE_ECHO
        "httpx",
        "httpcore",
        "multipart",
    ):
        logging.getLogger(noisy_logger).setLevel(logging.WARNING)

    logging.getLogger(__name__).info(
        "Logging initialised",
        extra={"level": level, "format": fmt, "log_file": str(log_file)},
    )
