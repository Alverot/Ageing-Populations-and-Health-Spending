"""Presentation layer: GET / renders the observations page (full stack + DB)."""

from collections.abc import Iterator
from typing import Annotated

import pytest
from fastapi import Depends
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_observation_service
from app.main import app
from app.repositories.observation_repository import ObservationRepository
from app.services.observation_service import ObservationService

pytestmark = pytest.mark.usefixtures("seeded")


@pytest.fixture
def client(client_with_db: TestClient) -> TestClient:
    return client_with_db


@pytest.fixture
def small_pages(client: TestClient) -> Iterator[None]:
    """Pages of 4 rows, so the 9 seeded rows span 3 pages."""

    def service(session: Annotated[Session, Depends(get_db)]) -> ObservationService:
        return ObservationService(ObservationRepository(session), page_size=4)

    app.dependency_overrides[get_observation_service] = service
    yield


def test_page_lists_rows_and_filter_options(client: TestClient) -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    html = response.text
    assert "9 rows · page 1 of 1" in html
    assert "<td>Romania (ROU)</td>" in html
    assert '<option value="ROU" >Romania</option>' in html
    assert '<option value="WHOSIS_000001" >Life expectancy at birth</option>' in html
    assert '<option value="Europe &amp; Central Asia" >' in html


def test_filters_narrow_rows_and_stay_selected(client: TestClient) -> None:
    html = client.get(
        "/", params={"country": "ROU", "indicator": "WHOSIS_000001", "year_from": "2015"}
    ).text

    assert "3 rows · page 1 of 1" in html
    assert '<option value="ROU" selected>Romania</option>' in html
    assert '<option value="WHOSIS_000001" selected>' in html
    assert '<option value="2015" selected>2015</option>' in html
    assert "Kenya (KEN)" not in html


def test_blank_form_fields_mean_no_filter(client: TestClient) -> None:
    params = {"country": "", "indicator": "", "region": "", "year_from": "", "year_to": ""}

    assert "9 rows · page 1 of 1" in client.get("/", params=params).text


@pytest.mark.parametrize("bad_year", ["abc", "²", "2020.5"])
def test_unparseable_years_are_ignored_not_errors(
    client: TestClient, bad_year: str
) -> None:
    response = client.get("/", params={"year_from": bad_year, "year_to": bad_year})

    assert response.status_code == 200
    assert "9 rows · page 1 of 1" in response.text


def test_no_matches_shows_empty_message(client: TestClient) -> None:
    html = client.get("/", params={"country": "XXX"}).text

    assert "0 rows · page 1 of 1" in html
    assert "No data matches these filters." in html


def test_values_are_formatted_and_missing_values_show_a_dash(client: TestClient) -> None:
    html = client.get("/", params={"country": "KEN"}).text

    assert "<td>61.40</td>" in html
    assert "<td>-</td>" in html


@pytest.mark.usefixtures("small_pages")
@pytest.mark.parametrize(
    ("page", "has_previous", "has_next"),
    [(1, False, True), (2, True, True), (3, True, False)],
)
def test_pagination_links(
    client: TestClient, page: int, has_previous: bool, has_next: bool
) -> None:
    html = client.get("/", params={"page": page}).text

    assert f"9 rows · page {page} of 3" in html
    # The four buttons are always there, so they never move; the ones that
    # cannot be used are disabled.
    assert ('class="outline">« First</a>' in html) == has_previous
    assert ('class="outline">← Previous</a>' in html) == has_previous
    assert ('class="outline">Next →</a>' in html) == has_next
    assert ('class="outline">Last »</a>' in html) == has_next
    assert ("disabled>« First</button>" in html) != has_previous
    assert ("disabled>Next →</button>" in html) != has_next
    if has_previous:
        assert 'href="http://testserver/?page=1"' in html
        assert f'href="http://testserver/?page={page - 1}"' in html
    if has_next:
        assert f'href="http://testserver/?page={page + 1}"' in html
        assert 'href="http://testserver/?page=3"' in html


@pytest.mark.usefixtures("small_pages")
def test_pagination_keeps_the_filters(client: TestClient) -> None:
    html = client.get("/", params={"region": "Europe & Central Asia"}).text

    assert "7 rows · page 1 of 2" in html
    assert "?region=Europe+%26+Central+Asia&amp;page=2" in html


def test_page_must_be_positive(client: TestClient) -> None:
    assert client.get("/", params={"page": 0}).status_code == 422


def test_sex_filter_shows_one_row_and_stays_selected(client: TestClient) -> None:
    html = client.get("/", params={"sex": "MLE", "country": "ROU"}).text

    assert "1 rows · page 1 of 1" in html
    assert html.count("<td>Romania (ROU)</td>") == 1
    assert "<td>MLE</td>" in html
    assert '<option value="MLE" selected>MLE</option>' in html


def test_unknown_sex_code_is_ignored(client: TestClient) -> None:
    response = client.get("/", params={"sex": "XYZ", "country": "ROU"})

    assert response.status_code == 200
    assert "5 rows · page 1 of 1" in response.text


def test_sort_headers_link_to_their_first_order(client: TestClient) -> None:
    html = client.get("/", params={"country": "ROU"}).text

    # Text columns start from A to Z, numbers start from the highest.
    assert 'href="http://testserver/?country=ROU&amp;sort=country&amp;order=asc"' in html
    assert 'href="http://testserver/?country=ROU&amp;sort=indicator&amp;order=asc"' in html
    assert 'href="http://testserver/?country=ROU&amp;sort=year&amp;order=desc"' in html
    assert 'href="http://testserver/?country=ROU&amp;sort=value&amp;order=desc"' in html


@pytest.mark.usefixtures("small_pages")
def test_sorted_column_flips_and_restarts_from_page_one(client: TestClient) -> None:
    html = client.get("/", params={"sort": "value", "order": "desc", "page": 2}).text

    assert "Value ▼" in html
    assert 'href="http://testserver/?sort=value&amp;order=asc"' in html
    # Paging keeps the sort order.
    assert 'href="http://testserver/?sort=value&amp;order=desc&amp;page=3"' in html


def test_sort_by_value_shows_highest_first(client: TestClient) -> None:
    html = client.get(
        "/", params={"indicator": "WHOSIS_000001", "sort": "value", "order": "desc"}
    ).text

    assert html.index("<td>82.20</td>") < html.index("<td>61.40</td>")


def test_unknown_sort_column_is_ignored(client: TestClient) -> None:
    response = client.get("/", params={"sort": "nonsense", "order": "desc"})

    assert response.status_code == 200
    assert "9 rows · page 1 of 1" in response.text
    assert "▼" not in response.text


def test_year_lists_hold_only_years_with_data_and_default_to_all(client: TestClient) -> None:
    html = client.get("/").text

    # The seed data has 2000, 2010, 2015 and 2020; no year can be typed in.
    assert 'type="number"' not in html
    assert html.count('<option value="2015" >2015</option>') == 2
    assert '<option value="2000" selected>2000</option>' in html
    assert '<option value="2020" selected>2020</option>' in html
    assert "<option value=\"1999\"" not in html


def test_reversed_years_are_swapped(client: TestClient) -> None:
    html = client.get("/", params={"country": "ROU", "year_from": "2020", "year_to": "2011"}).text

    assert "4 rows · page 1 of 1" in html
