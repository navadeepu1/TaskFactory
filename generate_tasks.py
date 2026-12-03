#!/usr/bin/env python3
"""Generate and locally validate feature-development tasks for pallets/click."""

import argparse
import ast
import json
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from jinja2 import Environment, FileSystemLoader, StrictUndefined

from baseline import BASELINE, RELEASE, REPO_NAME, REPO_URL, checkout_release, clone_repo_at_commit, inspect_symbol, run_git
from discovery import discover_features
from reference import TaskAssets, adapt_reference, load_assets
from submission_discovery import discover_submission
from validate import print_report, validate_task_package, write_report

ROOT = Path(__file__).resolve().parent
TEMPLATES = Environment(
    loader=FileSystemLoader(ROOT / "templates"), undefined=StrictUndefined,
    keep_trailing_newline=True, trim_blocks=True, lstrip_blocks=True,
)
TEMPLATES.filters["toml_string"] = lambda value: json.dumps(value, ensure_ascii=False).replace("\x7f", "\\u007f")


def load_catalog() -> dict:
    return json.loads((ROOT / "features.json").read_text(encoding="utf-8"))


def analyze_repo(repo_dir: Path, discovered: list[dict] | None = None) -> dict:
    catalog = load_catalog()
    commit = run_git(["rev-parse", "HEAD"], repo_dir)
    features = []
    for feature in [*catalog["features"], *(discovered or [])]:
        context = []
        for target in feature["targets"]:
            try:
                context.append(inspect_symbol(repo_dir, target["path"], target["symbol"]))
            except (FileNotFoundError, ValueError, SyntaxError) as error:
                context.append({**target, "unavailable": str(error)})
        features.append({**feature, "current_context": context})
    return {
        "repository": f"{REPO_NAME}@{commit}", "baseline_commit": commit,
        "baseline_release": checkout_release(repo_dir),
        "analysis_date": catalog["analysis_date"], "features": features,
        "recommendations": catalog["recommendations"],
    }


def generate_task_package(feature: dict, author: str, output_dir: Path, *, commit: str = BASELINE,
                          namespace: str = "coding-task-factory", release: str | None = None,
                          assets: TaskAssets | None = None, submission: bool = False) -> Path:
    task_dir = output_dir / f"task-{feature['slug']}"
    task_dir.mkdir()
    assets = assets or load_assets(ROOT / "features" / feature["id"])
    if release is None:
        release = RELEASE if commit == BASELINE else ""
    context = {
        "feature": feature, "author": author, "namespace": namespace, "commit": commit,
        "release": release, "source_url": f"https://github.com/{REPO_NAME}/tree/{commit}",
        "submission": submission,
    }
    templates = {
        "task.toml": "task.toml.j2", "instruction.md": "instruction.md.j2",
        "environment/setup.py": "setup.py.j2", "solution/implementation.py": "solution.j2",
        "solution/solve.sh": "solve.sh.j2", "tests/test.sh": "test.sh.j2", "tests/verify.py": "verify.py.j2",
        "tests/test_feature.py": "test_feature.j2", "tests/test_regression.py": "test_regression.j2",
    }
    if submission:
        templates["environment/Dockerfile"] = "Dockerfile.j2"
    for destination, template in templates.items():
        path = task_dir / destination
        path.parent.mkdir(parents=True, exist_ok=True)
        variables = dict(context)
        if destination == "tests/test_feature.py":
            variables["test_source"] = assets.feature_tests
        elif destination == "tests/test_regression.py":
            variables["test_source"] = assets.regression_tests
        path.write_text(TEMPLATES.get_template(template).render(**variables), encoding="utf-8", newline="\n")
        if path.suffix == ".sh":
            path.chmod(0o755)
    (task_dir / "solution/reference.patch").write_text(assets.patch, encoding="utf-8", newline="\n")
    (task_dir / "tests/pytest.ini").write_text("[pytest]\naddopts = -p no:cacheprovider\n", encoding="utf-8")
    if submission:
        manifests = (
            ("fail_to_pass.json", "test_feature.py", assets.feature_tests, []),
            ("pass_to_pass.json", "test_regression.py", assets.regression_tests, [
                "tests/test_commands.py::test_group_add_command_name",
                "tests/test_options.py::test_invalid_option",
            ]),
        )
        for filename, test_file, source, upstream in manifests:
            selectors = [f"{test_file}::{node.name}" for node in ast.parse(source).body
                         if isinstance(node, ast.FunctionDef) and node.name.startswith("test_")]
            (task_dir / "tests" / filename).write_text(
                json.dumps(selectors + upstream, indent=2) + "\n", encoding="utf-8", newline="\n"
            )
    return task_dir


def zip_task(task_dir: Path, destination: Path) -> None:
    with ZipFile(destination, "w", compression=ZIP_DEFLATED) as archive:
        for path in sorted(task_dir.rglob("*")):
            if path.is_file():
                entry = ZipInfo(path.relative_to(task_dir.parent).as_posix())
                entry.create_system = 3
                entry.external_attr = (0o100755 if path.suffix == ".sh" else 0o100644) << 16
                archive.writestr(entry, path.read_bytes(), compress_type=ZIP_DEFLATED)


