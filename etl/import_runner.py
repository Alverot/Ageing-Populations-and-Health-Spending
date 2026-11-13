"""The Transform & Load loop shared by etl/import_worldbank.py, import_who.py
and import_owid.py.

For every indicator of one source in etl/config.py: read the raw file saved by
the extractor, transform, clean, upsert and write one import_log row. Each
indicator gives one StepResult, so the command line and the web application
can show the same outcome.
"""

import logging
from collections.abc import Callable, Iterable
from pathlib import Path

import pandas as pd
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database import engine
from app.models import Country
from etl.clean import clean_observations
from etl.config import INDICATORS, SOURCES, YEAR_FROM, YEAR_TO
from etl.load import get_or_create_indicator, get_or_create_source, log_import, upsert_observations
from etl.raw_files import RAW_DIR, read_source_url
from etl.step_result import StepResult, StepStatus

logger = logging.getLogger(__name__)

# Expected failures: bad data, a missing or unreadable file, a database error.
# They become a failed StepResult. Anything else is a bug and stops at once.
IMPORT_ERRORS = (ValueError, OSError, SQLAlchemyError)

TransformFile = Callable[[Path, str], pd.DataFrame]

# Where each extractor saves an indicator (see etl/extract_*.py).
_RAW_FILES: dict[str, Callable[[str], Path]] = {
    "who": lambda code: RAW_DIR / "who" / f"{code}_{YEAR_FROM}-{YEAR_TO}.json",
    "world_bank": lambda code: RAW_DIR / "worldbank" / f"{code}_{YEAR_FROM}-{YEAR_TO}.json",
    "owid": lambda slug: RAW_DIR / "owid" / f"{slug}_full.csv",
}


def setup_logging() -> None:
    logging.basicConfig(level=logging.INFO, format="  %(message)s")


def source_name(source_key: str) -> str:
    return SOURCES[source_key]["name"]


def import_for_loaded_countries(source_key: str, transform: TransformFile) -> list[StepResult]:
    """Import a source whose observations refer to countries already in the database.

    The country table is filled by etl.import_worldbank; the countries in it
    decide which rows are kept.
    """
    with Session(engine) as session:
        valid_iso3 = set(session.scalars(select(Country.iso3)))
        if not valid_iso3:
            return [
                StepResult.failed(
                    source_name(source_key),
                    "countries",
                    "the country table is empty; run python -m etl.import_worldbank first",
                )
            ]
        return import_indicators(session, source_key, transform, valid_iso3)


def import_indicators(
    session: Session,
    source_key: str,
    transform: TransformFile,
    valid_iso3: set[str],
) -> list[StepResult]:
    """Import every indicator of ``source_key``, one transaction per indicator."""
    source = SOURCES[source_key]
    source_id = get_or_create_source(session, source["name"], source["url"])
    session.commit()

    return [
        _import_indicator(session, source_key, source_id, indicator, transform, valid_iso3)
        for indicator in INDICATORS
        if indicator["source"] == source_key
    ]


def _import_indicator(
    session: Session,
    source_key: str,
    source_id: int,
    indicator: dict[str, str],
    transform: TransformFile,
    valid_iso3: set[str],
) -> StepResult:
    name = source_name(source_key)
    code = indicator["code"]
    path = _RAW_FILES[source_key](code)
    if not path.exists():
        return StepResult.skipped(name, code, f"missing {path.name}; run python -m etl.extract")

    try:
        raw = transform(path, code)
        cleaned = clean_observations(raw, valid_iso3)
        rejected = len(raw) - len(cleaned)
        indicator_id = get_or_create_indicator(
            session, code, indicator["name"], indicator["unit"], source_id
        )
        counts = upsert_observations(session, cleaned, indicator_id)
        log_import(session, name, code, read_source_url(path), counts, rejected)
        session.commit()
    except IMPORT_ERRORS as error:
        session.rollback()
        logger.exception("%s: import failed", code)
        return StepResult.from_error(name, code, error)

    return StepResult.ok(
        name,
        code,
        f"raw={len(raw)} rejected={rejected} inserted={counts.inserted} updated={counts.updated}",
    )


def report_and_exit_on_failure(results: Iterable[StepResult]) -> None:
    """Command-line output of the import scripts; exit with an error if any failed."""
    failed = []
    for result in results:
        print(f"{result.item:<24} {result.status:<7} {result.message}")
        if result.status is StepStatus.FAILED:
            failed.append(result.item)
    if failed:
        raise SystemExit(f"FAILED: {', '.join(failed)}")
