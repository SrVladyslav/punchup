# flows

LlamaIndex workflows. The folder is not called `workflows` because that is the import name of the LlamaIndex package.

`script_workflow.py`: write, review (at most 2 revisions), motion.

Each workflow reports progress with `Activity` events, which the interface shows as-is. Every workflow needs its own test file in `tests/`.