def same_contents(first: Path, second: Path) -> bool:
    if not second.is_dir():
        return False
    first_files = {path.relative_to(first) for path in first.rglob("*") if path.is_file()}
    second_files = {path.relative_to(second) for path in second.rglob("*") if path.is_file()}
    return first_files == second_files and all(
        (first / file).read_bytes() == (second / file).read_bytes() for file in first_files
    )


def choose_features(args: argparse.Namespace, parser: argparse.ArgumentParser) -> list[dict]:
    catalog = load_catalog()
    ready = {feature["id"]: feature for feature in catalog["features"] if feature["status"] == "ready"}
    if args.list:
        for feature in catalog["features"]:
            print(f"{feature['id']}  [{feature['status']}]  {feature['title']}")
        return []
    if args.all:
        return list(ready.values())
    selected = args.feature
    if not selected and not (args.analysis_only or args.discover or args.submission):
        if sys.stdin.isatty():
            for feature in ready.values():
                print(f"{feature['id']}  {feature['title']}")
            selected = input("Feature IDs (space separated, default feat-001): ").split()
        selected = selected or [catalog["recommendations"]["best_first_feature"]]
    unknown = set(selected or ()) - ready.keys()
    if unknown:
        parser.error(f"Unknown or analysis-only feature: {', '.join(sorted(unknown))}. Use --list to see the catalog.")
    return [ready[id_] for id_ in dict.fromkeys(selected or ())]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", choices=[REPO_NAME], default=REPO_NAME)
    parser.add_argument("--repo-source", default=REPO_URL, help="Git URL or an existing local Click clone")
    parser.add_argument("--commit", default=BASELINE, help="Git SHA or tag to inspect and verify")
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--feature", action="append", help="Feature ID (repeat to select multiple)")
    selection.add_argument("--all", action="store_true", help="Generate every implemented feature")
    selection.add_argument("--discover", action="store_true", help="Discover, draft, and validate new example tasks")
    selection.add_argument("--submission", action="store_true", help="Generate five varied container task packages for Innodata")
    selection.add_argument("--list", action="store_true", help="List feature candidates without cloning")
    selection.add_argument("--analysis-only", action="store_true", help="Save source analysis without generating tasks")
    parser.add_argument("--output", type=Path, help="Destination for task packages and reports")
    parser.add_argument("--discovery-limit", type=int, default=3, help="Maximum auto-discovered tasks to draft")
    parser.add_argument("--author", default="Hackathon Team")
    parser.add_argument("--namespace", default="coding-task-factory")
    parser.add_argument("--zip", action="store_true", help="Archive each selected package")
    parser.add_argument("--upstream", action="store_true", help="Run Click’s upstream suite before and after each patch")
    args = parser.parse_args()
    if not args.author.strip() or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", args.namespace):
        parser.error("Provide a nonempty author and a valid task namespace")
    if args.discovery_limit < 1:
        parser.error("--discovery-limit must be positive")
    selected = choose_features(args, parser)
    if args.list:
        return 0
    try:
        output = args.output
        if output is None:
            output = ROOT / "output"
            if args.commit not in {BASELINE, RELEASE}:
                label = re.sub(r"[^A-Za-z0-9._-]+", "-", args.commit).strip(".-")
                output = output / "releases" / (label[:64] or "revision")
            if args.discover:
                output = output / "discovered"
            if args.submission:
                output = output / "submission"
        output = output.resolve()
        output.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(prefix=".generation-", dir=output) as temporary:
            temp = Path(temporary)
            repo = clone_repo_at_commit(args.repo_source, args.commit, temp / "baseline")
            if args.submission:
                discovered = discover_submission(repo)
            else:
                discovered = discover_features(repo, args.discovery_limit) if args.discover or args.analysis_only else []
            analysis = analyze_repo(repo, [feature for feature, _ in discovered])
            commit = analysis["baseline_commit"]
            (output / "analysis.json").write_text(json.dumps(analysis, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            if args.analysis_only:
                print(output / "analysis.json")
                return 0
            packages = []
            reports = []
            drafts = discovered if args.discover or args.submission else [(feature, None) for feature in selected]
            if not drafts:
                raise ValueError("No eligible example commands were discovered on this checkout.")
            for feature, assets in drafts:
                try:
                    if assets is None and commit != BASELINE:
                        assets = load_assets(ROOT / "features" / feature["id"], commit)
                        assets = adapt_reference(assets, repo, feature["files_to_modify"])
                except ValueError as error:
                    report = {"task": f"task-{feature['slug']}", "commit": commit, "passed": False, "error": str(error)}
                    print_report(report)
                    reports.append(report)
                    continue
                package = generate_task_package(feature, args.author, temp, commit=commit, namespace=args.namespace,
                                                release=analysis["baseline_release"], assets=assets, submission=args.submission)
                destination = output / package.name
                if destination.exists() and not same_contents(package, destination):
                    raise ValueError(f"{destination} has different content. Choose a fresh --output directory.")
                report = validate_task_package(package, str(repo), upstream=args.upstream or args.submission)
                print_report(report)
                reports.append(report)
                packages.append((package, destination))
            write_report(output / "validation-report.json", reports)
            if not all(report["passed"] for report in reports):
                return 1
            for package, destination in packages:
                if not destination.exists():
                    package.rename(destination)
                if args.zip:
                    archive = temp / f"{destination.name}.zip"
                    zip_task(destination, archive)
                    archive.replace(output / archive.name)
                print(destination)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
