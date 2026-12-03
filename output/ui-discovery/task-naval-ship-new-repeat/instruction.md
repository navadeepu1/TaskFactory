# Add a bounded repeat option to the naval example’s `new` command

Add a bounded repeat option to the naval example’s `new` command while preserving its default behavior.

The workspace is a checkout of `pallets/click` at commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`. Use Python 3.10 or newer and follow the existing Click API conventions.

## Requirements

- Add `--repeat COUNT` with a default of 1 and an inclusive range of 1 to 5.
- Print the existing message once per line exactly COUNT times. Reject invalid counts with a Click parameter error.
- Keep existing invocation and default output behavior.
## Scope

- `examples/naval/naval.py`

Preserve existing behaviors outside the requirements and keep the existing test expectations. Use the checkout's pytest suite for regression checks.
