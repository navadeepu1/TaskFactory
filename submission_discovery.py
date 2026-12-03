"""Discover five different feature patterns for a Click submission."""

import ast
from pathlib import Path

from discovery import command_examples, example_task
from reference import TaskAssets, file_patch


def example_test_header(path, function):
    return f"""import importlib.util
from pathlib import Path

from click.testing import CliRunner

spec = importlib.util.spec_from_file_location("task_example", Path.cwd() / {path!r})
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
COMMAND = getattr(module, {function!r})
runner = CliRunner()

"""


def special_draft(repo, kind, match, option, replacement, requirements, checks, regression):
    for candidate in sorted((repo / "examples").glob("*/*.py")):
        path = candidate.relative_to(repo).as_posix()
        source = candidate.read_text(encoding="utf-8")
        for node in ast.parse(source).body:
            if not isinstance(node, ast.FunctionDef):
                continue
            if not any(isinstance(d, ast.Call) and isinstance(d.func, ast.Attribute)
                       and d.func.attr == "command" for d in node.decorator_list):
                continue
            lines = source.splitlines(keepends=True)
            signature = lines[node.lineno - 1]
            function = "".join(lines[node.lineno - 1:node.end_lineno])
            if match not in function or option.split('"')[1] in function or "):" not in signature:
                continue
            parameter = option.split('"')[1].removeprefix("--").replace("-", "_")
            if parameter in {arg.arg for arg in node.args.args}:
                continue
            new_signature = signature.replace("):", f", {parameter}):", 1)
            updated = option + "\n" + function.replace(signature, new_signature, 1).replace(match, replacement, 1)
            modified = "".join(lines[:node.lineno - 1]) + updated + "".join(lines[node.end_lineno:])
            slug = f"{candidate.parent.name}-{node.name.replace('_', '-')}-{kind}"
            feature = {
                "id": f"auto-{slug}", "slug": slug, "title": requirements[0],
                "description": requirements[0] + " in the Click example.",
                "feature_type": "cli_option", "difficulty": "medium", "estimated_time": "30 minutes",
                "status": "discovered", "targets": [{"path": path, "symbol": node.name}],
                "files_to_modify": [path], "rationale": "The baseline callback contains the target behavior.",
                "success_criteria": requirements[1:],
                "reference_implementation": "Extend the existing Click callback and leave its defaults intact.",
                "regression_tests": ["Check the original invocation and its exact output."],
                "discovery_rule": kind,
            }
            header = example_test_header(path, node.name)
            return feature, TaskAssets(file_patch(path, source, modified), header + checks, header + regression)
    raise ValueError(f"No eligible Click example for the {kind} discovery rule")


