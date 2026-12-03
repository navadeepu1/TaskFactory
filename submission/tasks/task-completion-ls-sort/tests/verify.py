"""Run the package's public-behavior tests against a local Click checkout."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree


def grading_groups(here, workspace, command):
    for manifest, name in (("pass_to_pass.json", "regression"), ("fail_to_pass.json", "feature")):
        tests = json.loads((here / manifest).read_text(encoding="utf-8"))
        packaged = [str(here / test) for test in tests if not test.startswith("tests/")]
        if packaged:
            yield name, command, packaged
        upstream = [str(workspace / test) for test in tests if test.startswith("tests/")]
        if upstream:
            # Separate collections also support a package and Git checkout on different Windows drives.
            repo_command = [*command[:-1], str(workspace / "pyproject.toml")]
            yield name, repo_command, upstream


def submission_results(command, here, workspace, env):
    results = {"regression": [0, 0], "feature": [0, 0]}
    with TemporaryDirectory(prefix="click-grading-") as directory:
        for index, (suite, pytest, targets) in enumerate(grading_groups(here, workspace, command)):
            xml = Path(directory) / f"{index}.xml"
            result = subprocess.run(
                [*pytest, "--junitxml", str(xml), *targets],
                cwd=workspace, env=env,
            )
            if result.returncode not in (0, 1) or not xml.is_file():
                raise ValueError(f"Could not complete {suite} grading")
            cases = list(ElementTree.parse(xml).iter("testcase"))
            if not cases or any(case.find("error") is not None for case in cases):
                raise ValueError(f"Could not collect valid {suite} results")
            passed = sum(case.find("failure") is None and case.find("skipped") is None for case in cases)
            results[suite][0] += passed
            results[suite][1] += len(cases)
    if not all(total for _, total in results.values()):
        raise ValueError("Both test manifests must select tests")
    return results


def score_submission(command, here, workspace, env, reward=None, baseline=False):
    if reward:
        reward.unlink(missing_ok=True)
    try:
        results = submission_results(command, here, workspace, env)
    except (ValueError, OSError, ElementTree.ParseError) as error:
        print(error, file=sys.stderr)
        return 2
    regression_passed, regression_total = results["regression"]
    feature_passed, feature_total = results["feature"]
    regression_ok = regression_passed == regression_total
    if baseline and (not regression_ok or feature_passed != 0):
        print("The submission baseline must pass every regression and fail all feature cases.", file=sys.stderr)
        return 1
    if baseline:
        print("Baseline verified. Regressions passed and feature tests detected missing behavior.")
    if reward:
        write_reward(reward, feature_passed / feature_total if regression_ok else 0.0)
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
        return score_submission(command, here, workspace, env, args.reward, baseline=True)

    if args.reward and args.suite == "all" and not args.junitxml:
        return score_submission(command, here, workspace, env, args.reward)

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
