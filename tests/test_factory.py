import subprocess
import sys
from zipfile import ZipFile

import pytest

from baseline import BASELINE
from generate_tasks import generate_task_package, load_catalog, zip_task
from validators.schema_validator import REQUIRED_FILES, validate_schema


def test_generate_and_archive_version_task(tmp_path):
    feature = load_catalog()["features"][0]
    package = generate_task_package(feature, 'Example "Team"', tmp_path)
    config, _ = validate_schema(package)
    assert config["task"]["authors"] == [{"name": 'Example "Team"'}]
    assert config["metadata"]["baseline_commit"] == BASELINE

    first = tmp_path / "first.zip"
    second = tmp_path / "second.zip"
    zip_task(package, first)
    zip_task(package, second)
    assert first.read_bytes() == second.read_bytes()
    with ZipFile(first) as archive:
        assert set(archive.namelist()) == {f"{package.name}/{name}" for name in REQUIRED_FILES}
        assert archive.testzip() is None


def test_missing_verifier_script_fails_package_check(tmp_path):
    feature = load_catalog()["features"][0]
    package = generate_task_package(feature, "Example Team", tmp_path)
    (package / "tests/test.sh").unlink()

    with pytest.raises(ValueError, match=r"tests/test\.sh"):
        validate_schema(package)


@pytest.mark.parametrize(
    ("feature_source", "regression_passes", "expected_exit"),
    [
        ("def test_feature():\n    assert False\n", True, 0),
        ("def test_feature():\n    assert True\n", True, 1),
        ("def test_feature():\n    assert False\n", False, 1),
        ("raise RuntimeError('broken feature test module')\n", True, 1),
    ],
)
def test_baseline_command_status(tmp_path, feature_source, regression_passes, expected_exit):
    package = generate_task_package(load_catalog()["features"][0], "Example Team", tmp_path)
    workspace = tmp_path / "checkout"
    source = workspace / "src/click"
    source.mkdir(parents=True)
    (source / "__init__.py").touch()
    (package / "tests/test_feature.py").write_text(feature_source, encoding="utf-8")
    (package / "tests/test_regression.py").write_text(
        f"def test_regression():\n    assert {regression_passes!r}\n", encoding="utf-8"
    )

    reward = tmp_path / "reward.txt"
    result = subprocess.run(
        [sys.executable, str(package / "tests/verify.py"), str(workspace), "--check-baseline", "--reward", str(reward)],
        capture_output=True, text=True, check=False, timeout=30,
    )
    assert result.returncode == expected_exit, result.stdout + result.stderr
    if expected_exit == 0:
        assert "Baseline verified" in result.stdout
        assert reward.read_text(encoding="utf-8") == "0\n"
    else:
        assert "Baseline check failed" in result.stderr
        assert not reward.exists()
