from pathlib import Path

from tests.utils.imports import SRC, importing, layer

DOMAIN_FILES = sorted(
    path for path in SRC.glob("*/*.py") if path.parent.name != "scripts"
)


def named(*names: str) -> list[Path]:
    return [path for path in DOMAIN_FILES if path.stem in names]


def test_only_the_app_imports_a_router() -> None:
    assert importing(DOMAIN_FILES, layer("router")) == set()


def test_a_service_does_not_import_a_dependency_or_a_router() -> None:
    assert importing(named("service"), layer("dependencies", "router")) == set()


def test_models_and_schemas_do_not_import_services_dependencies_or_routers() -> None:
    files = named("models", "schemas")

    assert importing(files, layer("service", "dependencies", "router")) == set()
