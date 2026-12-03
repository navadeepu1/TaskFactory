"""Harbor 0.25.x environment adapter for trusted factory packages."""

import asyncio
import re
import shutil
import sys
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory

from harbor.environments.base import BaseEnvironment, ExecResult
from harbor.models.task.config import TaskOS

from baseline import REPO_URL, clone_repo_at_commit
from validators.schema_validator import validate_schema
from validators.test_validator import click_test_environment

ENTRY_POINTS = {
    "/solution/solve.sh": ("solution/implementation.py", "/logs/agent/oracle.txt"),
    "/tests/test.sh": ("tests/verify.py", "/logs/verifier/test-stdout.txt"),
}
REWARD_PATHS = "/logs/verifier/reward.txt /logs/verifier/reward.json"
WRAPPER_DIRECTORY = Path(__file__).resolve().parent / "templates"


class NativeTrialEnvironment(BaseEnvironment):
    """Run the factory's fixed solution and verifier commands via local Python."""

    def __init__(self, *args, repo_source: str = REPO_URL, **kwargs):
        self.repo_source = repo_source
        self._temp = None
        super().__init__(*args, **kwargs)

    @staticmethod
    def type() -> str:
        return "click-factory-native"

    def _validate_definition(self):
        if self.os != TaskOS.LINUX or self.task_env_config.docker_image:
            raise ValueError("Native trials require the factory's POSIX task entry points.")
        config, _ = validate_schema(self.environment_dir.parent)
        if config.get("steps") or config.get("artifacts") or config.get("solution", {}).get("env"):
            raise ValueError("Native trials support one factory task with standard entry points.")
        for path in ENTRY_POINTS:
            part = path.removeprefix("/")
            wrapper = self.environment_dir.parent / part
            template = WRAPPER_DIRECTORY / (Path(part).name + ".j2")
            if wrapper.read_text(encoding="utf-8") != template.read_text(encoding="utf-8"):
                raise ValueError(f"Unsupported custom entry point: {part}")
        self.commit = config["metadata"]["baseline_commit"]

    def local_path(self, guest_path) -> Path:
        path = PurePosixPath(guest_path)
        if not path.is_absolute() or any(part == ".." or ":" in part or "\\" in part for part in path.parts):
            raise ValueError(f"Invalid native trial path: {guest_path}")
        location = self.root.joinpath(*path.parts[1:]).resolve()
        if not location.is_relative_to(self.root):
            raise ValueError(f"Native trial path escapes the workspace: {guest_path}")
        return location

    async def start(self, force_build: bool):
        self._temp = TemporaryDirectory(prefix="click-harbor-")
        self.root = Path(self._temp.name).resolve()
        self.workspace = self.root / "workspace"
        await asyncio.to_thread(clone_repo_at_commit, self.repo_source, self.commit, self.workspace)
        self.python_env = await asyncio.to_thread(click_test_environment, self.workspace, self.root / "metadata", 120)
        await self.ensure_dirs(("/logs/agent", "/logs/verifier", "/logs/artifacts"))

    async def stop(self, delete: bool):
        if self._temp is not None:
            self._temp.cleanup()
            self._temp = None

    async def ensure_dirs(self, dirs, *, chmod=True):
        for directory in dirs:
            self.local_path(directory).mkdir(parents=True, exist_ok=True)
        return ExecResult(return_code=0)

    async def empty_dirs(self, dirs, *, chmod=True):
        for directory in dirs:
            target = self.local_path(directory)
            if target == self.root:
                raise ValueError("Cannot empty the native trial root")
            if target.exists():
                shutil.rmtree(target)
        return await self.ensure_dirs(dirs, chmod=chmod)

    async def upload_file(self, source_path, target_path):
        destination = self.local_path(target_path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source_path, destination)

    async def upload_dir(self, source_dir, target_dir):
        shutil.copytree(source_dir, self.local_path(target_dir), dirs_exist_ok=True)

    async def download_file(self, source_path, target_path):
        destination = Path(target_path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(self.local_path(source_path), destination)

    async def download_dir(self, source_dir, target_dir):
        shutil.copytree(self.local_path(source_dir), target_dir, dirs_exist_ok=True)

    async def is_dir(self, path, user=None):
        return self.local_path(path).is_dir()

    async def is_file(self, path, user=None):
        return self.local_path(path).is_file()

    async def exec(self, command, cwd=None, env=None, timeout_sec=None, user=None):
        if command == "pwd":
            return ExecResult(return_code=0, stdout="/workspace\n")
        if command == f"rm -f -- {REWARD_PATHS}":
            for name in REWARD_PATHS.split():
                self.local_path(name).unlink(missing_ok=True)
            return ExecResult(return_code=0)
        if command in {f"chmod +x {entry}" for entry in ENTRY_POINTS}:
            return ExecResult(return_code=0)

        match = re.fullmatch(r"\((/[^ ]+)\) > (/[^ ]+) 2>&1", command)
        if not match or match[1] not in ENTRY_POINTS or cwd not in (None, "/workspace"):
            raise ValueError(f"Unsupported Harbor command in the native backend: {command}")
        script, log = ENTRY_POINTS[match[1]]
        if match[2] != log:
            raise ValueError(f"Unexpected Harbor log path: {match[2]}")

        verifier = match[1] == "/tests/test.sh"
        args = [sys.executable, "-B", str(self.local_path("/" + script)), str(self.workspace)]
        reward = self.local_path("/logs/verifier/reward.txt")
        if verifier:
            args.extend(["--reward", str(reward)])
        process_env = {**self.python_env, **(self._merge_env(env) or {})}
        process_env["PYTHONPATH"] = self.python_env["PYTHONPATH"]
        process = await asyncio.create_subprocess_exec(
            *args, cwd=self.workspace, env=process_env,
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT,
        )
        try:
            output, _ = await asyncio.wait_for(process.communicate(), timeout=timeout_sec or 120)
        except (TimeoutError, asyncio.CancelledError):
            if process.returncode is None:
                process.kill()
                await process.wait()
            raise
        self.local_path(log).write_bytes(output)
        if verifier and process.returncode != 0:
            reward.unlink(missing_ok=True)
            raise RuntimeError(f"Verifier could not produce a valid score. See {log}.")
        return ExecResult(return_code=process.returncode, stdout=output.decode("utf-8", errors="replace"))

