"""Service layer for the two ETL actions: Extract, and Transform & Load.

It runs a list of jobs and turns each outcome into a StepResult. Only the
expected errors become a failed result; any other exception is a bug and is
not hidden. The service knows nothing about HTTP, so the same jobs run from
the command line (python -m etl.extract, python -m etl.import_who, ...).
"""

import logging
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from functools import partial
from pathlib import Path

import requests

from etl import import_owid, import_who, import_worldbank
from etl.config import INDICATORS, SOURCES
from etl.extract import DOWNLOADERS
from etl.extract_who import WhoApiError
from etl.extract_worldbank import WorldBankApiError, download_worldbank_countries
from etl.import_runner import IMPORT_ERRORS
from etl.step_result import StepResult

# Re-exported so the controllers only import from the service layer.
__all__ = ["EtlService", "ExtractJob", "ImportJob", "StepResult"]

logger = logging.getLogger(__name__)

# Failures expected from a download. Anything else is a bug and stops at once
# instead of becoming a "failed" row.
EXTRACT_ERRORS = (
    requests.RequestException,
    WhoApiError,
    WorldBankApiError,
    OSError,
    ValueError,
)


@dataclass(frozen=True)
class ExtractJob:
    source: str
    item: str
    download: Callable[[], tuple[Path, str]]
    """Saves one raw file and returns (path, source URL)."""


@dataclass(frozen=True)
class ImportJob:
    source: str
    run: Callable[[], list[StepResult]]


def _default_extract_jobs() -> tuple[ExtractJob, ...]:
    # Built from the same indicator list in etl/config.py that the import
    # scripts read, so Extract downloads exactly what Transform & Load reads.
    countries = ExtractJob(
        SOURCES["world_bank"]["name"], "countries", download_worldbank_countries
    )
    indicators = (
        ExtractJob(
            SOURCES[indicator["source"]]["name"],
            indicator["code"],
            partial(DOWNLOADERS[indicator["source"]], indicator["code"]),
        )
        for indicator in INDICATORS
    )
    return (countries, *indicators)


# World Bank goes first: it loads the countries the other sources refer to.
DEFAULT_IMPORT_JOBS = (
    ImportJob(SOURCES[import_worldbank.SOURCE_KEY]["name"], import_worldbank.import_all),
    ImportJob(SOURCES[import_who.SOURCE_KEY]["name"], import_who.import_all),
    ImportJob(SOURCES[import_owid.SOURCE_KEY]["name"], import_owid.import_all),
)


class EtlService:
    def __init__(
        self,
        extract_jobs: Sequence[ExtractJob] | None = None,
        import_jobs: Sequence[ImportJob] = DEFAULT_IMPORT_JOBS,
    ) -> None:
        self._extract_jobs = (
            _default_extract_jobs() if extract_jobs is None else tuple(extract_jobs)
        )
        self._import_jobs = tuple(import_jobs)

    def extract_all(self) -> list[StepResult]:
        """Download every source into data/raw/; one result per file."""
        return [_run_extract(job) for job in self._extract_jobs]

    def transform_and_load_all(self) -> list[StepResult]:
        """Transform, clean and load the raw files of every source."""
        return [result for job in self._import_jobs for result in _run_import(job)]


def _run_extract(job: ExtractJob) -> StepResult:
    try:
        path, _ = job.download()
    except EXTRACT_ERRORS as error:
        logger.exception("%s %s: extract failed", job.source, job.item)
        return StepResult.from_error(job.source, job.item, error)

    size = path.stat().st_size
    return StepResult.ok(job.source, job.item, f"{path.name} ({size:,} bytes)")


def _run_import(job: ImportJob) -> list[StepResult]:
    # Failures of one indicator already come back as results; this catches a
    # failure of the whole source, for example an unreachable database.
    try:
        return job.run()
    except IMPORT_ERRORS as error:
        logger.exception("%s: import failed", job.source)
        return [StepResult.from_error(job.source, "import", error)]
