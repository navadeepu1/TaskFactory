"""Validate the task layout and, when installed, use Harbor's task models."""

import re
import json
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:
    import tomli as tomllib


REQUIRED_FILES = (
    "task.toml", "instruction.md", "environment/setup.py", "solution/solve.sh",
    "solution/implementation.py", "solution/reference.patch", "tests/test.sh",
    "tests/verify.py", "tests/pytest.ini", "tests/test_feature.py", "tests/test_regression.py",
)


def validate_schema(task_dir: Path) -> tuple[dict, str | None]:
    for relative in REQUIRED_FILES:
        path = task_dir / relative
        if not path.is_file() or path.stat().st_size == 0:
            raise ValueError(f"Missing or empty package file: {relative}")
        if path.suffix == ".py":
            compile(path.read_bytes(), str(path), "exec")
        if path.suffix == ".sh" and b"\r" in path.read_bytes():
            raise ValueError(f"Shell script must use LF line endings: {relative}")

    config = tomllib.loads((task_dir / "task.toml").read_text(encoding="utf-8"))
    if config.get("schema_version") != "1.4":
        raise ValueError("Expected task schema version 1.4")
    package = config.get("task", {})
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*/[a-z0-9-]+", package.get("name", "")):
        raise ValueError("Expected a namespaced task name")
    authors = package.get("authors")
    if not authors or any(not isinstance(author, dict) or not author.get("name") for author in authors):
        raise ValueError("Expected at least one author table with a name")
    commit = config.get("metadata", {}).get("baseline_commit", "")
    if not re.fullmatch(r"[a-f0-9]{40}", commit):
        raise ValueError("Expected a full Git commit SHA")
    metadata = config.get("metadata", {})
    if metadata.get("package_mode") == "container":
        if metadata.get("base_commit") != commit or metadata.get("license") != "BSD-3-Clause":
            raise ValueError("Expected Click licensing and matching container base commit metadata")
        recipe = (task_dir / "environment/Dockerfile").read_text(encoding="utf-8")
        if commit not in recipe or config.get("environment", {}).get("workdir") != "/workspace":
            raise ValueError("Expected a pinned environment recipe and /workspace working directory")
        for manifest in ("fail_to_pass.json", "pass_to_pass.json"):
            ids = json.loads((task_dir / "tests" / manifest).read_text(encoding="utf-8"))
            if not isinstance(ids, list) or not ids or any(
                not isinstance(item, str) or not re.fullmatch(r"(?:tests/)?test_[A-Za-z0-9_]+\.py::test_[A-Za-z0-9_]+", item)
                for item in ids
            ):
                raise ValueError(f"Invalid pytest test IDs in {manifest}")
    for relative in ("instruction.md", "environment/setup.py", "solution/implementation.py"):
        if commit not in (task_dir / relative).read_text(encoding="utf-8"):
            raise ValueError(f"The baseline commit is missing from {relative}")
    timeout = config.get("verifier", {}).get("timeout_sec")
    if not isinstance(timeout, (int, float)) or not 0 < timeout <= 120:
        raise ValueError("Expected a verifier timeout between 0 and 120 seconds")

    try:
        harbor_version = version("harbor")
    except PackageNotFoundError:
        return config, None
    if not re.fullmatch(r"0\.25\.\d+", harbor_version):
        raise ValueError(f"Harbor 0.25.x is required for official schema validation, found {harbor_version}")
    from harbor.models.task.config import TaskConfig
    from harbor.models.task.paths import TaskPaths

    TaskConfig.model_validate(config)
    paths = TaskPaths(task_dir)
    if paths.discovered_solve_path is None or paths.discovered_test_path is None:
        raise ValueError("Harbor could not discover the solution or verifier entry point")
    return config, harbor_version
