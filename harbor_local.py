"""Run Harbor's Oracle and Nop agents locally against trusted factory packages."""

import argparse
import asyncio
import json
import os
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from uuid import uuid4

from baseline import REPO_URL


async def run_trials(tasks, repo_source, output):
    os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
    from harbor.models.trial.config import AgentConfig, EnvironmentConfig, ResourceMode, TaskConfig, TrialConfig
    from harbor.trial.trial import Trial

    records = []
    for task in tasks:
        for agent, expected in (("nop", 0), ("oracle", 1)):
            configuration = TrialConfig(
                task=TaskConfig(path=task),
                trial_name=f"{task.name}-{agent}",
                trials_dir=output,
                agent=AgentConfig(name=agent),
                environment=EnvironmentConfig(
                    import_path="harbor_native:NativeTrialEnvironment",
                    kwargs={"repo_source": repo_source},
                    cpu_enforcement_policy=ResourceMode.IGNORE,
                    memory_enforcement_policy=ResourceMode.IGNORE,
                ),
            )
            trial = await Trial.create(configuration)
            outcome = await trial.run()
            score = outcome.verifier_result.rewards.get("reward") if outcome.verifier_result else None
            error = outcome.exception_info
            oracle_process_failed = agent == "oracle" and (trial.paths.agent_dir / "exit-code.txt").exists()
            passed = score == expected and error is None and not oracle_process_failed
            records.append({
                "task": task.name, "agent": agent, "expected_reward": expected, "reward": score,
                "passed": passed, "trial_dir": configuration.trial_name,
                "error": error.exception_message if error else ("Oracle solution failed" if oracle_process_failed else None),
            })
            print(f"{'PASS' if passed else 'FAIL'} {task.name} {agent} reward={score}", flush=True)
    return records


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tasks", nargs="+", type=Path, help="Package directories")
    parser.add_argument("--repo-source", default=REPO_URL, help="Git URL or local Click clone")
    parser.add_argument("--output", type=Path, default=Path("demo/harbor-trials"))
    args = parser.parse_args()
    try:
        harbor_version = version("harbor")
    except PackageNotFoundError:
        harbor_version = ""
    if not harbor_version.startswith("0.25."):
        parser.error("Install the pinned Harbor version from requirements-harbor.txt")
    tasks = [task.resolve() for task in args.tasks]
    if len({task.name for task in tasks}) != len(tasks):
        parser.error("Task directory names must be distinct within a run")
    for task in tasks:
        if not (task / "task.toml").is_file():
            parser.error(f"No task.toml in {task}")
    output = args.output.resolve()
    if output.exists():
        output = output / f"run-{uuid4().hex[:8]}"
    output.mkdir(parents=True)
    records = asyncio.run(run_trials(tasks, args.repo_source, output))
    report = output / "harbor-report.json"
    report.write_text(json.dumps(records, indent=2) + "\n", encoding="utf-8")
    print(report)
    return int(any(not record["passed"] for record in records))


if __name__ == "__main__":
    raise SystemExit(main())

