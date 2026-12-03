"""Create reference patches and adapt existing ones to a Click checkout."""

from dataclasses import dataclass
from difflib import unified_diff
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from baseline import BASELINE, clone_repo_at_commit, run_git


@dataclass(frozen=True)
class TaskAssets:
    patch: str
    feature_tests: str
    regression_tests: str


def load_assets(directory: Path, commit: str = BASELINE) -> TaskAssets:
    override = directory / "releases" / f"{commit}.patch"
    patch_path = override if override.is_file() else directory / "reference.patch"
    patch, feature, regression = (
        path.read_text(encoding="utf-8")
        for path in (patch_path, directory / "test_feature.py", directory / "test_regression.py")
    )
    return TaskAssets(patch, feature, regression)


def file_patch(path: str, original: str, modified: str) -> str:
    return "".join(unified_diff(
        original.splitlines(keepends=True), modified.splitlines(keepends=True),
        f"a/{path}", f"b/{path}",
    ))


def adapt_reference(assets: TaskAssets, repo: Path, files: list[str]) -> TaskAssets:
    with TemporaryDirectory(prefix="click-reference-") as directory:
        temp = Path(directory)
        patch_path = temp / "reference.patch"
        patch_path.write_text(assets.patch, encoding="utf-8", newline="\n")
        try:
            run_git(["apply", "--check", "--", str(patch_path)], repo)
        except ValueError:
            try:
                run_git(["cat-file", "-e", f"{BASELINE}^{{commit}}"], repo)
            except ValueError as error:
                raise ValueError("Rebasing this feature requires a Click clone containing the 8.5.1 baseline.") from error
            base = clone_repo_at_commit(str(repo.resolve()), BASELINE, temp / "baseline")
            run_git(["apply", "--", str(patch_path)], base)
            patches = []
            for filename in files:
                original = subprocess.check_output(["git", "show", f"HEAD:{filename}"], cwd=base)
                original_file = temp / "original"
                original_file.write_bytes(original)
                target_file = repo / filename
                merged = subprocess.run(
                    ["git", "merge-file", "-p", "--", str(target_file), str(original_file), str(base / filename)],
                    capture_output=True, timeout=30,
                )
                if merged.returncode:
                    raise ValueError(f"The reference patch conflicts in {filename} on this Click release.")
                text = merged.stdout.decode("utf-8").replace("\r\n", "\n")
                patches.append(file_patch(filename, target_file.read_text(encoding="utf-8"), text))
            adapted = "".join(patches)
            if not adapted:
                raise ValueError("The reference change is already present on this Click release.")
            patch_path.write_text(adapted, encoding="utf-8", newline="\n")
            run_git(["apply", "--check", "--", str(patch_path)], repo)
            return TaskAssets(adapted, assets.feature_tests, assets.regression_tests)
    return assets
