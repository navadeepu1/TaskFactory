import json
import os

from click.testing import CliRunner
from examples.repo.repo import cli


def test_status_text_orders_configuration_and_does_not_create_home(tmp_path):
    home = tmp_path / "uncreated-repo"
    result = CliRunner().invoke(
        cli, ["--repo-home", str(home), "--config", "z", "2", "--config", "a", "1", "status"]
    )
    assert result.exit_code == 0, result.output
    assert result.stdout.splitlines() == [f"Repository: {home}", "a=1", "z=2"]
    assert not home.exists()


def test_status_json_uses_environment_and_keeps_diagnostics_off_stdout(tmp_path):
    result = CliRunner().invoke(
        cli, ["--verbose", "--config", "name", "old", "--config", "name", "café",
              "status", "--format", "json"],
        env={"REPO_HOME": str(tmp_path)},
    )
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout) == {"home": os.path.abspath(tmp_path), "config": {"name": "café"}}
    assert "config[name] = café" in result.stderr


def test_status_empty_help_and_invalid_format(tmp_path):
    runner = CliRunner()
    assert "status" in runner.invoke(cli, ["--help"]).stdout
    result = runner.invoke(cli, ["status"], env={"REPO_HOME": str(tmp_path)})
    assert result.exit_code == 0, result.output
    assert result.stdout == f"Repository: {tmp_path}\n"
    invalid = runner.invoke(cli, ["status", "--format", "xml"])
    assert invalid.exit_code == 2
    assert "Invalid value for '--format'" in invalid.output
