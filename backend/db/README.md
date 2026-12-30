# db

- `database.py`: PostgreSQL storage (asyncpg) for prompts, scripts, messages and runs. Run events are stored as `jsonb`.
- `prompt_loader.py`: `await PromptLoader.load(prompt_id, **args)` returns the prompt with its `$placeholders` filled in. Unknown placeholders are left in place and logged.
- `import_prompts.py`: copies the prompts in `PROMPTS.md` into the database.

## PROMPTS.md

A local, gitignored file where you paste prompts. The table at the top is your own index; only the headings below it are imported:

```markdown
## 3 hook
Write five hooks for a video about $topic.
```

```sh
docker compose exec backend python -m db.import_prompts
```
