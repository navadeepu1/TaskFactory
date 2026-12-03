"""Git checkout and source inspection for the curated Click tasks."""

import ast
import re
import subprocess
from pathlib import Path

REPO_NAME = "pallets/click"
REPO_URL = "https://github.com/pallets/click.git"
RELEASE = "8.5.1"
BASELINE = "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"


def run_git(args: list[str], cwd: Path | None = None) -> str:
    result = subprocess.run(
        ["git", *args], cwd=cwd, text=True, encoding="utf-8", errors="replace",
        capture_output=True, timeout=120,
    )
    if result.returncode:
        raise ValueError(result.stderr.strip() or f"git {args[0]} failed")
    return result.stdout.strip()


def clone_repo_at_commit(repo_url: str, commit_hash: str, target_dir: Path) -> Path:
    options = ["--no-checkout"]
    if repo_url == REPO_URL and commit_hash in {BASELINE, RELEASE}:
        options.extend(["--depth", "1", "--branch", RELEASE])
    run_git(["clone", *options, "--", repo_url, str(target_dir.resolve())])
    try:
        revision = run_git(
            ["rev-parse", "--verify", "--end-of-options", f"{commit_hash}^{{commit}}"],
            target_dir,
        )
    except ValueError as error:
        raise ValueError(
            f"Repository source {repo_url!r} does not contain requested commit {commit_hash!r}. "
            f"This task factory supports {REPO_NAME} only; use {REPO_URL} or a local Click clone "
            "that contains this commit."
        ) from error
    if commit_hash in {BASELINE, RELEASE} and revision != BASELINE:
        raise ValueError(f"Click {RELEASE} must resolve to {BASELINE}, found {revision}")
    run_git(["-c", "core.autocrlf=false", "checkout", "--detach", revision], target_dir)
    if run_git(["rev-parse", "HEAD"], target_dir) != revision:
        raise ValueError("The Click checkout did not resolve to the requested commit")
    return target_dir


def inspect_symbol(repo_dir: Path, filename: str, symbol: str) -> dict:
    source = (repo_dir / filename).read_text(encoding="utf-8")
    body = ast.parse(source, filename=filename).body
    node = None
    for part in symbol.split("."):
        for statement in body:
            if isinstance(statement, ast.ImportFrom) and any(
                (alias.asname or alias.name) == part for alias in statement.names
            ):
                return {"path": filename, "symbol": symbol, "line": statement.lineno,
                        "signature": ast.unparse(statement)}
        node = next((child for child in body if getattr(child, "name", None) == part), None)
        if node is None:
            raise ValueError(f"{filename} has no symbol {symbol}")
        body = getattr(node, "body", ())
    assert node is not None
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        signature = f"{node.name}({ast.unparse(node.args)})"
    else:
        signature = node.name
    return {"path": filename, "symbol": symbol, "line": node.lineno, "signature": signature}


def checkout_release(repo: Path) -> str:
    if run_git(["rev-parse", "HEAD"], repo) == BASELINE:
        return RELEASE
    tags = run_git(["tag", "--points-at", "HEAD", "--sort=-version:refname"], repo).splitlines()
    return next((tag for tag in tags if re.fullmatch(r"\d+\.\d+\.\d+", tag)), "")
