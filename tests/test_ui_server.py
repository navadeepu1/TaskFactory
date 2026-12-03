import pytest

from ui_server import (
    build_demo_command,
    build_generate_command,
    build_harbor_command,
    build_mutation_command,
    workspace_path,
)


def test_curated_generation_builds_cli_arguments_for_ready_features():
    args, output = build_generate_command({
        "mode": "curated",
        "features": ["feat-001", "feat-006"],
        "output": "output/ui-test-run",
        "zip": True,
        "upstream": True,
    })

    assert args[1].endswith("generate_tasks.py")
    assert args[2:6] == ["--feature", "feat-001", "--feature", "feat-006"]
    assert args[-2:] == ["--zip", "--upstream"]
    assert output.name == "ui-test-run"


def test_generation_rejects_candidates_that_are_not_ready():
    with pytest.raises(ValueError, match="not available for generation"):
        build_generate_command({
            "mode": "curated",
            "features": ["feat-007"],
        })


def test_generation_rejects_invalid_modes_and_types():
    with pytest.raises(ValueError, match="supported generation mode"):
        build_generate_command({"mode": []})

    with pytest.raises(ValueError, match="Discovery limit"):
        build_generate_command({"mode": "discover", "discoveryLimit": True})


def test_workspace_paths_cannot_escape_the_project():
    with pytest.raises(ValueError, match="inside the coding-task-factory"):
        workspace_path("..\\outside", "output")

    with pytest.raises(ValueError, match="must be strings"):
        workspace_path(["output"], "output")


def test_optional_demo_harbor_and_mutation_workflows_map_to_existing_scripts():
    demo_args, _ = build_demo_command({"output": "demo/ui-test"})
    assert demo_args[1].endswith("run_demo.py")

    harbor_args, _ = build_harbor_command({"tasks": ["output/task-add-version-flag"]})
    assert harbor_args[1].endswith("harbor_local.py")
    assert harbor_args[2].endswith("task-add-version-flag")

    mutation_args, _ = build_mutation_command({"tasks": "submission/tasks"})
    assert mutation_args[1].endswith("check_submission_mutations.py")
