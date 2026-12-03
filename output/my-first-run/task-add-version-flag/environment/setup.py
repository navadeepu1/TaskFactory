"""Clone the pinned Click baseline and optionally install it in a fresh venv."""

import argparse
import os
import subprocess
import venv
from pathlib import Path

COMMIT = "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"
SOURCE = "https://github.com/pallets/click.git"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("--repo-source", default=SOURCE, help="Git URL or local Click clone")
    parser.add_argument("--venv", type=Path, help="Create a venv with Click and pytest")
    args = parser.parse_args()
    workspace = args.workspace.resolve()
    if workspace.exists() or (args.venv and args.venv.exists()):
        parser.error("Choose new paths for the workspace and venv")
    subprocess.run(["git", "clone", "--no-checkout", "--", args.repo_source, str(workspace)], check=True)
    subprocess.run(["git", "-c", "core.autocrlf=false", "checkout", "--detach", COMMIT], cwd=workspace, check=True)
    actual = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=workspace, text=True).strip()
    if actual != COMMIT:
        parser.error(f"Expected baseline {COMMIT}, found {actual}")
    if args.venv:
        venv.EnvBuilder(with_pip=True).create(args.venv)
        executable = "Scripts/python.exe" if os.name == "nt" else "bin/python"
        python = args.venv.resolve() / executable
        subprocess.run([str(python), "-m", "pip", "install", "-e", str(workspace), "pytest==8.3.4"], check=True)
        print(f"Python executable: {python}")


if __name__ == "__main__":
    main()
