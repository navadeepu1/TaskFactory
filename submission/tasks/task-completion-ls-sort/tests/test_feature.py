import importlib.util
from pathlib import Path

from click.testing import CliRunner

spec = importlib.util.spec_from_file_location("task_example", Path.cwd() / 'examples/completion/completion.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
COMMAND = getattr(module, 'ls')
runner = CliRunner()

def test_sort_name_with_case_ties(tmp_path, monkeypatch):
    monkeypatch.setattr(module, "os", type("OS", (), {"listdir": staticmethod(lambda path: ["a", "b", "A"])}))
    result = runner.invoke(COMMAND, ["--dir", str(tmp_path), "--sort", "name"])
    assert result.exit_code == 0, result.output
    assert result.stdout.splitlines() == ["A", "a", "b"]


def test_sort_reverse(tmp_path, monkeypatch):
    monkeypatch.setattr(module, "os", type("OS", (), {"listdir": staticmethod(lambda path: ["a", "b", "A"])}))
    result = runner.invoke(COMMAND, ["--dir", str(tmp_path), "--sort", "reverse"])
    assert result.exit_code == 0, result.output
    assert result.stdout.splitlines() == ["b", "a", "A"]
