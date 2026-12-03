import ast
from collections.abc import Callable
from pathlib import Path

SRC = Path(__file__).parents[2] / "src"


def imports_of(path: Path) -> set[str]:
    modules: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.Import):
            modules |= {alias.name for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            modules.add(node.module)
            modules |= {f"{node.module}.{alias.name}" for alias in node.names}
    return modules


def importing(files: list[Path], wanted: Callable[[str], bool]) -> set[str]:
    """Return each import in the files whose module the predicate accepts."""
    return {
        f"{path.relative_to(SRC)} -> {module}"
        for path in files
        for module in imports_of(path)
        if wanted(module)
    }


def layer(*names: str) -> Callable[[str], bool]:
    """Accept the app's modules named like one of the layers, such as service or router."""
    return lambda module: (
        module.startswith("src.") and module.rsplit(".", 1)[-1] in names
    )
