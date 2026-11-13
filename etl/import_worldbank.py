"""Import the country list and the World Bank indicators.

Run this before etl.import_who and etl.import_owid: they take the list of
valid countries from the country table that this script fills.

    python -m etl.import_worldbank
"""

import logging

from sqlalchemy.orm import Session

from app.database import engine
from etl.import_runner import (
    IMPORT_ERRORS,
    import_indicators,
    report_and_exit_on_failure,
    setup_logging,
    source_name,
)
from etl.load import upsert_countries
from etl.raw_files import RAW_DIR
from etl.step_result import StepResult
from etl.transform_worldbank import (
    transform_worldbank_country_file,
    transform_worldbank_indicator_file,
)

logger = logging.getLogger(__name__)

SOURCE_KEY = "world_bank"
COUNTRIES_FILE = RAW_DIR / "worldbank" / "countries.json"


def _import_countries(session: Session) -> tuple[StepResult, set[str]]:
    """Load the country table; return the result and the ISO3 codes loaded."""
    name = source_name(SOURCE_KEY)
    if not COUNTRIES_FILE.exists():
        message = f"missing {COUNTRIES_FILE.name}; run python -m etl.extract first"
        return StepResult.failed(name, "countries", message), set()

    try:
        countries = transform_worldbank_country_file(COUNTRIES_FILE)
        upsert_countries(session, countries)
        session.commit()
    except IMPORT_ERRORS as error:
        session.rollback()
        logger.exception("countries: import failed")
        return StepResult.from_error(name, "countries", error), set()

    return StepResult.ok(name, "countries", f"upserted={len(countries)}"), set(countries["iso3"])


def import_all() -> list[StepResult]:
    with Session(engine) as session:
        countries_result, valid_iso3 = _import_countries(session)
        if not valid_iso3:
            return [countries_result]
        return [countries_result] + import_indicators(
            session, SOURCE_KEY, transform_worldbank_indicator_file, valid_iso3
        )


if __name__ == "__main__":
    setup_logging()
    report_and_exit_on_failure(import_all())
