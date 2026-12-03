# Customize the group command heading in help

Allow a Click group to choose the label for its list of subcommands in help output.

The workspace is a checkout of `pallets/click` at commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`. Use Python 3.10 or newer and follow the existing Click API conventions.

## Requirements

- Add keyword-only `commands_section_title: str | None = None` to `Group` and support it through `@click.group`.
- When a nonempty custom label is supplied, show it as the command section’s heading. With `None` or an empty string, retain the localized `Commands` heading.
- The label applies only to the group that sets it. Keep the existing ordering, hidden-command filtering and omission of the heading when there are no visible commands.
## Scope

- `src/click/core.py`

Preserve existing behaviors outside the requirements and keep the existing test expectations. Use the checkout's pytest suite for regression checks.
