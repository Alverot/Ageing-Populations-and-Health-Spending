"""The dependency rule, checked automatically: presentation -> service -> data access.

The lower layers (domain types, repositories, services) must not know about
the web, and the controllers must not skip the service layer. Only direct
imports are checked; app/dependencies.py is the one place allowed to build
repositories for the controllers.
"""

import ast
from pathlib import Path

import pytest

APP = Path(__file__).resolve().parents[1] / "app"

LOWER_LAYER_FILES = [
    APP / "domain.py",
    *sorted((APP / "repositories").glob("*.py")),
    *sorted((APP / "services").glob("*.py")),
]
CONTROLLER_FILES = sorted((APP / "controllers").glob("*.py"))

FORBIDDEN_IN_LOWER_LAYERS = ("fastapi", "app.controllers", "app.dependencies")
FORBIDDEN_IN_CONTROLLERS = ("app.repositories",)


def imported_modules(path: Path) -> set[str]:
    """Names of the modules imported by one Python file."""
    modules = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            modules.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            modules.add(node.module)
    return modules


def _forbidden_imports(path: Path, forbidden: tuple[str, ...]) -> list[str]:
    # "fastapi" also forbids "fastapi.responses", but not "fastapisomething".
    return sorted(
        module
        for module in imported_modules(path)
        if any(module == name or module.startswith(name + ".") for name in forbidden)
    )


@pytest.mark.parametrize("path", LOWER_LAYER_FILES, ids=lambda p: str(p.relative_to(APP)))
def test_lower_layers_do_not_import_the_web_layer(path: Path) -> None:
    assert _forbidden_imports(path, FORBIDDEN_IN_LOWER_LAYERS) == []


@pytest.mark.parametrize("path", CONTROLLER_FILES, ids=lambda p: str(p.relative_to(APP)))
def test_controllers_do_not_import_repositories(path: Path) -> None:
    # Teacher's rule: presentation talks only to the service layer.
    assert _forbidden_imports(path, FORBIDDEN_IN_CONTROLLERS) == []
