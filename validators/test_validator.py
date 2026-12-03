"""Measure feature and regression outcomes against fresh Click source."""

import os
import subprocess
import sys
from pathlib import Path
from xml.etree import ElementTree

from baseline import run_git


def _run_tests(command: list[str], workspace: Path, xml: Path, env: dict, timeout: float) -> dict:
    result = subprocess.run(
        command, cwd=workspace, env=env, timeout=timeout, capture_output=True,
        text=True, encoding="utf-8", errors="replace",
    )
    cases = list(ElementTree.parse(xml).iter("testcase")) if xml.is_file() else []
    failures = sum(case.find("failure") is not None for case in cases)
    errors = sum(case.find("error") is not None for case in cases)
    skipped = sum(case.find("skipped") is not None for case in cases)
    return {
        "exit_code": result.returncode, "passed": len(cases) - failures - errors - skipped,
        "failed": failures, "errors": errors, "skipped": skipped,
        "log": (result.stdout + result.stderr).strip().replace(str(workspace), "<checkout>")[-6000:],
    }


def click_test_environment(workspace: Path, metadata: Path, timeout: float) -> dict:
    env = os.environ.copy()
    for key in ("PYTEST_ADDOPTS", "PYTEST_PLUGINS"):
        env.pop(key, None)
    env["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"

    # Use the project's build backend to provide real distribution metadata (e.g. --version).
    metadata.mkdir()
    subprocess.run(
        [sys.executable, "-B", "-c", "import sys; from flit_core.buildapi import "
         "prepare_metadata_for_build_wheel; prepare_metadata_for_build_wheel(sys.argv[1])", str(metadata)],
        cwd=workspace, check=True, timeout=timeout, capture_output=True,
        text=True, encoding="utf-8", errors="replace",
    )
    paths = [str(workspace / "src"), str(metadata)]
    if env.get("PYTHONPATH"):
        paths.append(env["PYTHONPATH"])
    env["PYTHONPATH"] = os.pathsep.join(paths)
    return env


def validate_behavior(task_dir: Path, workspace: Path, log_dir: Path, timeout: float, upstream: bool,
                      *, submission: bool = False) -> dict:
    env = click_test_environment(workspace, log_dir / "metadata", timeout)
    results = {}
    for state in ("baseline", "solution"):
        if state == "solution":
            subprocess.run(
                [sys.executable, "-B", str(task_dir / "solution/implementation.py"), str(workspace)],
                cwd=workspace, check=True, timeout=timeout, capture_output=True,
                text=True, encoding="utf-8", errors="replace",
            )
            if not run_git(["diff", "--name-only", "HEAD"], workspace):
                raise ValueError("Reference solution did not change the Click checkout")

        suites = ["feature", "regression"]
        if upstream:
            suites.append("upstream")
        for suite in suites:
            name = f"{state}_{suite}"
            xml = log_dir / f"{name}.xml"
            if suite == "upstream":
                command = [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider",
                           "--junitxml", str(xml), "tests"]
            else:
                command = [sys.executable, "-B", str(task_dir / "tests/verify.py"), str(workspace),
                           "--suite", suite, "--junitxml", str(xml)]
            outcome = _run_tests(command, workspace, xml, env, timeout)
            is_baseline_feature = name == "baseline_feature"
            expected_code = 1 if is_baseline_feature else 0
            expected_count = outcome["failed" if is_baseline_feature else "passed"]
            passed = outcome["exit_code"] == expected_code and expected_count > 0 and outcome["errors"] == 0
            results[name] = {
                "status": "PASS" if passed else "FAIL",
                "expected_outcome": "feature absent" if is_baseline_feature else "tests pass",
                "expected_outcome_observed": passed,
                **outcome,
            }
        if submission:
            reward = log_dir / f"{state}-reward.txt"
            command = [sys.executable, "-B", str(task_dir / "tests/verify.py"), str(workspace), "--reward", str(reward)]
            if state == "baseline":
                command.append("--check-baseline")
            result = subprocess.run(command, cwd=workspace, env=env, timeout=timeout, capture_output=True,
                                    text=True, encoding="utf-8", errors="replace")
            score = float(reward.read_text(encoding="utf-8")) if reward.is_file() else None
            expected = int(state == "solution")
            passed = result.returncode == 0 and score == expected
            results[f"{state}_grading"] = {
                "status": "PASS" if passed else "FAIL", "expected_outcome_observed": passed,
                "expected_reward": expected, "reward": score, "exit_code": result.returncode,
                "log": (result.stdout + result.stderr).strip().replace(str(workspace), "<checkout>")[-6000:],
            }
    return results
