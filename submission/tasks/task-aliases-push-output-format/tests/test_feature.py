import json

import importlib.util
from pathlib import Path

from click.testing import CliRunner


SPEC = importlib.util.spec_from_file_location("task_example", Path.cwd() / 'examples/aliases/aliases.py')
example = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(example)
COMMAND = getattr(example, 'push')
ARGS = []
MESSAGE = 'Push'


def invoke(*options):
    return CliRunner().invoke(COMMAND, [*options, *ARGS])


def test_new_option():
    result = invoke("--output-format", "json")
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout) == {"message": MESSAGE}
    assert len(result.stdout.splitlines()) == 1
    invalid = invoke("--output-format", "xml")
    assert invalid.exit_code == 2
    assert "--output-format" in invalid.output


def test_option_is_documented():
    assert '--output-format' in CliRunner().invoke(COMMAND, ['--help']).stdout
