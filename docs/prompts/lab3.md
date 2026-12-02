# Lab 3 – Prompts

The prompts sent to an AI assistant to generate or change code for Lab 3, in the order they were used. Each prompt is a short summary of what I asked.

## Prompt 1 – import scripts return results
- Tool and model: Claude Code, Claude Opus 5.5
- Date: 2026-11-13
- Prompt: Start the lab with the first step, the import scripts.
- Result: the assistant asked where the list of indicators should live (answered in Prompt 2), then renamed `etl/import_common.py` to `etl/import_runner.py`, added `etl/step_result.py` (`StepResult`, `StepStatus`), and changed `etl/import_worldbank.py`, `etl/import_who.py` and `etl/import_owid.py` so each has an `import_all()` that returns one `StepResult` per item, and `report_and_exit_on_failure()` prints them on the command line. Updated the file name in `README.md`. Commit "Lab 3: Import scripts return results through import_all()".
- Your changes: Nothing changed here. I read through the new `import_all()` to understand how each script now reports its results.

## Prompt 2 – keep the indicators in etl/config.py
- Tool and model: Claude Code, Claude Opus 5.5
- Date: 2026-11-13
- Prompt: Keep the list of indicators in etl/config.py.
- Result: the import scripts only name their source (`SOURCE_KEY`) and read their indicators from `etl/config.py`, instead of each script listing its own indicators like the lab's reference code. Same commit as Prompt 1.
- Your changes: This was my call. I wanted all the indicators in one place, so adding a new one later means changing only one file.

## Prompt 3 – domain types and observation repository
- Tool and model: Claude Code, Claude Opus 5.5
- Date: 2026-11-13
- Prompt: Commit the first step and continue with the domain types and the repository.
- Result: the assistant committed step 1, then wrote `app/domain.py` (`ObservationCriteria`, `ObservationListItem`, `Option`, `FilterOptions`) and `app/repositories/observation_repository.py` (`find()`, `count()`, `list_countries()`, `list_indicators()`, `list_regions()`, with the stable sort order), following the lab. The repository turns the sex text stored in the database into the `Sex` enum. Commit "Lab 3: Domain types and observation repository".
- Your changes: I didn't change anything. I went through the repository to see how the filters turn into SQL queries.

## Prompt 4 – observation and ETL services
- Tool and model: Claude Code, Claude Opus 5.5
- Date: 2026-11-13
- Prompt: Commit and continue with the service layer.
- Result: the assistant committed step 2, then wrote `app/services/observation_service.py` (`ObservationService`, `ObservationPage` with the paging rules, `get_filter_options()`) and `app/services/etl_service.py` (`EtlService` with `extract_all()` and `transform_and_load_all()`; the extract jobs are built from `etl/config.py`, so Extract downloads exactly what Transform & load reads). `_DOWNLOADERS` in `etl/extract.py` was renamed to `DOWNLOADERS` because the service now uses it (README updated). Commit "Lab 3: Observation and ETL services".
- Your changes: No changes from me. I checked that Extract and Transform & load work with the same list of files.

## Prompt 5 – controllers, templates and wiring
- Tool and model: Claude Code, Claude Opus 5.5
- Date: 2026-11-13
- Prompt: Commit and continue with the controllers and the templates.
- Result: the assistant committed step 3 and asked two questions first (answered in Prompt 6). Then it wrote `app/controllers/` (`observation_controller.py`, `etl_controller.py`, `form_fields.py`, `templating.py`), `app/templates/` (`base.html`, `observations.html`, `action_result.html`), `app/dependencies.py` and `app/main.py`. `app/services/etl_service.py` re-exports `StepResult`, so the controllers only import from the service layer. Commit "Lab 3: Controllers, templates and dependency wiring".
- Your changes: No code changes. I made sure the controllers only talk to the services.

## Prompt 6 – outlier column and page title
- Tool and model: Claude Code, Claude Opus 5.5
- Date: 2026-11-13
- Prompt: Show the outliers in their own column and use the project topic as the page title.
- Result: an "Outlier" column in the table, with `is_outlier` added to `ObservationListItem` and to the repository query; the page title is "Ageing Populations and Health Spending" with the heading "Observations". Same commit as Prompt 5.
- Your changes: I picked both: a separate Outlier column, and my project topic as the page title.

## Prompt 7 – tests for the repository, service and controller layers
- Tool and model: Claude Code, Claude Opus 5.5
- Date: 2026-11-18
- Prompt: Commit the web layer and continue with the tests as suggested.
- Result: the assistant committed step 4, then added `tests/conftest.py` (temporary `test_<random>` schema, rollback after every test, seed data of 4 countries, 2 indicators and 9 observations, and a safety net so no test reaches the real database or the real ETL) and five test files: `test_observation_service.py`, `test_observation_repository.py`, `test_observation_controller.py`, `test_etl_service.py`, `test_etl_controller.py`. They follow the lab's reference tests, changed for this project: `is_outlier` in the list items, this project's indicator list in `etl/config.py`, and no per-region country list (this project does not have one). `httpx` was replaced by `httpx2` in `requirements.txt`, as the lab asks. 51 tests pass. Commit "Lab 3: Tests for the repository, service and controller layers".
- Your changes: I didn't change the tests. I read the plan first and agreed with it before they were written.

