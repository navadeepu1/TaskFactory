# Redact values in the environment inspection example

Redact values in the environment inspection example in the Click example.

The workspace is a checkout of `pallets/click` at commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`. Use Python 3.10 or newer and follow the existing Click API conventions.

## Requirements

- Add a `--redact` flag that prints the existing environment-variable name line followed by `Value: [redacted]`.
- With `--redact`, skip reading the environment value. The command must still succeed if the variable is absent.
- Without the flag, keep the existing output for an available variable.
## Scope

- `examples/completion/completion.py`

Preserve existing behaviors outside the requirements and keep the existing test expectations. Use the checkout's pytest suite for regression checks.
