# Lab 3 – Results

## Task 3.1 – Screenshots

I started the application with `uvicorn app.main:app --port 8000` and took three screenshots.

**Filter combination 1 – Romania, current health expenditure (% of GDP), newest year first.** 24 rows, one per year from 2000 to 2023.

![Romania, health expenditure as % of GDP](img/lab3_filter_romania.png)

**Filter combination 2 – Europe & Central Asia, population ages 65 and above, year 2024, highest value first.** 58 rows on 2 pages. Monaco is first and is flagged as an outlier.

![Europe & Central Asia, population 65+ in 2024](img/lab3_filter_ageing_europe.png)

**Action result – Transform & load.** The button sends `POST /actions/load`. The page shows one line per source and indicator, with how many rows were read, rejected, inserted and updated. Everything was already in the database, so `inserted=0` and the rows were updated instead of duplicated.

![Transform & load result page](img/lab3_action_load.png)

### The chain of calls for the Romania screenshot

The request:

```
GET http://127.0.0.1:8000/?country=ROU&indicator=GHED_CHEGDP_SHA2011&sort=year&order=desc
```

1. **Controller – `show_observations()` in `app/controllers/observation_controller.py`.** FastAPI first runs its dependencies:
   - `observation_criteria()` turns the query string into `ObservationCriteria(country_iso3="ROU", indicator_code="GHED_CHEGDP_SHA2011")`. The other filters are not in the URL, so they stay `None`.
   - `observation_sort()` turns `sort=year&order=desc` into `ObservationSort(field=SortField.YEAR, descending=True)`.
   - `get_observation_service()` in `app/dependencies.py` opens a database session and builds `ObservationService(ObservationRepository(session))`.
2. **Service – `ObservationService.get_page(criteria, 1, sort)` in `app/services/observation_service.py`.** It works out the page: 50 rows per page, so page 1 starts at offset 0. It asks the repository for the rows and for the total.
3. **Repository – `ObservationRepository.find(criteria, limit=50, offset=0, sort=sort)` and `ObservationRepository.count(criteria)` in `app/repositories/observation_repository.py`.** Both build the same query with `_matching_observations()`, which joins `observation`, `country` and `indicator` and adds the conditions from `_conditions()`: `country.iso3 = 'ROU'` and `indicator.code = 'GHED_CHEGDP_SHA2011'`. `find()` sorts with `_order_by()` (year, newest first) and returns 24 `ObservationListItem` rows. `count()` returns 24.
4. **Back up.** The service returns an `ObservationPage` (24 rows, page 1 of 1). The controller also calls `ObservationService.get_filter_options()` to fill the drop-down lists, which reads the countries, indicators, regions and years through the repository. The controller then renders `observations.html` with the page, the criteria and the options.

## Task 3.2 – The region filter through every layer

The region filter goes down through the layers and back up again. Each layer does only its own part.

**1. The form field in `app/templates/observations.html` (presentation, view).** The filter form uses `method="get"`, so the chosen region becomes part of the URL:

```html
<select name="region" aria-label="Region">
    <option value="">All regions</option>
    {% for region in options.regions %}
    <option value="{{ region }}" {% if region == criteria.region %}selected{% endif %}>{{ region }}</option>
    {% endfor %}
</select>
```

Choosing "Sub-Saharan Africa" and clicking Apply filters sends `GET /?region=Sub-Saharan+Africa`. "All regions" sends `region=` (an empty string).

**2. `observation_criteria()` in `app/controllers/observation_controller.py` (presentation, controller).** FastAPI reads `region` from the query string and passes it to this dependency. `blank_to_none()` turns the empty string from "All regions" into `None`, so an untouched field means "do not filter":

```python
region=blank_to_none(region),
```

The controller only parses the input. It does not know what a region means or how it is stored.

**3. `ObservationCriteria.region` in `app/domain.py` (shared domain type).** The value travels down as a field of a frozen dataclass, not as an HTTP request. The service passes the criteria to the repository unchanged, so the service and the repository never see FastAPI:

```python
region: str | None = None
```

**4. The condition in `_conditions()` in `app/repositories/observation_repository.py` (data access).** The repository adds one `WHERE` condition when the region is set. The query already joins `observation` with `country`, so it can filter on the country's region. SQLAlchemy sends the value as a parameter, which protects against SQL injection:

```python
if criteria.region is not None:
    conditions.append(Country.region == criteria.region)
```

The same conditions are used by `find()` (one page of rows) and `count()` (the total), so the row count and the pages always agree.

**5. The drop-down list filled from `FilterOptions.regions`.** The choices are not hard-coded in the template. `list_regions()` in the repository reads the distinct, non-empty regions from the `country` table, sorted by name. `ObservationService.get_filter_options()` puts them into `FilterOptions.regions`, and the controller passes them to the template as `options`. The controller also passes the current `criteria` back, so the template can mark the chosen region as `selected` and the form keeps the choice after the page reloads.

**Checking that the filter is kept on the next page.** `http://127.0.0.1:8000/?region=Sub-Saharan+Africa` shows "14087 rows · page 1 of 282". The Next link is built by `page_url()` in the controller with `request.url.include_query_params(page=2)`. It keeps the filters already in the URL and only changes the page:

```
http://127.0.0.1:8000/?region=Sub-Saharan+Africa&page=2
```

Page 2 still shows "14087 rows · page 2 of 282", and "Sub-Saharan Africa" is still selected in the drop-down. The filter stays because it lives in the URL, not on the server.

## Task 3.4 – The dependency rule, checked automatically

`tests/test_architecture.py` reads every file of a layer with `ast` and lists the modules it imports. It has two tests:

1. **The lab's rule:** `app/domain.py`, `app/repositories/` and `app/services/` must not import `fastapi`, `app.controllers` or `app.dependencies`. The lower layers must not know about the web.
2. **The teacher's rule:** files in `app/controllers/` must not import `app.repositories`. The controllers talk only to the service layer. The only place that builds a repository for them is `app/dependencies.py`.

Only direct imports are checked. A controller imports `app.dependencies`, and that file imports the repository. This is allowed, because wiring the layers is the job of `app/dependencies.py`.

With the code as it is, all 11 cases pass (one per file):

```
$ python -m pytest tests/test_architecture.py
11 passed in 0.02s
```

### The test fails when a forbidden import is added on purpose

To check that the test really works, I added two forbidden imports for a moment:

- in `app/services/observation_service.py`: `from fastapi import HTTPException` (a service that knows about HTTP);
- in `app/controllers/observation_controller.py`: `from app.repositories.observation_repository import ObservationRepository` (a controller that skips the service).

Both tests failed and named the file and the import:

```
$ python -m pytest tests/test_architecture.py
...
E       AssertionError: assert ['fastapi'] == []
E         Left contains one more item: 'fastapi'
tests/test_architecture.py:49: AssertionError
...
E       AssertionError: assert ['app.reposit...n_repository'] == []
E         Left contains one more item: 'app.repositories.observation_repository'
tests/test_architecture.py:55: AssertionError
=========================== short test summary info ============================
FAILED tests/test_architecture.py::test_lower_layers_do_not_import_the_web_layer[services/observation_service.py]
FAILED tests/test_architecture.py::test_controllers_do_not_import_repositories[controllers/observation_controller.py]
2 failed, 9 passed in 0.04s
```

After I removed the two imports, the whole test suite passed again (`68 passed`).
