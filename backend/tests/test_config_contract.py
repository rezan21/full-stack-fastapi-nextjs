import re
from pathlib import Path

import yaml
from pydantic.fields import FieldInfo
from pydantic_settings import BaseSettings

import src.main  # noqa: F401

ROOT = Path(__file__).parents[2]
COMPOSE_FILES = sorted((ROOT / "infra").glob("docker-compose*.yml"))
BASE_COMPOSE_FILE = ROOT / "infra" / "docker-compose.yml"
EXAMPLE_FILE = ROOT / "backend" / ".env.example"
FIXED_IN_THE_STACK = {"API_V1_STR", "FASTAPI_ENV"}


def settings_fields() -> dict[str, FieldInfo]:
    return {
        name: field
        for settings_class in BaseSettings.__subclasses__()
        if settings_class.__module__.startswith("src.")
        for name, field in settings_class.model_fields.items()
    }


def passed_to_the_backend() -> set[str]:
    compose = yaml.safe_load(BASE_COMPOSE_FILE.read_text())
    return set(compose["x-backend"]["environment"])


def example_lines() -> dict[str, tuple[bool, str]]:
    lines = re.findall(r"^(# )?([A-Z_0-9]+)=(.*)$", EXAMPLE_FILE.read_text(), re.M)
    return {name: (bool(comment), value) for comment, name, value in lines}


def test_compose_passes_every_setting_to_the_backend() -> None:
    assert passed_to_the_backend() == set(settings_fields()) - FIXED_IN_THE_STACK


def test_the_example_lists_every_variable_passed_to_the_backend() -> None:
    assert passed_to_the_backend() - set(example_lines()) == set()


def test_the_example_names_only_variables_that_are_read() -> None:
    interpolated = {
        name
        for path in COMPOSE_FILES
        for name in re.findall(r"\$\{(\w+)", path.read_text())
    }

    assert set(example_lines()) - set(settings_fields()) - interpolated == set()


def test_an_example_value_repeats_a_code_default_only_when_commented() -> None:
    fields = settings_fields()
    misplaced = {
        name
        for name, (commented, value) in example_lines().items()
        if name in fields
        and value
        and not fields[name].is_required()
        and fields[name].default is not None
        and (value == str(fields[name].default)) != commented
    }

    assert misplaced == set()
