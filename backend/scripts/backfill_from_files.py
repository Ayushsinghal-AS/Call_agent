"""One-off backfill: replay every historical raw webhook JSON file already
sitting on disk (the "* july calls - raw webhooks" folders and
webhook_payloads/) through the same parser/ingestion path the live webhook
uses, so the new Postgres database starts populated with real history
instead of empty.

Usage:
    python -m scripts.backfill_from_files [folder1 folder2 ...]

With no arguments, auto-discovers every folder in the project root whose
name contains "raw webhooks", plus webhook_payloads/ if present.
"""

import asyncio
import json
import sys
from pathlib import Path

from app.core.database import AsyncSessionLocal
from app.core.logging import configure_logging, get_logger
from app.services.database_service import ingest_webhook_event

configure_logging()
logger = get_logger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"


def discover_webhook_folders() -> list[Path]:
    folders = [p for p in DATA_DIR.iterdir() if p.is_dir() and "raw webhooks" in p.name.lower()]
    legacy = DATA_DIR / "webhook_payloads"
    if legacy.is_dir():
        folders.append(legacy)
    return sorted(folders)


def load_payload(filepath: Path) -> dict | None:
    try:
        with open(filepath, encoding="utf-8") as f:
            payload = json.load(f)
    except (OSError, json.JSONDecodeError) as exc:
        logger.error("Skipping %s: could not parse JSON (%s)", filepath.name, exc)
        return None

    # Some payloads arrive wrapped in a list
    if isinstance(payload, list):
        payload = payload[0] if payload else None
    return payload if isinstance(payload, dict) else None


async def backfill(folders: list[Path]) -> None:
    total = 0
    succeeded = 0
    failed = 0

    async with AsyncSessionLocal() as session:
        for folder in folders:
            json_files = sorted(folder.glob("*.json"))
            logger.info("Processing %d file(s) in %s", len(json_files), folder.name)

            for filepath in json_files:
                total += 1
                payload = load_payload(filepath)
                if payload is None:
                    failed += 1
                    continue

                try:
                    await ingest_webhook_event(session, payload)
                    succeeded += 1
                except Exception:
                    await session.rollback()
                    failed += 1
                    logger.exception("Failed to ingest %s", filepath.name)

    logger.info("Backfill complete: %d total, %d succeeded, %d failed", total, succeeded, failed)


def main() -> None:
    args = sys.argv[1:]
    folders = [Path(a) for a in args] if args else discover_webhook_folders()

    if not folders:
        logger.error("No webhook folders found or specified. Nothing to do.")
        sys.exit(1)

    logger.info("Backfilling from: %s", ", ".join(f.name for f in folders))
    asyncio.run(backfill(folders))


if __name__ == "__main__":
    main()