def discover_submission(repo: Path) -> list[tuple[dict, TaskAssets]]:
    examples = list(command_examples(repo))
    try:
        constant = next(item for item in examples if not item[4])
        argument = next(item for item in examples if item[4] and item[0] != constant[0])
    except StopIteration as error:
        raise ValueError("Submission discovery needs one static and one argument-driven example command") from error
    drafts = []
    for item, kind, flag in ((constant, "output_format", "--output-format"), (argument, "repeat", "--repeat")):
        result = example_task(*item, kind)
        if result is None:
            raise ValueError(f"Could not draft a Click task for {flag}")
        feature, assets = result
        extra = (
            "\n\ndef test_option_is_documented():\n"
            f"    assert {flag!r} in CliRunner().invoke(COMMAND, ['--help']).stdout\n"
        )
        drafts.append((feature, TaskAssets(assets.patch, assets.feature_tests + extra, assets.regression_tests)))

    drafts.append(special_draft(
        repo, "speed-unit", '    click.echo(f"Moving ship {ship} to {x},{y} with speed {speed}")',
        '@click.option("--speed-unit", type=click.Choice(["kn", "km/h"]), default="kn", help="Unit supplied to --speed.")',
        '    if speed_unit == "km/h":\n'
        '        speed = f"{speed / 1.852:.2f}"\n'
        '    click.echo(f"Moving ship {ship} to {x},{y} with speed {speed}")',
        [
            "Accept kilometers per hour for ship movement",
            "Add `--speed-unit [kn|km/h]`, defaulting to `kn`.",
            "When `km/h` is selected, interpret the existing integer speed as km/h and display the equivalent knots. Divide by 1.852 and format the converted speed with two decimal places.",
            "Keep the existing output for knot speeds and reject unsupported units as Click usage errors.",
        ],
        """def test_speed_conversion():
    result = runner.invoke(COMMAND, ["--speed", "37", "--speed-unit", "km/h", "Ada", "1", "2"])
    assert result.exit_code == 0, result.output
    assert result.stdout == "Moving ship Ada to 1.0,2.0 with speed 19.98\\n"


def test_default_speed_in_metric_mode():
    result = runner.invoke(COMMAND, ["--speed-unit", "km/h", "Ada", "1", "2"])
    assert result.exit_code == 0, result.output
    assert result.stdout.endswith("speed 5.40\\n")
""",
        """def test_default_knot_speed():
    result = runner.invoke(COMMAND, ["--speed", "37", "Ada", "1", "2"])
    assert result.exit_code == 0, result.output
    assert result.stdout == "Moving ship Ada to 1.0,2.0 with speed 37\\n"
""",
    ))
    drafts.append(special_draft(
        repo, "sort", '    click.echo("\\n".join(os.listdir(dir)))',
        '@click.option("--sort", type=click.Choice(["name", "reverse"]), help="Sort listed names.")',
        '    entries = os.listdir(dir)\n'
        '    if sort:\n'
        '        entries.sort(key=lambda name: (name.casefold(), name), reverse=sort == "reverse")\n'
        '    click.echo("\\n".join(entries))',
        [
            "Sort the directory listing on request",
            "Add `--sort [name|reverse]`. Keep the filesystem enumeration order when omitted.",
            "For `name`, sort by case-folded name, then original name as the tie-breaker. Use the exact reverse ordering for `reverse`.",
            "Keep each entry on its own line and keep existing path handling.",
        ],
        """def test_sort_name_with_case_ties(tmp_path, monkeypatch):
    monkeypatch.setattr(module, "os", type("OS", (), {"listdir": staticmethod(lambda path: ["a", "b", "A"])}))
    result = runner.invoke(COMMAND, ["--dir", str(tmp_path), "--sort", "name"])
    assert result.exit_code == 0, result.output
    assert result.stdout.splitlines() == ["A", "a", "b"]


def test_sort_reverse(tmp_path, monkeypatch):
    monkeypatch.setattr(module, "os", type("OS", (), {"listdir": staticmethod(lambda path: ["a", "b", "A"])}))
    result = runner.invoke(COMMAND, ["--dir", str(tmp_path), "--sort", "reverse"])
    assert result.exit_code == 0, result.output
    assert result.stdout.splitlines() == ["b", "a", "A"]
""",
        """def test_default_keeps_enumeration_order(tmp_path, monkeypatch):
    monkeypatch.setattr(module, "os", type("OS", (), {"listdir": staticmethod(lambda path: ["a", "b", "A"])}))
    result = runner.invoke(COMMAND, ["--dir", str(tmp_path)])
    assert result.exit_code == 0, result.output
    assert result.stdout.splitlines() == ["a", "b", "A"]
""",
    ))
    drafts.append(special_draft(
        repo, "redact", '    click.echo(f"Value: {os.environ[envvar]}")',
        '@click.option("--redact", is_flag=True, help="Display a placeholder instead of reading the value.")',
        '    value = "[redacted]" if redact else os.environ[envvar]\n'
        '    click.echo(f"Value: {value}")',
        [
            "Redact values in the environment inspection example",
            "Add a `--redact` flag that prints the existing environment-variable name line followed by `Value: [redacted]`.",
            "With `--redact`, skip reading the environment value. The command must still succeed if the variable is absent.",
            "Without the flag, keep the existing output for an available variable.",
        ],
        """def test_redacts_an_available_value():
    result = runner.invoke(COMMAND, ["--redact", "TASK_SAMPLE"], env={"TASK_SAMPLE": "example data"})
    assert result.exit_code == 0, result.output
    assert result.stdout == "Environment variable: TASK_SAMPLE\\nValue: [redacted]\\n"


def test_redacts_an_unset_value():
    result = runner.invoke(COMMAND, ["--redact", "TASK_SAMPLE"], env={"TASK_SAMPLE": None})
    assert result.exit_code == 0, result.output
    assert result.stdout.endswith("Value: [redacted]\\n")
""",
        """def test_default_keeps_visible_value():
    result = runner.invoke(COMMAND, ["TASK_SAMPLE"], env={"TASK_SAMPLE": "example data"})
    assert result.exit_code == 0, result.output
    assert result.stdout == "Environment variable: TASK_SAMPLE\\nValue: example data\\n"
""",
    ))
    return drafts

