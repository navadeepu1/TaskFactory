# Add a `status` subcommand to the repo example

Extend Click’s repo example with read-only output for the active repository home and configuration.

The workspace is a checkout of `pallets/click` at commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`. Use Python 3.10 or newer and follow the existing Click API conventions.

## Requirements

- Register `repo status` as a visible subcommand using the group’s current repository context.
- In text mode print the absolute home path as `Repository: <path>` on the first line, then `key=value` on separate lines in key order. For an empty configuration print only the home line.
- Support `--format [text|json]`, default `text`. Emit a JSON object with exactly `home` and `config` in JSON mode, with the final values from repeated `--config` arguments. Keep JSON on stdout and existing verbose diagnostics on stderr.
- Honor the group’s `--repo-home` option and `REPO_HOME` environment variable without creating or modifying files.
## Scope

- `examples/repo/repo.py`

Preserve existing behaviors outside the requirements and keep the existing test expectations. Use the checkout's pytest suite for regression checks.
