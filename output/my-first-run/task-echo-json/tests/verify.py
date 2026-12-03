"""Run the package's public-behavior tests against a local Click checkout."""

import argparse
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree


def check_baseline(command, here, workspace, env):
    with TemporaryDirectory(prefix="click-baseline-") as directory:
        for suite, expected_code in (("regression", 0), ("feature", 1)):
            xml = Path(directory) / f"{suite}.xml"
            result = subprocess.run(
                [*command, "--junitxml", str(xml), str(here / f"test_{suite}.py")],
                cwd=workspace, env=env, capture_output=True, text=True,
                encoding="utf-8", errors="replace",
            )
            cases = list(ElementTree.parse(xml).iter("testcase")) if xml.is_file() else []
            failures = sum(case.find("failure") is not None for case in cases)
            errors = sum(case.find("error") is not None for case in cases)
            skipped = sum(case.find("skipped") is not None for case in cases)
            passed = len(cases) - failures - errors - skipped
            expected_count = failures if suite == "feature" else passed
            if result.returncode != expected_code or errors or not expected_count:
                message = "feature tests must detect missing behavior" if suite == "feature" else "regression tests must pass"
                print(f"Baseline check failed. The {message}.", file=sys.stderr)
                print(result.stdout + result.stderr, file=sys.stderr)
                return 1

    print(f"Baseline verified. Regressions passed and {failures} feature checks detected missing behavior.")
    return 0


def write_reward(path, score):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"{score}\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", nargs="?", type=Path, default=Path.cwd())
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--suite", choices=("feature", "regression", "all"), default="all")
    selection.add_argument("--check-baseline", action="store_true", help="Verify the expected outcomes on untouched Click")
    parser.add_argument("--junitxml", type=Path)
    parser.add_argument("--reward", type=Path)
    args = parser.parse_args()
    if args.check_baseline and args.junitxml:
        parser.error("Use --junitxml with --suite to export a test report")
    workspace = args.workspace.resolve()
    source = workspace / "src"
    if not (source / "click" / "__init__.py").is_file():
        parser.error(f"Click source unavailable at {source}")

    here = Path(__file__).resolve().parent
    command = [sys.executable, "-B", "-m", "pytest", "-q", "-c", str(here / "pytest.ini")]
    env = os.environ.copy()
    env.pop("PYTEST_ADDOPTS", None)
    env.pop("PYTEST_PLUGINS", None)
    env["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    paths = [str(source), str(workspace)]
    if env.get("PYTHONPATH"):
        paths.append(env["PYTHONPATH"])
    env["PYTHONPATH"] = os.pathsep.join(paths)

    if args.check_baseline:
        code = check_baseline(command, here, workspace, env)
        if args.reward and code == 0:
            write_reward(args.reward, 0)
        return code

    if args.junitxml:
        command.extend(["--junitxml", str(args.junitxml.resolve())])
    suites = ("feature", "regression") if args.suite == "all" else (args.suite,)
    command.extend(str(here / f"test_{suite}.py") for suite in suites)
    code = subprocess.run(command, cwd=workspace, env=env).returncode
    if args.reward:
        write_reward(args.reward, int(code == 0))
        # A failing test is a valid scored trial. Propagate pytest infrastructure errors.
        return 0 if code in (0, 1) else code
    return code


if __name__ == "__main__":
    sys.exit(main())
