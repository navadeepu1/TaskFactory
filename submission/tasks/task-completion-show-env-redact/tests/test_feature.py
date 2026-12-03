import importlib.util
from pathlib import Path

from click.testing import CliRunner

spec = importlib.util.spec_from_file_location("task_example", Path.cwd() / 'examples/completion/completion.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
COMMAND = getattr(module, 'show_env')
runner = CliRunner()

def test_redacts_an_available_value():
    result = runner.invoke(COMMAND, ["--redact", "TASK_SAMPLE"], env={"TASK_SAMPLE": "example data"})
    assert result.exit_code == 0, result.output
    assert result.stdout == "Environment variable: TASK_SAMPLE\nValue: [redacted]\n"


def test_redacts_an_unset_value():
    result = runner.invoke(COMMAND, ["--redact", "TASK_SAMPLE"], env={"TASK_SAMPLE": None})
    assert result.exit_code == 0, result.output
    assert result.stdout.endswith("Value: [redacted]\n")
