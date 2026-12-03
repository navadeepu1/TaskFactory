# Add a public `click.echo_json` helper

Add a JSON output helper that routes structured data through Click’s existing output handling.

The workspace is a checkout of `pallets/click` at commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`. Use Python 3.10 or newer and follow the existing Click API conventions.

## Requirements

- Export `click.echo_json(value, *, file=None, err=False, indent=None, sort_keys=False)` from Click’s top-level package.
- Serialize with Python JSON, preserve Unicode characters, and write exactly one JSON document followed by a newline. Keep the serializer’s default layout unless indentation or key sorting is requested.
- Use Click’s stream rules for `file` and `err`, with an explicit file taking precedence. Raise `TypeError` before emitting any output if the value cannot be serialized.
## Scope

- `src/click/utils.py`
- `src/click/__init__.py`

Preserve existing behaviors outside the requirements and keep the existing test expectations. Use the checkout's pytest suite for regression checks.
