# Add JSON output to the aliases example’s `push` command

Add JSON output to the aliases example’s `push` command while preserving its default behavior.

The workspace is a checkout of `pallets/click` at commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`. Use Python 3.10 or newer and follow the existing Click API conventions.

## Requirements

- Add `--output-format [text|json]` with `text` as its default.
- In JSON mode print exactly one object with a single string field named `message`. Use the same message as text output.
- Keep existing invocation and default output behavior.
## Scope

- `examples/aliases/aliases.py`

Preserve existing behaviors outside the requirements and keep the existing test expectations. Use the checkout's pytest suite for regression checks.
