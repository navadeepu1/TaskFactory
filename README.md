# Coding Task Factory (for `pallets/click`)

**Coding Task Factory** is a local workbench and command-line tool that **automatically creates, packages, and verifies coding tasks** for [`pallets/click`](https://github.com/pallets/click) (one of Python’s most widely used command-line interface libraries).

Instead of writing coding challenges, starter environments, reference solutions, and grading tests by hand, this software takes a real, pinned snapshot of Click and turns feature ideas into **complete, self-contained, test-verified task packages**. It works both through a **visual browser dashboard** and via **command-line scripts**, and runs 100% deterministically on your machine without needing any AI model to generate or grade tasks.

---

## Table of Contents

- [What Does This Project Do? (In Simple Terms)](#what-does-this-project-do-in-simple-terms)
- [Why Use This Software?](#why-use-this-software)
- [Overall Features & Capabilities](#overall-features--capabilities)
- [How the Project Maps to the Evaluation Criteria](#how-the-project-maps-to-the-evaluation-criteria)
- [Quick Start (Installation)](#quick-start-installation)
- [How to Use It](#how-to-use-it)
  - [Option 1: Use the Visual Browser UI (Recommended for Everyone)](#option-1-use-the-visual-browser-ui-recommended-for-everyone)
  - [Option 2: Use the Command Line (CLI)](#option-2-use-the-command-line-cli)
- [Feature Catalog (12 Built-in Blueprints)](#feature-catalog-12-built-in-blueprints)
- [What Is Inside a Generated Task Package?](#what-is-inside-a-generated-task-package)
- [How Automated Validation Works (The 4 Quality Gates)](#how-automated-validation-works-the-4-quality-gates)
- [Harbor Integration & Containerized Evaluation](#harbor-integration--containerized-evaluation)
- [Using an Extracted Task Package Manually](#using-an-extracted-task-package-manually)
- [Project File Structure](#project-file-structure)
- [Running the Factory's Own Tests](#running-the-factorys-own-tests)
- [Extending the Catalog with New Features](#extending-the-catalog-with-new-features)
- [Recorded Validation & Submission Evidence](#recorded-validation--submission-evidence)

---

## What Does This Project Do? (In Simple Terms)

Imagine you want to test whether a developer—or an AI coding agent—can safely add a new feature to a real open-source Python project. To set up one fair, repeatable coding task, you normally have to:

1. Pin the exact version of the repository (e.g., Click `8.5.1`).
2. Write clear instructions explaining what to build (`instruction.md`).
3. Write tests that **fail** before the feature is added and **pass** once it is implemented (`test_feature.py`).
4. Write regression tests to make sure existing behavior does not break (`test_regression.py`).
5. Create a proven reference solution (`reference.patch`) and confirm everything works end-to-end.

**Coding Task Factory automates that entire workflow.** With one click in the web UI or a single terminal command, it builds ready-to-run task folders (and `.zip` archives), checks them against a fresh Click checkout, and produces structured validation reports.

---

## Why Use This Software?

- **Benchmarking & Evaluating AI Coding Agents**: Produces Harbor `0.25.x` compatible task packages (and SWE-bench-style `fail_to_pass.json` / `pass_to_pass.json` manifests) so you can objectively score AI agents on real-world Python CLI code.
- **No Hand-Written Boilerplate or Flaky Grading**: Every task is generated deterministically using Python AST (Abstract Syntax Tree) inspection, Git, Jinja2 templates, and `pytest`. There is no LLM involved at generation or grading time.
- **Guaranteed Task Quality Before Publishing**: A task package is only published if its tests provably fail on the untouched codebase (confirming the feature is genuinely missing), pass after the reference patch is applied, and preserve existing Click behavior.
- **Works Across Multiple Click Releases**: Targets Click `8.5.1` (commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`) by default, and can automatically rebase or discover tasks on other tags/commits such as `8.5.0` or `8.4.2`.
- **Great for Hackathons, Training, & Reproducible Demos**: Anyone can launch the local UI, browse feature blueprints, generate exercises, inspect diffs/logs, or replay trials on their own laptop.

---

## Overall Features & Capabilities

### 1. Local Web Workbench (`ui_server.py`)
- Built purely with Python's standard library—no Node.js, npm, or external frontend services needed.
- Runs privately at `http://127.0.0.1:8765` with five workspace views:
  - **Overview**: Snapshot metrics (blueprints, ready tasks, generated packages, passing results) and recent run summaries.
  - **Feature Catalog**: Searchable, filterable library of all 12 blueprints with acceptance criteria, target files/symbols, and rationale.
  - **Build Tasks**: Guided launcher for all generation modes with live terminal log streaming.
  - **Validate Packages**: Select any generated packages and run the 4-gate validator, optional Harbor `nop`/`oracle` trials, or mutation checks.
  - **Run History**: Archive of saved validation, mutation, and Harbor trial JSON reports.

### 2. Three Task-Generation Modes
- **Curated Blueprints (`--feature` / `--all`)**: Builds tasks from vetted specifications in `features.json` (6 ready-to-generate tasks with curated patches and tests, plus 6 candidate blueprints).
- **Automatic AST Task Discovery (`--discover`)**: Scans Click's `examples/` commands using Python's `ast` module, identifies single-message CLI commands with static defaults and simple arguments, and automatically drafts new tasks (adding either `--output-format [text|json]` or `--repeat COUNT`) complete with instructions, patches, and tests.
- **5-Task Container Submission Mode (`--submission`)**: Scans a Click checkout to deterministically produce 5 distinct, Docker-ready tasks targeting five different CLI patterns:
  1. Constant-message command → `--output-format [text|json]`
  2. Argument-driven command → `--repeat COUNT` (range `1..5`)
  3. Nautical speed command → `--speed-unit [kn|km/h]` conversion
  4. Directory listing command → `--sort [name|reverse]`
  5. Environment variable command → `--redact` flag

### 3. Automated Quality & Robustness Checks
- **4-Gate Package Validation (`validate.py`)**: Checks schema compliance (`task.toml` schema `1.4`, required files, LF line endings) and runs `baseline_feature`, `baseline_regression`, `solution_feature`, and `solution_regression` checks on a fresh Git checkout.
- **Optional Full Upstream Suite (`--upstream`)**: Runs Click's standard upstream pytest suite (`tests/`) both before and after applying a task's reference patch.
- **Mutation Testing (`check_submission_mutations.py`)**: Intentionally injects bugs into reference solutions (e.g., using an incorrect unit conversion factor `speed / 2` instead of `speed / 1.852`, or ignoring reverse sort) to prove the generated tests actually catch flawed implementations.

### 4. Harbor `0.25.x` Native & Docker Support
- **Local Native Runner (`harbor_local.py` & `harbor_native.py`)**: Runs Harbor's `nop` (untouched baseline, expected reward `0`) and `oracle` (reference solution, expected reward `1`) agents directly with local Python and fresh Git checkouts—no Docker required.
- **Docker Container Ready**: Submission packages include a pinned `environment/Dockerfile` (`python:3.12-slim-bookworm`) so they also run inside official Docker-backed Harbor `0.25.0` trials.

### 5. Source Analysis, Cross-Release Adaptation & Packaging
- **Source Analysis (`--analysis-only`)**: Inspects target files, line numbers, function signatures, and auto-discovered candidates and saves them to `analysis.json`.
- **Cross-Release Patch Adaptation (`--commit`)**: Uses release-specific patches when available, or performs an automatic 3-way Git merge (`git merge-file`) to adapt patches to other Click versions.
- **Deterministic ZIP Export (`--zip`)**: Creates reproducible `.zip` archives with normalized POSIX file permissions (`0755` for `.sh` scripts, `0644` for other files).

---

## How the Project Maps to the Evaluation Criteria

The dashboard surfaces the same evidence so reviewers can verify the implementation directly. The percentages are the judging weights, not scores claimed by the project.

| Criterion | Weight | Verifiable project evidence |
|---|---:|---|
| Working Implementation | 25% | Six local UI/CLI workflows generate, inspect, validate, and replay task packages. |
| Accuracy & Validation | 25% | The four baseline/solution gates prove missing-feature detection, reference correctness, and regression safety; mutation and Harbor trials add independent checks. |
| Meaningful Variation | 20% | Twelve catalog blueprints span multiple feature categories, and submission mode generates five distinct CLI task patterns. |
| Originality & Engineering | 15% | AST-driven discovery, release-aware patch adaptation, deterministic packaging, and local operation without an LLM dependency. |
| Practical Impact & Clarity | 15% | Reusable task generation replaces repeated manual setup; each package includes instructions, tests, a reference patch, and a runnable environment. |

## Quick Start (Installation)

### Prerequisites
- **Python 3.10 or newer** (Python **3.12+** is required if you install the optional Harbor package).
- **Git** installed and available on your `PATH`.
- *(Optional)* **Docker Engine** if you want to run containerized Harbor trials directly with the `harbor` CLI.

### Install Dependencies

Run these commands from the project root directory:

```bash
python -m pip install -r requirements.txt
```

This installs:
- `Jinja2==3.1.6` (template rendering)
- `flit-core==3.12.0` (builds Click package metadata for isolated testing)
- `pytest==8.3.4` (test runner)
- `tomli==2.2.1` (for Python `< 3.11`)
- `colorama==0.4.6` (on Windows)

*(Optional)* To enable official Harbor `0.25.0` schema validation and native/Docker Harbor trial execution (requires Python 3.12+):

```bash
python -m pip install -r requirements-harbor.txt
```

> **Tip for offline or repeated runs:** This factory is Click-only. The repository source must be `pallets/click` or a local Click clone containing the selected task's pinned commit. The first run clones Click from GitHub; if you already have a compatible local clone, pass `--repo-source /path/to/local/click` (or enter it in the Web UI's **Click Repository Source** field) to avoid re-downloading. An unrelated repository will not contain the task baseline and is rejected with an actionable error.

---

## How to Use It

### Option 1: Use the Visual Browser UI (Recommended for Everyone)

1. Start the local web server from the project root:

   ```bash
   python ui_server.py
   ```

2. Open your web browser and go to:

   ```text
   http://127.0.0.1:8765
   ```

3. Use the left sidebar to navigate:
   - **Overview**: View workspace metrics and recent validation/trial reports.
   - **Feature catalog**: Search and inspect all 12 blueprints (`ready` vs `candidate`) and their exact requirements.
   - **Build tasks**: Pick a workflow (*Curated features*, *All ready features*, *Discover tasks*, *Submission set*, *Analyze baseline*, or *Replay local demo*), set your revision/output/author options, optionally check **Export ZIP archives** or **Run upstream suite**, and click **Start generation**. Live logs stream in a drawer at the bottom.
   - **Validate packages**: Select one or more generated packages to run the 4-gate validator, optional **Harbor Oracle/Nop trials**, or **Submission mutation checks**.
   - **Run history**: Inspect detailed pass/fail counts for all saved reports in `output/`, `demo/`, and `submission/`.

---

### Option 2: Use the Command Line (CLI)

#### 1. List all available feature blueprints
```bash
python generate_tasks.py --list
```

#### 2. Generate one or more curated tasks
Generate a single feature (`feat-001`) into `demo/` with a ZIP archive:
```bash
python generate_tasks.py --feature feat-001 --output demo --zip
```

Generate all 6 ready features at once:
```bash
python generate_tasks.py --all --output output --zip
```

*(If you omit selection flags like `--feature`, `--all`, `--discover`, or `--submission`, an interactive terminal prompt lets you type feature IDs, defaulting to `feat-001`.)*

#### 3. Auto-discover new tasks from Click's examples
Scan a Click checkout (e.g., tag `8.5.0`) and automatically draft up to 3 new tasks, validating each against Click's upstream suite too:
```bash
python generate_tasks.py --discover --discovery-limit 3 --commit 8.5.0 --output demo/new-tasks --zip --upstream
```

Generate the curated set against a different Click release (`8.5.0`):
```bash
python generate_tasks.py --all --commit 8.5.0 --output demo/release-tasks --zip --upstream
```

#### 4. Analyze Click without generating task packages
Export source locations, function signatures, requirements, and discovered candidates to `analysis.json`:
```bash
python generate_tasks.py --analysis-only --output demo/analysis
```

#### 5. Generate the 5-task container submission set & check mutations
```bash
python generate_tasks.py --submission --author TeraBot --output submission/tasks --zip
python check_submission_mutations.py submission/tasks
```

#### 6. Validate existing task packages
Validate a single package or an entire directory of packages and save a JSON report:
```bash
python validate.py demo/task-add-version-flag --report demo/recheck.json
python validate.py output --upstream --report output/recheck.json
```

#### 7. Replay the end-to-end local demo (requires `requirements-harbor.txt`)
Generates 1 curated task + 2 discovered tasks on Click `8.5.0`, then runs Harbor `nop` and `oracle` trials on each:
```bash
python run_demo.py --commit 8.5.0
```

Or run Harbor native trials directly on any generated package:
```bash
python harbor_local.py output/task-add-version-flag --output demo/harbor-recheck
```

#### Useful CLI Flags for `generate_tasks.py`
| Flag | Description | Default |
| :--- | :--- | :--- |
| `--feature <id>` | Select a ready feature ID (repeatable) | Interactive / `feat-001` |
| `--all` | Generate all 6 `ready` curated features | Off |
| `--discover` | Auto-discover tasks from `examples/*/*.py` | Off |
| `--discovery-limit <N>` | Max number of tasks to auto-discover | `3` |
| `--submission` | Generate the 5 varied container-ready submission tasks | Off |
| `--analysis-only` | Write `analysis.json` without generating packages | Off |
| `--list` | Print all 12 catalog features without cloning Click | Off |
| `--commit <sha-or-tag>` | Target Click Git commit SHA or tag | `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1` (`8.5.1`) |
| `--repo-source <url-or-path>` | GitHub URL or path to a local Click clone | `https://github.com/pallets/click.git` |
| `--output <dir>` | Output directory for packages and reports | `output/` (or `releases/`, `discovered/`, `submission/` subdirs) |
| `--author <name>` | Author metadata placed in `task.toml` | `Hackathon Team` |
| `--namespace <name>` | Task name prefix in `task.toml` | `coding-task-factory` |
| `--zip` | Create one `.zip` archive per generated task | Off |
| `--upstream` | Run Click's full `tests/` suite before and after each patch | Off |

---

## Feature Catalog (12 Built-in Blueprints)

The catalog in [`features.json`](features.json) defines 12 features for `pallets/click`: **6 `ready`** (fully implemented with reference patches and tests in `features/` and pre-generated in `output/`) and **6 `candidate`** blueprints ready to be implemented.

| ID | Slug | Title | Type | Difficulty | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `feat-001` | `add-version-flag` | Add an opt-in `--version` flag (`add_version_option=True`) | `cli_option` | Medium | **ready** |
| `feat-002` | `repo-status-command` | Add a `status` subcommand to the `repo` example | `subcommand` | Medium | **ready** |
| `feat-003` | `option-envvar-separator` | Configure a multi-value option’s `envvar_separator` | `option_improvement` | Medium | **ready** |
| `feat-004` | `path-expand-user` | Expand home-directory (`~`) paths via `expand_user` in `click.Path` | `option_improvement` | Medium | **ready** |
| `feat-005` | `group-help-heading` | Customize the group command heading (`commands_section_title`) | `help` | Medium | **ready** |
| `feat-006` | `echo-json` | Add a public `click.echo_json` helper | `helper` | Medium | **ready** |
| `feat-007` | `naval-quiet-flag` | Add a `--quiet` flag to `naval ship move` | `cli_option` | Easy | candidate |
| `feat-008` | `naval-ship-distance` | Add a naval `ship distance` subcommand | `subcommand` | Medium | candidate |
| `feat-009` | `repo-config-lookup` | Add `repo config get` to the `repo` example | `subcommand` | Medium | candidate |
| `feat-010` | `duration-parameter-type` | Add a `click.DURATION` parameter type (`s`, `m`, `h`) | `helper` | Medium | candidate |
| `feat-011` | `hidden-options-in-help` | Add an opt-in help view for hidden options | `help` | Medium | candidate |
| `feat-012` | `color-choice-aliases` | Support explicit aliases for `click.Choice` | `option_improvement` | Medium | candidate |

---

## What Is Inside a Generated Task Package?

Each generated folder (e.g., `output/task-add-version-flag/`) follows the **Harbor `0.25.x` task layout**:

```text
task-<slug>/
├── task.toml                   # Harbor 1.4 task metadata (author, baseline commit, timeout, resources)
├── instruction.md              # Clear problem description, requirements, and scope for the solver/agent
├── environment/
│   ├── setup.py                # Clones Click at the exact baseline commit & optionally creates a venv
│   └── Dockerfile              # (In --submission mode) Pinned Python 3.12-slim container image
├── solution/
│   ├── implementation.py       # Applies reference.patch after verifying the exact baseline commit
│   ├── reference.patch         # Unified Git diff implementing the feature
│   └── solve.sh                # POSIX entry point invoking implementation.py
└── tests/
    ├── verify.py               # Runs feature/regression suites, checks baselines, and writes reward scores
    ├── test.sh                 # POSIX entry point invoking verify.py for Harbor
    ├── pytest.ini              # Isolated pytest config (-p no:cacheprovider)
    ├── test_feature.py         # Tests verifying the new feature works as specified
    ├── test_regression.py      # Tests verifying existing Click behavior still passes
    ├── fail_to_pass.json       # (In --submission mode) Expected fail-to-pass test node IDs
    └── pass_to_pass.json       # (In --submission mode) Expected pass-to-pass + upstream test node IDs
```

---

## How Automated Validation Works (The 4 Quality Gates)

Whenever the factory generates or validates a package, it creates a fresh temporary Click checkout at the pinned commit and checks **all four gates** (blocking publication if any gate fails or if tests fail to collect):

1. **Baseline Feature (`baseline_feature`)**: Runs `test_feature.py` on the *untouched* Click baseline. **Must fail** (proving the tests actually detect that the feature is missing).
2. **Baseline Regression (`baseline_regression`)**: Runs `test_regression.py` on the *untouched* Click baseline. **Must pass** (proving existing behavior works before changes).
3. **Solution Feature (`solution_feature`)**: Applies `solution/reference.patch` and runs `test_feature.py`. **Must pass** (proving the reference solution implements the feature).
4. **Solution Regression (`solution_regression`)**: Runs `test_regression.py` after the patch. **Must pass** (proving the patch did not break existing behavior).

If `--upstream` is passed (or in `--submission` mode), Click's upstream `tests/` suite is also executed both before and after applying the patch.

### Grading & Rewards
- In standard packages: reward is `0` when the baseline check confirms missing feature + passing regressions, and `1` after the solution passes all tests.
- In `--submission` (container) packages: if any regression test fails, reward is `0.0`; otherwise, reward is the fraction of passing feature tests (`feature_passed / feature_total`). An execution or collection error leaves the reward unset.

---

## Harbor Integration & Containerized Evaluation

Packages follow the [Harbor 0.25.0 task format](https://github.com/harbor-framework/harbor/blob/v0.25.0/src/harbor/models/task/paths.py).

- **Native Harbor Trials (`harbor_local.py`)**: Uses [`harbor_native.py`](harbor_native.py) (`NativeTrialEnvironment`) to run Harbor's `nop` and `oracle` agents locally against fresh Git checkouts without Docker.
- **Docker Harbor Trials**: With Docker installed and Harbor `0.25.0`, you can run containerized trials directly on any `--submission` package:

  ```bash
  harbor run -p submission/tasks/task-aliases-push-output-format -a nop -k 1 -o submission/docker-evidence --no-delete -y
  harbor run -p submission/tasks/task-aliases-push-output-format -a oracle -k 1 -o submission/docker-evidence --no-delete -y
  ```

> **Security Note:** The local validator and native Harbor backend execute Python test and solution code directly on your machine. Run only trusted task packages and Click checkouts.

---

## Using an Extracted Task Package Manually

If you extract a generated `.zip` file (for example `task-add-version-flag.zip`), you can set up and test it standalone from the parent directory:

```bash
# 1. Clone the pinned Click checkout and create an isolated virtual environment
python task-add-version-flag/environment/setup.py click-work --venv click-venv

# Note: setup.py prints the exact Python path inside click-venv to use below
# (e.g. click-venv/bin/python on Linux/macOS or click-venv\Scripts\python.exe on Windows)

# 2. Verify the untouched baseline (exits 0 when regressions pass & feature is missing)
<venv-python> task-add-version-flag/tests/verify.py click-work --check-baseline

# 3. Apply the reference solution
<venv-python> task-add-version-flag/solution/implementation.py click-work

# 4. Verify the solution passes all feature and regression tests (exits 0)
<venv-python> task-add-version-flag/tests/verify.py click-work
```

Useful `verify.py` flags:
- `--suite feature` or `--suite regression` — run only one suite (useful to inspect raw baseline failures).
- `--reward <path>` — write the numeric reward score (`0` or `1`, or fractional in submission mode) to a file.
- `--junitxml <path>` — export a JUnit XML report.

---

## Project File Structure

```text
.
├── generate_tasks.py              # Main CLI to analyze, discover, generate, validate, and zip tasks
├── discovery.py                   # AST-based task discovery for Click examples
├── submission_discovery.py        # 5-rule deterministic discovery for container submission tasks
├── baseline.py                    # Git cloning, commit verification, and AST symbol inspection
├── reference.py                   # Patch loading, release overrides, and 3-way Git merge adaptation
├── validate.py                    # Validation CLI and JSON report writer
├── ui_server.py                   # Standard-library HTTP server powering the local web UI
├── harbor_local.py                # Runs Harbor 0.25.x Oracle & Nop trials locally
├── harbor_native.py               # Custom BaseEnvironment adapter for native Harbor trials
├── check_submission_mutations.py  # Verifies submission tests catch deliberately broken solutions
├── run_demo.py                    # End-to-end demo (curated + discovered + Harbor trials)
├── features.json                  # Catalog of 12 curated & candidate feature blueprints
├── requirements.txt               # Core dependencies (Jinja2, flit-core, pytest, tomli, colorama)
├── requirements-harbor.txt        # Optional Harbor 0.25.0 dependency
├── pytest.ini                     # Configures pytest for the factory's own unit tests
├── features/                      # Reference patches and tests for the 6 ready features (feat-001..006)
├── templates/                     # Jinja2 templates used to assemble task packages
├── validators/                    # Schema validator and 4-gate behavioral test validator
├── ui/                            # HTML, CSS, and vanilla JS frontend for the local workbench
├── tests/                         # Unit tests for the factory, discovery, and UI server
├── output/                        # Pre-generated curated task packages, ZIPs, and reports
├── submission/                    # Generated 5-task submission set and validation/Harbor/mutation evidence
└── demo/                          # Sample generated demo package and validation reports
```

---

## Running the Factory's Own Tests

To verify the factory scripts, discovery rules, schema validator, and UI command builders themselves:

```bash
pytest
```

This runs the unit tests in [`tests/`](tests/) (`test_discovery.py`, `test_factory.py`, and `test_ui_server.py`).

---

## Extending the Catalog with New Features

Want to add a new curated feature (or promote one of `feat-007` through `feat-012` from `candidate` to `ready`)?

1. Add or update the record in [`features.json`](features.json) with a unique `feat-NNN` ID, slug, target symbols, files in scope, success criteria, and regression ideas.
2. Create `features/<id>/` containing:
   - `reference.patch` (created from a fresh pinned Click checkout using `git diff`, saved as UTF-8 with LF line endings)
   - `test_feature.py`
   - `test_regression.py`
3. If another Click release needs a slightly different patch, add `features/<id>/releases/<full-commit-sha>.patch`.
4. Set `"status": "ready"` in `features.json`, then test generation into a scratch directory:
   ```bash
   python generate_tasks.py --feature <id> --output demo/test-new --upstream
   ```

---

## Recorded Validation & Submission Evidence

This repository includes saved verification artifacts from runs across Click `8.5.1` (`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`):

- **Native Validation Report**: [`submission/tasks/validation-report.json`](submission/tasks/validation-report.json) — confirms all 5 submission tasks pass baseline failure detection, regression checks, and Click's upstream pytest runs (`2,350 passed, 108 skipped, 1 xfailed`; 31,000 stress-marked tests deselected by Click's default [pyproject configuration](https://github.com/pallets/click/blob/8.5.1/pyproject.toml)).
- **Native Harbor Trials**: [`submission/evidence/harbor-native/harbor-report.json`](submission/evidence/harbor-native/harbor-report.json) — 10 trials (`nop` = `0.0`, `oracle` = `1.0`).
- **Docker Harbor 0.25.0 Matrix**: [`submission/evidence/harbor-docker-20261203-220715/matrix-report.json`](submission/evidence/harbor-docker-20261203-220715/matrix-report.json) — 10 Docker-backed trials (`nop` = `0.0`, `oracle` = `1.0` across all 5 tasks).
- **Mutation Checks**: [`submission/evidence/mutations.json`](submission/evidence/mutations.json) — confirms deliberately broken conversion (`0.0`) and sort (`0.5`) solutions are caught.
- **Additional Reference**: [Organizer's technical guide](https://docs.google.com/document/d/1dk_C057AJFQsL5UzmNZ1YoQB7AWSml7go0NUrX-UrCM/edit?tab=t.0#heading=h.alwe40qrso5m).
