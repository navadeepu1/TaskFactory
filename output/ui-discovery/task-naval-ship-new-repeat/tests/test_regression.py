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


def test_default_stdout_is_preserved():
    result = invoke()
    assert result.exit_code == 0, result.output
    assert result.stdout == MESSAGE + "\n"
    assert result.stderr == ""
