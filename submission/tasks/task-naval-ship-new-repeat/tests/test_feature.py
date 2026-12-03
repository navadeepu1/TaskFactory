import importlib.util
from pathlib import Path

from click.testing import CliRunner


SPEC = importlib.util.spec_from_file_location("task_example", Path.cwd() / 'examples/naval/naval.py')
example = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(example)
COMMAND = getattr(example, 'ship_new')
ARGS = ['Ada']
MESSAGE = 'Created ship Ada'


def invoke(*options):
    return CliRunner().invoke(COMMAND, [*options, *ARGS])


def test_new_option():
    repeated = invoke("--repeat", "5")
    assert repeated.exit_code == 0, repeated.output
    assert repeated.stdout.splitlines() == [MESSAGE] * 5
    for count in ("0", "6", "x"):
        invalid = invoke("--repeat", count)
        assert invalid.exit_code == 2
        assert "--repeat" in invalid.output


def test_option_is_documented():
    assert '--repeat' in CliRunner().invoke(COMMAND, ['--help']).stdout
