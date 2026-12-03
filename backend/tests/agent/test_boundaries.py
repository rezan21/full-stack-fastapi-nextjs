from tests.utils.imports import SRC, importing, layer

AGENT = sorted((SRC / "agent").rglob("*.py"))


def in_chat(module: str) -> bool:
    return module == "src.chat" or module.startswith("src.chat.")


def test_the_agent_does_not_depend_on_the_chat() -> None:
    assert importing(AGENT, in_chat) == set()


def test_the_agent_does_not_depend_on_any_router() -> None:
    assert importing(AGENT, layer("router")) == set()
