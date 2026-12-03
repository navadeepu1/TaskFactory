"""Discover single-message Click example commands and draft testable tasks."""

import ast
import re
from pathlib import Path

from reference import TaskAssets, file_patch


def click_call(node: ast.AST, method: str) -> bool:
    return isinstance(node, ast.Call) and ast.unparse(node.func) == f"click.{method}"


def example_inputs(node: ast.FunctionDef, registration: ast.Call) -> tuple[list[str], dict] | None:
    positional = []
    values = {}
    for decorator in node.decorator_list:
        if decorator is registration:
            continue
        if not isinstance(decorator, ast.Call) or not decorator.args:
            return None
        names = [literal(arg) for arg in decorator.args]
        options = {kw.arg: kw.value for kw in decorator.keywords}
        if click_call(decorator, "argument") and len(names) == 1 and isinstance(names[0], str):
            type_name = ast.unparse(options["type"]) if "type" in options else "str"
            if set(options) - {"type"} or type_name not in {"str", "int", "float"}:
                return None
            value = {"str": "Ada", "int": 3, "float": 3.0}[type_name]
            parameter = names[0].lower().replace("-", "_")
            values[parameter] = value
            positional.append(str(value))
        elif click_call(decorator, "option") and all(isinstance(name, str) for name in names):
            flag = next((name for name in names if name.startswith("--") and "/" not in name), None)
            if not flag or set(options) - {"default", "help", "metavar", "type"} or "default" not in options:
                return None
            parameter = next((name for name in names if not name.startswith("-")), flag[2:]).replace("-", "_")
            values[parameter] = literal(options["default"])
        else:
            return None

    args = node.args
    if args.posonlyargs or args.kwonlyargs or args.vararg or args.kwarg or args.defaults:
        return None
    return (positional, values) if {arg.arg for arg in args.args} == values.keys() else None


def literal(node: ast.AST) -> object:
    return node.value if isinstance(node, ast.Constant) else None


def render_message(expression: ast.AST, values: dict) -> str | None:
    if isinstance(expression, ast.Constant) and isinstance(expression.value, str):
        return expression.value
    if not isinstance(expression, ast.JoinedStr):
        return None
    parts = []
    for item in expression.values:
        if isinstance(item, ast.Constant) and isinstance(item.value, str):
            parts.append(item.value)
        elif (
            isinstance(item, ast.FormattedValue) and isinstance(item.value, ast.Name)
            and item.value.id in values and item.conversion == -1 and item.format_spec is None
        ):
            parts.append(str(values[item.value.id]))
        else:
            return None
    return "".join(parts)


def command_examples(repo: Path):
    for path in sorted((repo / "examples").glob("*/*.py")):
        relative = path.relative_to(repo).as_posix()
        source = path.read_text(encoding="utf-8")
        try:
            tree = ast.parse(source, filename=relative)
        except SyntaxError:
            continue
        for node in tree.body:
            if not isinstance(node, ast.FunctionDef) or not re.fullmatch(r"[a-z][a-z0-9_]*", node.name):
                continue
            registration = next((
                d for d in node.decorator_list
                if isinstance(d, ast.Call) and isinstance(d.func, ast.Attribute) and d.func.attr == "command"
                and isinstance(d.func.value, ast.Name)
            ), None)
            if registration is None or registration.keywords:
                continue
            inputs = example_inputs(node, registration)
            body = node.body[1:] if ast.get_docstring(node, clean=False) is not None else node.body
            if inputs is None or len(body) != 1 or not isinstance(body[0], ast.Expr):
                continue
            output = body[0].value
            if not click_call(output, "echo") or output.keywords or len(output.args) != 1:
                continue
            positional, values = inputs
            message = render_message(output.args[0], values)
            name = literal(registration.args[0]) if len(registration.args) == 1 else node.name.replace("_", "-")
            if not message or "\n" in message or not isinstance(name, str):
                continue
            yield relative, source, node, body[0], positional, message, name


