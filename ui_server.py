"""Serve a local browser UI for the Click coding-task factory."""

import json
import os
import subprocess
import sys
import threading
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parent
UI_ROOT = ROOT / "ui"
DEFAULT_REPO_SOURCE = "https://github.com/pallets/click.git"
REPORT_ROOTS = ("output", "demo", "submission")
MAX_REQUEST_SIZE = 1_000_000
JOBS = {}
JOBS_LOCK = threading.Lock()


def workspace_path(value: str | None, default: str) -> Path:
    if value is not None and not isinstance(value, str):
        raise ValueError("Workspace paths must be strings.")
    candidate = Path(value or default)
    if not candidate.is_absolute():
        candidate = ROOT / candidate
    resolved = candidate.resolve()
    try:
        resolved.relative_to(ROOT)
    except ValueError as error:
        raise ValueError("Choose a path inside the coding-task-factory folder.") from error
    return resolved


def _required_string(payload: dict, key: str, fallback: str) -> str:
    value = payload.get(key, fallback)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{key} must be a non-empty string.")
    return value.strip()


def build_generate_command(payload: dict) -> tuple[list[str], Path]:
    mode = payload.get("mode", "curated")
    modes = {"curated", "all", "discover", "submission", "analysis"}
    if not isinstance(mode, str) or mode not in modes:
        raise ValueError("Choose a supported generation mode.")

    default_output = {
        "curated": "output/ui-runs",
        "all": "output/ui-runs",
        "discover": "output/ui-discovery",
        "submission": "output/ui-submission",
        "analysis": "output/ui-analysis",
    }[mode]
    output = workspace_path(payload.get("output"), default_output)
    commit = _required_string(payload, "commit", "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1")
    repo_source = _required_string(payload, "repoSource", DEFAULT_REPO_SOURCE)
    author = _required_string(payload, "author", "Hackathon Team")
    namespace = _required_string(payload, "namespace", "coding-task-factory")

    args = [sys.executable, str(ROOT / "generate_tasks.py")]
    if mode == "curated":
        from generate_tasks import load_catalog

        catalog = load_catalog()
        selected = payload.get("features", [])
        if not isinstance(selected, list) or not selected:
            raise ValueError("Select at least one ready feature.")
        ready = {feature["id"] for feature in catalog["features"] if feature["status"] == "ready"}
        invalid = [feature for feature in selected if not isinstance(feature, str) or feature not in ready]
        if invalid:
            raise ValueError(f"These features are not available for generation: {', '.join(map(str, invalid))}.")
        for feature in dict.fromkeys(selected):
            args.extend(["--feature", feature])
    elif mode == "all":
        args.append("--all")
    elif mode == "discover":
        limit = payload.get("discoveryLimit", 3)
        if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 20:
            raise ValueError("Discovery limit must be a whole number from 1 to 20.")
        args.extend(["--discover", "--discovery-limit", str(limit)])
    elif mode == "submission":
        args.append("--submission")
    else:
        args.append("--analysis-only")

    args.extend([
        "--commit", commit,
        "--repo-source", repo_source,
        "--output", str(output),
        "--author", author,
        "--namespace", namespace,
    ])
    if payload.get("zip"):
        args.append("--zip")
    if payload.get("upstream"):
        args.append("--upstream")
    return args, output


def build_validation_command(payload: dict) -> tuple[list[str], Path]:
    selected = payload.get("tasks", [])
    if not isinstance(selected, list) or not selected:
        raise ValueError("Select at least one generated task package to validate.")
    task_paths = []
    for item in selected:
        if not isinstance(item, str):
            raise ValueError("Task package paths must be strings.")
        task = workspace_path(item, "")
        if not task.is_dir() or not (task / "task.toml").is_file():
            raise ValueError(f"Not a task package: {item}")
        task_paths.append(task)

    repo_source = _required_string(payload, "repoSource", DEFAULT_REPO_SOURCE)
    report = workspace_path(
        payload.get("report"),
        f"output/ui-runs/validation-{datetime.now().strftime('%Y%m%d-%H%M%S')}.json",
    )
    args = [sys.executable, str(ROOT / "validate.py")]
    args.extend(str(task) for task in task_paths)
    args.extend(["--repo-source", repo_source, "--report", str(report)])
    if payload.get("upstream"):
        args.append("--upstream")
    return args, report


