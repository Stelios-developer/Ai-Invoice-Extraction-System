"""Seed the database with the sample invoices CSV.

Usage:
    python -m app.db.seed
"""
from __future__ import annotations

from pathlib import Path

from app.core.logging import configure_logging, get_logger
from app.db.database import SessionLocal
from app.db.init_db import init_db
from app.services import invoice_service
from app.services.invoice_extractor import get_extractor_for

logger = get_logger(__name__)

CSV_PATH = Path(__file__).resolve().parents[2] / "sample_data" / "sample_invoices.csv"


def seed() -> None:
    configure_logging()
    init_db()
    if not CSV_PATH.exists():
        raise FileNotFoundError(f"Sample CSV missing: {CSV_PATH}")

    extractor = get_extractor_for(CSV_PATH.name)
    result = extractor.extract(CSV_PATH)

    db = SessionLocal()
    try:
        outcome = invoice_service.import_csv_extraction(
            db, result, source_filename=CSV_PATH.name,
        )
        logger.info(
            "Seed complete: %s created, %s skipped (duplicates), errors=%s",
            outcome.created_invoices, outcome.skipped_duplicates, len(outcome.errors),
        )
        for err in outcome.errors:
            logger.warning("seed error: %s", err)
    finally:
        db.close()


if __name__ == "__main__":
    seed()
