"""Measure whether submission tests reject deliberately incorrect solutions."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from baseline import REPO_URL, clone_repo_at_commit
from validators.schema_validator import validate_schema
from validators.test_validator import click_test_environment

MUTATIONS = (
    ("speed-unit", "speed / 1.852", "speed / 2", 0.0, "Use an incorrect conversion factor"),
    ("ls-sort", 'reverse=sort == "reverse"', "reverse=False", 0.5, "Ignore the requested reverse order"),
)


def run_mutations(tasks: Path, repo_source: str) -> list[dict]:
    reports = []
    for suffix, before, after, expected, description in MUTATIONS:
        matches = list(tasks.glob(f"task-*-{suffix}"))
        if len(matches) != 1:
            raise ValueError(f"Expected one submission package for the {suffix} mutation")
        task = matches[0].resolve()
        config, _ = validate_schema(task)
        with TemporaryDirectory(prefix="click-mutation-") as directory:
            temp = Path(directory)
            checkout = clone_repo_at_commit(repo_source, config["metadata"]["base_commit"], temp / "click")
            env = click_test_environment(checkout, temp / "metadata", 120)
            subprocess.run(
                [sys.executable, str(task / "solution/implementation.py"), str(checkout)],
                cwd=checkout, check=True, timeout=120,
            )
            files = [path for path in (checkout / "examples").glob("*/*.py")
                     if before in path.read_text(encoding="utf-8")]
            if len(files) != 1:
                raise ValueError(f"Mutation target is ambiguous for {task.name}")
            file = files[0]
            text = file.read_text(encoding="utf-8")
            if text.count(before) != 1:
                raise ValueError(f"Mutation anchor must occur once in {file.name}")
            file.write_text(text.replace(before, after), encoding="utf-8", newline="\n")
            reward = temp / "reward.txt"
            result = subprocess.run(
                [sys.executable, str(task / "tests/verify.py"), str(checkout), "--reward", str(reward)],
                cwd=checkout, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120,
            )
            score = float(reward.read_text(encoding="utf-8")) if reward.is_file() else None
            reports.append({
                "task": task.name, "mutation": description, "expected_reward": expected,
                "reward": score, "passed": result.returncode == 0 and score == expected,
                "log": (result.stdout + result.stderr).replace(str(temp), "<temporary workspace>").strip(),
            })
    return reports


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tasks", type=Path)
    parser.add_argument("--repo-source", default=REPO_URL)
    parser.add_argument("--report", type=Path, default=Path("submission/evidence/mutations.json"))
    args = parser.parse_args()
    reports = run_mutations(args.tasks, args.repo_source)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(reports, indent=2) + "\n", encoding="utf-8")
    for report in reports:
        print(f"{'PASS' if report['passed'] else 'FAIL'} {report['task']} mutation reward={report['reward']}")
    return int(not all(report["passed"] for report in reports))


if __name__ == "__main__":
    raise SystemExit(main())

