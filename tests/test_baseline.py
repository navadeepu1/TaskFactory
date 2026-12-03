import pytest

import baseline


def test_missing_repository_commit_has_actionable_click_only_error(monkeypatch, tmp_path):
    calls = []

    def fake_run_git(args, cwd=None):
        calls.append((args, cwd))
        if args[0] == "clone":
            return ""
        raise ValueError("fatal: Needed a single revision")

    monkeypatch.setattr(baseline, "run_git", fake_run_git)

    with pytest.raises(ValueError) as error:
        baseline.clone_repo_at_commit(
            "https://github.com/navadeepu1/TaskFactory.git",
            baseline.BASELINE,
            tmp_path / "checkout",
        )

    message = str(error.value)
    assert "does not contain requested commit" in message
    assert baseline.BASELINE in message
    assert "supports pallets/click only" in message
    assert baseline.REPO_URL in message
    assert isinstance(error.value.__cause__, ValueError)
    assert len(calls) == 2
