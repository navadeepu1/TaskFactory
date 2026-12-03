# Add an opt-in `--version` flag

Add `add_version_option=True` to Click commands and groups to show the installed Click version.

The workspace is a checkout of `pallets/click` at commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`. Use Python 3.10 or newer and follow the existing Click API conventions.

## Requirements

- Expose `add_version_option` on `Command` and through `@click.command` and `@click.group`. Default it to `False`.
- When enabled, `--version` prints `Click <installed version>` and exits with status 0 before required-argument validation or command callbacks.
- Include the flag in help. Preserve an explicit option or a configured help option using `--version`. Leave `click.version_option()` behavior unchanged.
- Apply the setting per command. A parent group’s setting does not enable it on child commands.
## Scope

- `src/click/core.py`

Preserve existing behaviors outside the requirements and keep the existing test expectations. Use the checkout's pytest suite for regression checks.
