#!/usr/bin/env python3
"""CIRCUIT background worker entry point (Module A — Background Workers).

Independent worker process that processes durable jobs from Redis-backed
queues with PostgreSQL as the source of truth.

Usage::

    python worker.py --worker-id worker-1 --queue default --queue ingestion --concurrency 2

Environment variables are read from ``backend/.env`` (or the shell). Redis and
PostgreSQL must be reachable. This process must NOT run schema migrations;
migrations are applied by a separate deployment step (see Module D).
"""

from __future__ import annotations

import logging
import sys

from app.core.worker import register_default_handlers, run_worker

# Register job handlers before starting the worker loop.
register_default_handlers()

logger = logging.getLogger("circuit.worker.entry")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    run_worker(
        worker_id="circuit-worker-1",
        queues=["default", "ingestion"],
        concurrency=2,
    )


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(0)
