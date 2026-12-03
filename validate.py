"""Validate generated task packages against the pinned Click checkout."""

import argparse
import json
import platform
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from baseline import REPO_URL, clone_repo_at_commit
from validators.schema_validator import validate_schema
from validators.test_validator import validate_behavior


def validate_task_package(task_dir: Path, repo_source: str = REPO_URL, *, upstream: bool = False) -> dict:
    task_dir = task_dir.resolve()
    result = {
        "task": task_dir.name, "passed": False,
        "runtime": {"python": platform.python_version(), "platform": sys.platform},
    }
    try:
        config, harbor_version = validate_schema(task_dir)
        commit = config["metadata"]["baseline_commit"]
        result.update(commit=commit, schema_version=config["schema_version"], harbor_version=harbor_version)
        with TemporaryDirectory(prefix="click-task-") as directory:
            temp = Path(directory)
            workspace = clone_repo_at_commit(repo_source, commit, temp / "click")
            results = validate_behavior(
                task_dir, workspace, temp, config["verifier"]["timeout_sec"], upstream,
                submission=config["metadata"].get("package_mode") == "container",
            )
        result["checks"] = results
        result["passed"] = all(check["expected_outcome_observed"] for check in results.values())
        result["baseline_reward"] = 0 if all(
            results[name]["expected_outcome_observed"]
            for name in ("baseline_feature", "baseline_regression")
        ) else None
        result["solution_reward"] = 1 if all(
            results[name]["expected_outcome_observed"]
            for name in ("solution_feature", "solution_regression")
        ) else None
    except (OSError, ValueError, TypeError, AttributeError, SyntaxError, ImportError, subprocess.SubprocessError) as error:
        detail = getattr(error, "stderr", None)
        result["error"] = detail.strip() if isinstance(detail, str) and detail.strip() else str(error)
    return result


def write_report(path: Path, reports: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(reports, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def print_report(report: dict) -> None:
    status = "PASS" if report["passed"] else "FAIL"
    if report["passed"]:
        detected = report["checks"]["baseline_feature"]["failed"]
        print(f"PASS {report['task']} | {detected} checks detected the missing feature | solution verified", flush=True)
    else:
        print(f"{status} {report['task']}", flush=True)
    if "error" in report:
        print(report["error"], file=sys.stderr)
    for name, check in report.get("checks", {}).items():
        if not check["expected_outcome_observed"]:
            print(f"  {name}:\n{check['log']}", file=sys.stderr)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tasks", nargs="+", type=Path, help="Task package or directory containing packages")
    parser.add_argument("--repo-source", default=REPO_URL, help="Git URL or local Click clone")
    parser.add_argument("--upstream", action="store_true", help="Also run Click’s upstream suite before and after")
    parser.add_argument("--report", type=Path, default=Path("validation-report.json"))
    args = parser.parse_args()
    tasks = []
    for path in args.tasks:
        if (path / "task.toml").is_file():
            tasks.append(path)
        elif path.is_dir():
            packages = sorted(config.parent for config in path.glob("task-*/task.toml"))
            if not packages:
                parser.error(f"No task packages in {path}")
            tasks.extend(packages)
        else:
            parser.error(f"Task path does not exist: {path}")
    reports = []
    for task in tasks:
        report = validate_task_package(task, args.repo_source, upstream=args.upstream)
        print_report(report)
        reports.append(report)
    write_report(args.report, reports)
    return int(not all(report["passed"] for report in reports))


if __name__ == "__main__":
    sys.exit(main())
