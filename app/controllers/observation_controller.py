"""Controller for the observations page: reads the filter form, renders HTML.

It only presents: it parses the input, calls the service and returns a template.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import HTMLResponse

from app.controllers.form_fields import blank_to_none, to_enum_or_none, to_int_or_none
from app.controllers.templating import templates
from app.dependencies import get_observation_service
from app.domain import ObservationCriteria, ObservationSort, SortField
from app.models import Sex
from app.services.observation_service import ObservationService

router = APIRouter()

# The first click on these columns shows the highest values first (for
# example the highest GDP); the other columns start from A to Z.
_DESCENDING_FIRST = {SortField.YEAR, SortField.VALUE}


def observation_criteria(
    country: str | None = None,
    indicator: str | None = None,
    region: str | None = None,
    year_from: str | None = None,
    year_to: str | None = None,
    sex: str | None = None,
) -> ObservationCriteria:
    """The filter form's query parameters; blank or invalid ones are ignored."""
    first_year, last_year = to_int_or_none(year_from), to_int_or_none(year_to)
    # "From 2020 to 2010" is read as 2010 to 2020 instead of an empty table.
    if first_year is not None and last_year is not None and first_year > last_year:
        first_year, last_year = last_year, first_year
    return ObservationCriteria(
        country_iso3=blank_to_none(country),
        indicator_code=blank_to_none(indicator),
        region=blank_to_none(region),
        year_from=first_year,
        year_to=last_year,
        sex=to_enum_or_none(sex, Sex),
    )


def observation_sort(sort: str | None = None, order: str | None = None) -> ObservationSort:
    """The column header that was clicked; an unknown column is ignored."""
    field = to_enum_or_none(sort, SortField)
    if field is None:
        return ObservationSort()
    return ObservationSort(field=field, descending=order == "desc")


@router.get("/", response_class=HTMLResponse)
def show_observations(
    request: Request,
    criteria: Annotated[ObservationCriteria, Depends(observation_criteria)],
    sort: Annotated[ObservationSort, Depends(observation_sort)],
    service: Annotated[ObservationService, Depends(get_observation_service)],
    page: Annotated[int, Query(ge=1)] = 1,
) -> HTMLResponse:
    observations = service.get_page(criteria, page, sort)
    last = observations.total_pages

    def page_url(number: int) -> str:
        # Keeps the current filters and sort order in the link.
        return str(request.url.include_query_params(page=number))

    def sort_url(field: SortField) -> str:
        # A second click on the same column flips the order. A new order
        # starts again from page 1.
        if field == sort.field:
            descending = not sort.descending
        else:
            descending = field in _DESCENDING_FIRST
        url = request.url.remove_query_params("page")
        return str(url.include_query_params(sort=field, order="desc" if descending else "asc"))

    return templates.TemplateResponse(
        request,
        "observations.html",
        {
            "observations": observations,
            "criteria": criteria,
            "sort": sort,
            "sort_url": sort_url,
            "options": service.get_filter_options(),
            "first_url": page_url(1) if observations.has_previous else None,
            "previous_url": page_url(page - 1) if observations.has_previous else None,
            "next_url": page_url(page + 1) if observations.has_next else None,
            "last_url": page_url(last) if observations.has_next else None,
        },
    )
