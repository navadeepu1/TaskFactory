# Accept kilometers per hour for ship movement

Accept kilometers per hour for ship movement in the Click example.

The workspace is a checkout of `pallets/click` at commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`. Use Python 3.10 or newer and follow the existing Click API conventions.

## Requirements

- Add `--speed-unit [kn|km/h]`, defaulting to `kn`.
- When `km/h` is selected, interpret the existing integer speed as km/h and display the equivalent knots. Divide by 1.852 and format the converted speed with two decimal places.
- Keep the existing output for knot speeds and reject unsupported units as Click usage errors.
## Scope

- `examples/naval/naval.py`

Preserve existing behaviors outside the requirements and keep the existing test expectations. Use the checkout's pytest suite for regression checks.
