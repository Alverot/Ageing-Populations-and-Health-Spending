"""Import the Our World in Data indicators listed in etl/config.py.

Needs the country table: run python -m etl.import_worldbank first.

    python -m etl.import_owid
"""

from etl.import_runner import import_for_loaded_countries, report_and_exit_on_failure, setup_logging
from etl.step_result import StepResult
from etl.transform_owid import transform_owid_chart_file

SOURCE_KEY = "owid"


def import_all() -> list[StepResult]:
    return import_for_loaded_countries(SOURCE_KEY, transform_owid_chart_file)


if __name__ == "__main__":
    setup_logging()
    report_and_exit_on_failure(import_all())
