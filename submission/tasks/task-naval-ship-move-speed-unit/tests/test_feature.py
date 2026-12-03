import importlib.util
from pathlib import Path

from click.testing import CliRunner

spec = importlib.util.spec_from_file_location("task_example", Path.cwd() / 'examples/naval/naval.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
COMMAND = getattr(module, 'ship_move')
runner = CliRunner()

def test_speed_conversion():
    result = runner.invoke(COMMAND, ["--speed", "37", "--speed-unit", "km/h", "Ada", "1", "2"])
    assert result.exit_code == 0, result.output
    assert result.stdout == "Moving ship Ada to 1.0,2.0 with speed 19.98\n"


def test_default_speed_in_metric_mode():
    result = runner.invoke(COMMAND, ["--speed-unit", "km/h", "Ada", "1", "2"])
    assert result.exit_code == 0, result.output
    assert result.stdout.endswith("speed 5.40\n")
