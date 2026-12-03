# Configure a multi-value option’s environment delimiter

Add `envvar_separator` so a Click option can split a multi-value environment variable on a literal delimiter.

The workspace is a checkout of `pallets/click` at commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`. Use Python 3.10 or newer and follow the existing Click API conventions.

## Requirements

- Add keyword-only `envvar_separator: str | None = None` to `Option` and `@click.option`. Reject an empty string or a non-string value with `ValueError`.
- For a multi-value option, split environment-sourced text using `str.split` with the literal separator, retaining whitespace and empty fields and allowing multi-character separators.
- Continue to group fixed-width `nargs` when `multiple=True`, use normal Click type conversion and prefer explicit CLI input over environment input.
- Leave scalar option values unchanged. Preserve the option type’s existing delimiter when the new setting is omitted.
## Scope

- `src/click/core.py`

Preserve existing behaviors outside the requirements and keep the existing test expectations. Use the checkout's pytest suite for regression checks.
