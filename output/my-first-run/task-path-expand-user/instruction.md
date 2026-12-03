# Expand home-directory paths in `click.Path`

Provide an opt-in `expand_user` setting for home-directory expansion when Click converts path inputs.

The workspace is a checkout of `pallets/click` at commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`. Use Python 3.10 or newer and follow the existing Click API conventions.

## Requirements

- Add keyword-only `expand_user: bool = False` to `click.Path`. Preserve the existing shape of `to_info_dict()`.
- When enabled, use the platform’s normal user-home expansion before existence checks, symlink resolution and `path_type` conversion.
- Keep the `allow_dash=True` behavior for `-` and preserve literal `~` when expansion is omitted.
- Support both string and `os.PathLike` inputs that `click.Path.convert` already accepts.
## Scope

- `src/click/types.py`

Preserve existing behaviors outside the requirements and keep the existing test expectations. Use the checkout's pytest suite for regression checks.