## Prompt 8 – sex filter through all layers
- Tool and model: Claude Code, Claude Opus 5.5
- Date: 2026-11-18
- Prompt: Commit and add the sex filter, keeping the codes BTSX, MLE and FMLE.
- Result: the assistant committed the tests, then added the sex filter (Task 3.3): `sex: Sex | None` in `ObservationCriteria`, a condition in `_conditions()`, a `sex` parameter in `observation_criteria()` that ignores unknown codes through the new `to_enum_or_none()` in `app/controllers/form_fields.py`, `sexes` in `FilterOptions` (filled by the service from the `Sex` enum, not from the database) and a drop-down in `observations.html` that shows the codes BTSX, MLE and FMLE. One test per layer: the service passes the sex filter to the repository, the repository returns only rows of that sex, and the page with `sex=MLE&country=ROU` shows exactly one row (an unknown code is ignored). 57 tests pass. Commit "Lab 3: Sex filter through all layers".
- Your changes: I decided to keep BTSX, MLE and FMLE, because those are the codes the WHO data already uses.

## Prompt 9 – architecture tests
- Tool and model: Claude Code, Claude Opus 5.5
- Date: 2026-11-18
- Prompt: Commit and add both architecture tests, the lab's rule and the teacher's rule.
- Result: the assistant committed the sex filter, then added `tests/test_architecture.py` (Task 3.4) with the lab's `imported_modules()` helper and two tests: the domain types, repositories and services must not import `fastapi`, `app.controllers` or `app.dependencies` (the lab's rule), and the controllers must not import `app.repositories` (the teacher's rule). It added two forbidden imports on purpose, ran the test to show both failing, removed them again, and wrote the output into the new `docs/lab3_results.md`. 68 tests pass. Commit "Lab 3: Architecture test for the dependency rule".
- Your changes: The second test was my idea. I wanted an automatic check that the controllers never use the repositories directly.

## Prompt 10 – page bar and sortable columns
- Tool and model: Claude Code, Claude Opus 5.5
- Date: 2026-11-18
- Prompt: Fix the page buttons that move between pages, and make the columns sortable (for example by highest GDP).
- Result: the assistant asked three questions first (answered in Prompt 11), then made the changes described there.
- Your changes: I found both problems myself while clicking through the site.

## Prompt 11 – how the page bar and sorting work
- Tool and model: Claude Code, Claude Opus 5.5
- Date: 2026-11-18
- Prompt: Use a fixed page bar with First and Last, a smart first click, and sorting only on the useful columns.
- Result: the page bar always shows « First, ← Previous, "page X of Y", Next → and Last », and the buttons that cannot be used are greyed out, so nothing moves between pages (`observations.html`, a small style block in `base.html`). The Country, Indicator, Year and Value headers sort the table. The first click on Year or Value shows the highest values first (for example the highest GDP per capita), the first click on Country or Indicator goes from A to Z, and a second click flips the order; an arrow shows the current order. Through the layers: `SortField` and `ObservationSort` in `app/domain.py`; `observation_sort()` in the controller reads `?sort=` and `?order=` (an unknown column is ignored) and builds the header links; the service passes the order to the repository; the repository sorts by the chosen column with missing values last, then by the stable order, so paging still has no gaps or repeats. Paging links keep the sort order, and a new sort starts from page 1. Tests for each layer; 80 tests pass. Commit "Lab 3: Fixed page bar and sortable columns".
- Your changes: I chose how the page bar and the sorting should behave.

## Prompt 12 – year lists instead of number boxes
- Tool and model: Claude Code, Claude Opus 5.5
- Date: 2026-11-18
- Prompt: Use drop-downs for the years, with the full range (2000 to 2024) selected by default.
- Result: before this, I said the From/To year boxes allow years like -5 or 10 that have no data and asked for ideas; the assistant suggested drop-downs filled from the database (option 1), number boxes with min/max, lists that depend on the other filters, or a slider, and swapping reversed years. Now the two year boxes are drop-downs with only the years that have data: `list_years()` in the repository, `years` in `FilterOptions`, filled by the service. Without a year filter, the first year (2000) and the last year (2024) are selected. `observation_criteria()` swaps the years when From is after To. The Apply button was lined up with the new labelled lists (`base.html`). Tests for each layer; 83 tests pass. Commit "Lab 3: Year filters list only the years with data".
- Your changes: I noticed the year boxes accepted years like -5, and having the full range selected by default was my idea.

## Prompt 13 – smaller, calmer look
- Tool and model: Claude Code, Claude Opus 5.5
- Date: 2026-12-02
- Prompt: Keep the layout, but make the site less zoomed in and give it more professional colours.
- Result: only the CSS in `app/templates/base.html` changed. The text no longer grows with the screen width (Pico went up to 131%), the form fields, buttons and table rows are more compact, the bright blue became a muted navy, and the table sits in a bordered box with a tinted header row. A git tag `before-restyle` marks the version before the change. The action result page also got a small gap between the table and the "Back to observations" button.
- Your changes: I wanted it to look more like a real data site, so I asked for a smaller, calmer design and kept the layout as it was.

## Prompt 14 – dark mode button
- Tool and model: Claude Code, Claude Opus 5.5
- Date: 2026-12-02
- Prompt: Add a button in a corner of the page to switch to dark mode.
- Result: a "Dark mode / Light mode" button in the top right corner of every page (`base.html`). It switches Pico's `data-theme` and the browser remembers the choice in `localStorage`. The page opens in light mode by default. The dark theme has its own colours for the navy, the background and the table box.
- Your changes: Dark mode was my idea, and I used it to take the screenshots.