def _selected_packages(payload: dict) -> list[Path]:
    selected = payload.get("tasks", [])
    if not isinstance(selected, list) or not selected:
        raise ValueError("Select at least one generated task package.")
    task_paths = []
    for item in selected:
        if not isinstance(item, str):
            raise ValueError("Task package paths must be strings.")
        task = workspace_path(item, "")
        if not task.is_dir() or not (task / "task.toml").is_file():
            raise ValueError(f"Not a task package: {item}")
        task_paths.append(task)
    if len({task.name for task in task_paths}) != len(task_paths):
        raise ValueError("Selected task packages must have distinct names.")
    return task_paths


def build_harbor_command(payload: dict) -> tuple[list[str], Path]:
    task_paths = _selected_packages(payload)
    repo_source = _required_string(payload, "repoSource", DEFAULT_REPO_SOURCE)
    output = workspace_path(payload.get("output"), "demo/ui-harbor-trials")
    args = [sys.executable, str(ROOT / "harbor_local.py")]
    args.extend(str(task) for task in task_paths)
    args.extend(["--repo-source", repo_source, "--output", str(output)])
    return args, output


def build_mutation_command(payload: dict) -> tuple[list[str], Path]:
    tasks = workspace_path(payload.get("tasks", "submission/tasks"), "submission/tasks")
    if not tasks.is_dir():
        raise ValueError(f"Submission task directory does not exist: {tasks.relative_to(ROOT)}")
    repo_source = _required_string(payload, "repoSource", DEFAULT_REPO_SOURCE)
    report = workspace_path(
        payload.get("report"),
        f"submission/evidence/ui-mutations-{datetime.now().strftime('%Y%m%d-%H%M%S')}.json",
    )
    args = [
        sys.executable, str(ROOT / "check_submission_mutations.py"), str(tasks),
        "--repo-source", repo_source, "--report", str(report),
    ]
    return args, report


def build_demo_command(payload: dict) -> tuple[list[str], Path]:
    commit = _required_string(payload, "commit", "8.5.0")
    repo_source = _required_string(payload, "repoSource", DEFAULT_REPO_SOURCE)
    output = workspace_path(payload.get("output"), "demo/ui-replay")
    args = [
        sys.executable, str(ROOT / "run_demo.py"),
        "--commit", commit, "--repo-source", repo_source, "--output", str(output),
    ]
    return args, output


