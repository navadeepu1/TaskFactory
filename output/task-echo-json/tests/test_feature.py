import io
import json

import click
import pytest
from click.testing import CliRunner


def test_emits_unicode_and_a_single_trailing_newline():
    @click.command()
    def cli():
        click.echo_json({"city": "München", "values": [1, None]})

    result = CliRunner().invoke(cli)
    assert result.exit_code == 0, result.exception
    assert result.stdout == '{"city": "München", "values": [1, null]}\n'
    assert result.stderr == ""


def test_sorting_indentation_and_stream_precedence():
    target = io.StringIO()
    value = {"z": 1, "a": 2}

    @click.command()
    def cli():
        click.echo_json(value, err=True)
        click.echo_json(value, file=target, err=True, indent=2, sort_keys=True)

    result = CliRunner().invoke(cli)
    assert result.exit_code == 0, result.exception
    assert result.stdout == ""
    assert result.stderr == json.dumps(value) + "\n"
    assert target.getvalue() == '{\n  "a": 2,\n  "z": 1\n}\n'


def test_serialization_failure_cannot_write_partial_output():
    target = io.StringIO()
    with pytest.raises(TypeError):
        click.echo_json(["serializable", object()], file=target)
    assert target.getvalue() == ""
