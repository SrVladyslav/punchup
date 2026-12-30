# seed

Default prompts, one file each, named `<id>_<name>.md`. A file is copied into the database only if no prompt has that id yet, so edits made in the interface are kept.

`$name` in a prompt is filled in by the agent. The workflow currently passes `$topic` to the writer, and `$round` and `$max_rounds` to the reviewer.