def _summarize_report(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        return {"path": str(path.relative_to(ROOT)), "error": str(error)}
    reports = data if isinstance(data, list) else [data]
    tasks = []
    for report in reports:
        if not isinstance(report, dict):
            continue
        checks = report.get("checks", {})
        tasks.append({
            "task": report.get("task", "Unknown task"),
            "passed": report.get("passed") is True,
            "error": report.get("error"),
            "agent": report.get("agent"),
            "reward": report.get("reward"),
            "expectedReward": report.get("expected_reward"),
            "mutation": report.get("mutation"),
            "checks": {
                name: {
                    "status": check.get("status"),
                    "expectedOutcome": check.get("expected_outcome"),
                    "expectedOutcomeObserved": check.get("expected_outcome_observed"),
                    "passed": check.get("passed", 0),
                    "failed": check.get("failed", 0),
                    "errors": check.get("errors", 0),
                    "skipped": check.get("skipped", 0),
                }
                for name, check in checks.items()
                if isinstance(check, dict)
            } if isinstance(checks, dict) else {},
        })
    return {
        "path": str(path.relative_to(ROOT)),
        "kind": path.name.removesuffix(".json"),
        "passed": bool(tasks) and all(task["passed"] for task in tasks),
        "tasks": tasks,
    }


def _is_run_report(path: Path) -> bool:
    if path.name in {"validation-report.json", "harbor-report.json", "mutations.json"}:
        return True
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return False
    records = data if isinstance(data, list) else [data]
    return any(
        isinstance(record, dict) and "task" in record and "passed" in record
        and ("checks" in record or "agent" in record or "mutation" in record)
        for record in records
    )


def get_workspace_state() -> dict:
    from generate_tasks import load_catalog

    reports = []
    packages = []
    ignored = {".cache", "__pycache__", ".pytest_cache", "node_modules", ".venv", "venv"}
    for folder in REPORT_ROOTS:
        base = ROOT / folder
        if not base.is_dir():
            continue
        for current, dirs, files in os.walk(base):
            dirs[:] = [name for name in dirs if name not in ignored]
            current_path = Path(current)
            for filename in files:
                report_path = current_path / filename
                if filename.lower().endswith(".json") and _is_run_report(report_path):
                    reports.append(_summarize_report(report_path))
            if "task.toml" in files:
                packages.append({
                    "name": current_path.name,
                    "path": str(current_path.relative_to(ROOT)),
                })
    reports.sort(key=lambda item: item["path"], reverse=True)
    packages.sort(key=lambda item: item["path"])
    return {
        "features": load_catalog()["features"],
        "reports": reports[:100],
        "packages": packages[:200],
    }


def _start_job(label: str, args: list[str], output_path: Path) -> dict:
    job_id = uuid4().hex[:12]
    job = {
        "id": job_id,
        "label": label,
        "status": "queued",
        "logs": [],
        "exitCode": None,
        "outputPath": str(output_path.relative_to(ROOT)),
        "startedAt": datetime.now().astimezone().isoformat(timespec="seconds"),
    }
    with JOBS_LOCK:
        JOBS[job_id] = job

    def run() -> None:
        with JOBS_LOCK:
            job["status"] = "running"
        try:
            process = subprocess.Popen(
                args,
                cwd=ROOT,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1,
            )
        except OSError as error:
            with JOBS_LOCK:
                job["logs"].append(f"Could not start the task: {error}")
                job["status"] = "failed"
                job["exitCode"] = 1
            return

        assert process.stdout is not None
        for line in process.stdout:
            with JOBS_LOCK:
                job["logs"].append(line.rstrip("\r\n"))
                if len(job["logs"]) > 2000:
                    del job["logs"][:500]
        exit_code = process.wait()
        with JOBS_LOCK:
            job["exitCode"] = exit_code
            job["status"] = "completed" if exit_code == 0 else "failed"
            job["finishedAt"] = datetime.now().astimezone().isoformat(timespec="seconds")

    threading.Thread(target=run, name=f"factory-job-{job_id}", daemon=True).start()
    with JOBS_LOCK:
        return dict(job, logs=list(job["logs"]))


class FactoryUIHandler(BaseHTTPRequestHandler):
    server_version = "CodingTaskFactoryUI/1.0"

    def _send(self, status: int, content_type: str, body: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, status: int, value: dict) -> None:
        body = json.dumps(value, ensure_ascii=False).encode("utf-8")
        self._send(status, "application/json; charset=utf-8", body)

    def _read_json(self) -> dict:
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError as error:
            raise ValueError("Invalid request size.") from error
        if length < 1 or length > MAX_REQUEST_SIZE:
            raise ValueError("Request body must be between 1 byte and 1 MB.")
        try:
            value = json.loads(self.rfile.read(length))
        except (json.JSONDecodeError, UnicodeDecodeError) as error:
            raise ValueError("Request body must contain valid JSON.") from error
        if not isinstance(value, dict):
            raise ValueError("Request body must be a JSON object.")
        return value

    def do_GET(self) -> None:
        if self.path == "/api/state":
            self._send_json(200, get_workspace_state())
            return
        if self.path.startswith("/api/jobs/"):
            job_id = self.path.removeprefix("/api/jobs/")
            with JOBS_LOCK:
                job = JOBS.get(job_id)
                if job is not None:
                    job = dict(job, logs=list(job["logs"]))
            if job is None:
                self._send_json(404, {"error": "Job not found."})
            else:
                self._send_json(200, job)
            return

        static_files = {
            "/": ("index.html", "text/html; charset=utf-8"),
            "/app.js": ("app.js", "text/javascript; charset=utf-8"),
            "/styles.css": ("styles.css", "text/css; charset=utf-8"),
        }
        asset = static_files.get(self.path)
        if asset is None:
            self._send_json(404, {"error": "Not found."})
            return
        filename, content_type = asset
        self._send(200, content_type, (UI_ROOT / filename).read_bytes())

    def do_POST(self) -> None:
        try:
            payload = self._read_json()
            if self.path == "/api/generate":
                args, output = build_generate_command(payload)
                label = f"Generate: {payload.get('mode', 'curated')}"
            elif self.path == "/api/harbor":
                args, output = build_harbor_command(payload)
                label = "Run Harbor Oracle and Nop trials"
            elif self.path == "/api/mutations":
                args, output = build_mutation_command(payload)
                label = "Run submission mutation checks"
            elif self.path == "/api/replay":
                args, output = build_demo_command(payload)
                label = "Replay demo and Harbor trials"
            elif self.path == "/api/validate":
                args, output = build_validation_command(payload)
                label = "Validate selected packages"
            else:
                self._send_json(404, {"error": "Not found."})
                return
            self._send_json(202, _start_job(label, args, output))
        except ValueError as error:
            self._send_json(400, {"error": str(error)})

    def log_message(self, format: str, *args) -> None:
        print(f"[factory-ui] {self.address_string()} {format % args}")


def main() -> None:
    server = ThreadingHTTPServer(("127.0.0.1", 8765), FactoryUIHandler)
    print("Coding Task Factory UI is available at http://127.0.0.1:8765", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping the Coding Task Factory UI.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
