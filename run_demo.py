"""Replay discovery, cross-release generation, and native Harbor trials."""

import argparse
import json
import subprocess
import sys
from pathlib import Path

from baseline import REPO_URL

ROOT = Path(__file__).resolve().parent


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--commit", default="8.5.0", help="Click tag or Git revision")
    parser.add_argument("--repo-source", default=REPO_URL, help="Git URL or a local Click clone")
    parser.add_argument("--output", type=Path, default=ROOT / "demo/replay")
    args = parser.parse_args()

    output = args.output.resolve()
    generated = []
    for name, selection in (("curated", ["--feature", "feat-001"]), ("discovered", ["--discover", "--discovery-limit", "2"])):
        destination = output / name
        code = subprocess.call([
            sys.executable, str(ROOT / "generate_tasks.py"), *selection,
            "--commit", args.commit, "--repo-source", args.repo_source,
            "--zip", "--output", str(destination),
        ])
        if code:
            return code
        reports = json.loads((destination / "validation-report.json").read_text(encoding="utf-8"))
        generated.extend(str(destination / report["task"]) for report in reports)

    return subprocess.call([
        sys.executable, str(ROOT / "harbor_local.py"), *generated,
        "--repo-source", args.repo_source, "--output", str(output / "harbor"),
    ])


if __name__ == "__main__":
    raise SystemExit(main())
