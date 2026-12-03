# Sort the directory listing on request

Sort the directory listing on request in the Click example.

The workspace is a checkout of `pallets/click` at commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`. Use Python 3.10 or newer and follow the existing Click API conventions.

## Requirements

- Add `--sort [name|reverse]`. Keep the filesystem enumeration order when omitted.
- For `name`, sort by case-folded name, then original name as the tie-breaker. Use the exact reverse ordering for `reverse`.
- Keep each entry on its own line and keep existing path handling.
## Scope

- `examples/completion/completion.py`

Preserve existing behaviors outside the requirements and keep the existing test expectations. Use the checkout's pytest suite for regression checks.
