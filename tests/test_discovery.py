import subprocess

from discovery import discover_features
from reference import TaskAssets, adapt_reference, load_assets


def test_discovery_drafts_distinct_rules_from_eligible_source(tmp_path):
    sample = {
        "alpha": 'import click\n\n@click.command()\n@click.argument("visitor")\n'
                 'def welcome(visitor):\n    click.echo(f"Hello {visitor}!")\n',
        "beta": 'import click\n\n@click.command()\ndef count():\n    click.echo("one")\n',
        "gamma": 'import click\n\n@click.command()\ndef unsupported():\n'
                 '    click.echo("one")\n    click.echo("two")\n',
    }
    for name, code in sample.items():
        source = tmp_path / "examples" / name / f"{name}.py"
        source.parent.mkdir(parents=True)
        source.write_text(code, encoding="utf-8", newline="\n")

    discovered = discover_features(tmp_path, limit=4)
    assert [feature["id"] for feature, _ in discovered] == [
        "auto-alpha-welcome-output-format", "auto-beta-count-repeat",
    ]
    for feature, assets in discovered:
        target = feature["files_to_modify"][0]
        patch = tmp_path / "patch.diff"
        patch.write_text(assets.patch, encoding="utf-8", newline="\n")
        subprocess.run(["git", "apply", "--check", str(patch)], cwd=tmp_path, check=True)
        compile(assets.feature_tests, "feature_tests.py", "exec")
        compile(assets.regression_tests, "regression_tests.py", "exec")
        assert (tmp_path / target).read_text(encoding="utf-8") == sample[target.split("/")[1]]


def test_release_patch_takes_precedence_and_applies_in_context(tmp_path):
    assets_dir = tmp_path / "assets"
    source = tmp_path / "source"
    assets_dir.mkdir()
    source.mkdir()
    patch_text = "--- a/example.py\n+++ b/example.py\n@@ -1 +1 @@\n-original\n+feature\n"
    (source / "example.py").write_text("original\n", encoding="utf-8", newline="\n")
    (assets_dir / "reference.patch").write_text("canonical patch", encoding="utf-8")
    (assets_dir / "test_feature.py").write_text("feature tests", encoding="utf-8")
    (assets_dir / "test_regression.py").write_text("regression tests", encoding="utf-8")
    (assets_dir / "releases").mkdir()
    (assets_dir / "releases" / ("a" * 40 + ".patch")).write_text(patch_text, encoding="utf-8", newline="\n")

    resolved = load_assets(assets_dir, "a" * 40)
    assert resolved == TaskAssets(patch_text, "feature tests", "regression tests")
    assert adapt_reference(resolved, source, ["example.py"]) == resolved
