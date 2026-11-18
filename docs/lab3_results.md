# Lab 3 – Results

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
