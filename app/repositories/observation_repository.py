"""Data access layer: the only place in the web application that queries observations.

The repository receives its session, returns domain types and never commits:
the transaction belongs to the caller.
"""

from sqlalchemy import ColumnElement, Select, func, select
from sqlalchemy.orm import Session

from app.domain import (
    ObservationCriteria,
    ObservationListItem,
    ObservationSort,
    Option,
    SortField,
)
from app.models import Country, Indicator, Observation, Sex

# Country and year alone have ties (several indicators and sexes per
# country-year). With LIMIT and OFFSET, PostgreSQL may order ties differently
# in each query, so rows could repeat or disappear between pages. Ending with
# the primary key makes the order total.
_STABLE_ORDER = (
    Country.name,
    Observation.year.desc(),
    Indicator.code,
    Observation.sex,
    Observation.observation_id,
)

# The column behind each sortable field of the list.
_SORT_COLUMNS = {
    SortField.COUNTRY: Country.name,
    SortField.INDICATOR: Indicator.name,
    SortField.YEAR: Observation.year,
    SortField.VALUE: Observation.value,
}


class ObservationRepository:
    """Reads observations and the lookup values used to filter them."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def find(
        self,
        criteria: ObservationCriteria,
        *,
        limit: int,
        offset: int,
        sort: ObservationSort = ObservationSort(),
    ) -> list[ObservationListItem]:
        query = (
            _matching_observations(criteria)
            .order_by(*_order_by(sort))
            .limit(limit)
            .offset(offset)
        )
        # The column stores the sex as text; the domain type uses the enum.
        return [
            ObservationListItem(**{**row, "sex": Sex(row["sex"])})
            for row in self._session.execute(query).mappings()
        ]

    def count(self, criteria: ObservationCriteria) -> int:
        query = select(func.count()).select_from(_matching_observations(criteria).subquery())
        return self._session.scalar(query) or 0

    def list_countries(self) -> tuple[Option, ...]:
        query = select(Country.iso3, Country.name).order_by(Country.name)
        return tuple(Option(value=iso3, label=name) for iso3, name in self._session.execute(query))

    def list_indicators(self) -> tuple[Option, ...]:
        query = select(Indicator.code, Indicator.name).order_by(Indicator.name)
        return tuple(Option(value=code, label=name) for code, name in self._session.execute(query))

    def list_regions(self) -> tuple[str, ...]:
        query = (
            select(Country.region)
            .where(Country.region.is_not(None))
            .distinct()
            .order_by(Country.region)
        )
        return tuple(self._session.scalars(query))

    def list_years(self) -> tuple[int, ...]:
        """The years that have data, oldest first."""
        query = select(Observation.year).distinct().order_by(Observation.year)
        return tuple(self._session.scalars(query))


def _matching_observations(criteria: ObservationCriteria) -> Select:
    """Observations joined with their country and indicator, filtered.

    The columns are labelled with the field names of ObservationListItem, so
    ObservationListItem(**row) works.
    """
    return (
        select(
            Country.name.label("country_name"),
            Country.iso3.label("country_iso3"),
            Country.region,
            Indicator.code.label("indicator_code"),
            Indicator.name.label("indicator_name"),
            Indicator.unit,
            Observation.year,
            Observation.sex,
            Observation.value,
            Observation.is_outlier,
        )
        .join(Country, Observation.country_iso3 == Country.iso3)
        .join(Indicator, Observation.indicator_id == Indicator.indicator_id)
        .where(*_conditions(criteria))
    )


def _order_by(sort: ObservationSort) -> tuple[ColumnElement, ...]:
    """The chosen column first, then the stable order to break the ties, so
    paging stays without gaps or repeats. Missing values always come last."""
    if sort.field is None:
        return _STABLE_ORDER
    column = _SORT_COLUMNS[sort.field]
    direction = column.desc() if sort.descending else column.asc()
    return (direction.nulls_last(), *_STABLE_ORDER)


def _conditions(criteria: ObservationCriteria) -> list[ColumnElement[bool]]:
    """One condition per filter that is set. SQLAlchemy sends the values as
    parameters, which prevents SQL injection."""
    conditions: list[ColumnElement[bool]] = []
    if criteria.country_iso3 is not None:
        conditions.append(Country.iso3 == criteria.country_iso3)
    if criteria.indicator_code is not None:
        conditions.append(Indicator.code == criteria.indicator_code)
    if criteria.region is not None:
        conditions.append(Country.region == criteria.region)
    if criteria.year_from is not None:
        conditions.append(Observation.year >= criteria.year_from)
    if criteria.year_to is not None:
        conditions.append(Observation.year <= criteria.year_to)
    if criteria.sex is not None:
        conditions.append(Observation.sex == criteria.sex)
    return conditions
