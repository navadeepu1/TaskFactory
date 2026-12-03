"""Apply the reference patch to the supplied Click checkout."""

import argparse
import subprocess
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", nargs="?", type=Path, default=Path.cwd())
    workspace = parser.parse_args().workspace.resolve()
    patch = Path(__file__).with_name("reference.patch")
    commit = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=workspace, text=True
    ).strip()
    if commit != "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1":
        parser.error(f"Expected baseline cf19179e8e2fd54c601378cec9e0d21bb12b6fb1, found {commit}")
    subprocess.run(["git", "apply", "--", str(patch)], cwd=workspace, check=True)


if __name__ == "__main__":
    main()