def example_task(relative, source, node, statement, positional, message, name, kind):
    expression = ast.get_source_segment(source, statement.value.args[0])
    if expression is None or not source.endswith("\n") or kind in {arg.arg for arg in node.args.args}:
        return None
    lines = source.splitlines(keepends=True)
    function_index = node.lineno - 1
    signature = lines[function_index]
    if node.args.args:
        signature = signature.replace("):", f", {kind}):", 1)
    else:
        signature = signature.replace("():", f"({kind}):", 1)
    if signature == lines[function_index] or node.end_lineno != statement.end_lineno:
        return None

    filename = Path(relative).parent.name
    slug = f"{filename}-{node.name.replace('_', '-')}"
    if kind == "output_format":
        option = '@click.option("--output-format", type=click.Choice(["text", "json"]), default="text", help="Output format.")'
        command_name = "output-format"
        body = (
            f"    message = {expression}\n"
            '    if output_format == "json":\n'
            '        import json\n\n'
            '        click.echo(json.dumps({"message": message}, ensure_ascii=False))\n'
            '    else:\n        click.echo(message)\n'
        )
        title = f"Add JSON output to the {filename} example’s `{name}` command"
        requirements = [
            "Add `--output-format [text|json]` with `text` as its default.",
            "In JSON mode print exactly one object with a single string field named `message`. Use the same message as text output.",
        ]
        tests = """    result = invoke(\"--output-format\", \"json\")
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout) == {\"message\": MESSAGE}
    assert len(result.stdout.splitlines()) == 1
    invalid = invoke(\"--output-format\", \"xml\")
    assert invalid.exit_code == 2
    assert \"--output-format\" in invalid.output
"""
    else:
        option = '@click.option("--repeat", type=click.IntRange(1, 5), default=1, help="Number of times to print the message.")'
        command_name = "repeat"
        body = f"    message = {expression}\n    for _ in range(repeat):\n        click.echo(message)\n"
        title = f"Add a bounded repeat option to the {filename} example’s `{name}` command"
        requirements = [
            "Add `--repeat COUNT` with a default of 1 and an inclusive range of 1 to 5.",
            "Print the existing message once per line exactly COUNT times. Reject invalid counts with a Click parameter error.",
        ]
        tests = """    repeated = invoke(\"--repeat\", \"5\")
    assert repeated.exit_code == 0, repeated.output
    assert repeated.stdout.splitlines() == [MESSAGE] * 5
    for count in (\"0\", \"6\", \"x\"):
        invalid = invoke(\"--repeat\", count)
        assert invalid.exit_code == 2
        assert \"--repeat\" in invalid.output
"""
    patch_source = "".join([
        *lines[:function_index], option + "\n", signature,
        *lines[function_index + 1:statement.lineno - 1], body, *lines[statement.end_lineno:],
    ])
    shared_test_source = f"""import importlib.util
from pathlib import Path

from click.testing import CliRunner


SPEC = importlib.util.spec_from_file_location("task_example", Path.cwd() / {relative!r})
example = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(example)
COMMAND = getattr(example, {node.name!r})
ARGS = {positional!r}
MESSAGE = {message!r}


def invoke(*options):
    return CliRunner().invoke(COMMAND, [*options, *ARGS])
"""
    prefix = "import json\n\n" if kind == "output_format" else ""
    feature_tests = prefix + shared_test_source + "\n\ndef test_new_option():\n" + tests
    regression_tests = shared_test_source + """

def test_default_stdout_is_preserved():
    result = invoke()
    assert result.exit_code == 0, result.output
    assert result.stdout == MESSAGE + "\\n"
    assert result.stderr == ""
"""
    feature = {
        "id": f"auto-{slug}-{command_name}", "slug": f"{slug}-{command_name}", "title": title,
        "feature_type": "cli_option", "description": title + " while preserving its default behavior.",
        "difficulty": "easy", "estimated_time": "30 minutes", "status": "discovered",
        "targets": [{"path": relative, "symbol": node.name}],
        "files_to_modify": [relative], "rationale": "The callback has one statically identifiable output message.",
        "success_criteria": [*requirements, "Keep existing invocation and default output behavior."],
        "reference_implementation": "Extend the discovered callback using Click’s option and output APIs.",
        "regression_tests": ["Use representative inputs to check the command’s unchanged default output."],
        "discovery_rule": command_name,
    }
    return feature, TaskAssets(file_patch(relative, source, patch_source), feature_tests, regression_tests)


def discover_features(repo: Path, limit: int) -> list[tuple[dict, TaskAssets]]:
    by_example = {}
    for example in command_examples(repo):
        by_example.setdefault(example[0], []).append(example)
    discovered = []
    depth = 0
    while len(discovered) < limit and any(depth < len(group) for group in by_example.values()):
        for group in by_example.values():
            if depth >= len(group):
                continue
            kind = ("output_format", "repeat")[len(discovered) % 2]
            task = example_task(*group[depth], kind)
            if task:
                discovered.append(task)
            if len(discovered) == limit:
                break
        depth += 1
    return discovered

