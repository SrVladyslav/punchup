# punchup

A harness for script-writing agents. They draft, test against your brand, and ask you when they're stuck.

Today this is the first slice; brand testing and asking you are not built yet. A writer drafts, a reviewer tests the draft and can send it back up to twice, and a motion agent proposes motion ideas. Agents run on the Claude Agent SDK with your Claude subscription.

This is for personal, local use. Serving other people requires an API key, not a subscription.

## Run it

First time:

1. `claude setup-token`
2. Copy `.env.example` to `.env` and paste the token into `CLAUDE_CODE_OAUTH_TOKEN`.

Then:

```sh
docker compose up -d            # start
docker compose up -d --build    # start after changing dependencies or Dockerfiles
```

Open http://localhost:3000

## Stop and clean up

| Command | What it does |
| --- | --- |
| `docker compose logs -f` | Follow the logs |
| `docker compose stop` | Stop the containers |
| `docker compose down` | Remove the containers. **The database is kept** |
| `docker compose down -v --rmi local` | Also delete the images and **the whole database** |
| `docker builder prune -f` | Delete the build cache of **every** Docker project |
| `wsl --shutdown` | Give the memory back to Windows (vmmem). Stops Docker and **everything** in WSL |

Full clean-up, after backing up:

```sh
docker compose down -v --rmi local
docker builder prune -f
wsl --shutdown
```

## Database

PostgreSQL, in the `pgdata19` Docker volume.

```sh
sh scripts/db-backup.sh                    # copy it to backups/
sh scripts/db-restore.sh backups/<file>    # load a copy
docker compose exec postgres psql -U admin -d punchup   # query it
```

### See the tables

Open http://localhost:8080 (pgAdmin). The `punchup` server is already listed under **Servers**. It connects without asking for a password.

The tables are under `punchup` > Databases > `punchup` > Schemas > `public` > Tables. Right-click one and choose **View/Edit Data**.

From a desktop client (DBeaver, a VS Code extension) use host `127.0.0.1`, port `5432`, database `punchup`, user `admin`, password `admin`. Port 5432 is not a web page, so a browser cannot open it.

To add prompts from a file, see [db](backend/db/README.md).

## Without Docker for the app

```sh
docker compose up -d postgres
cd backend && uv run uvicorn app:create_app --factory --reload
cd frontend && npm install && npm run dev
```

This uses the Claude login already on your machine, so no token is needed.

## Folders

| Folder | Content |
| --- | --- |
| [backend](backend/README.md) | Litestar server, agents, workflows, storage |
| [frontend](frontend/README.md) | Vite and React interface |
| [scripts](scripts/README.md) | Tests, push, database backup and restore |
| [pgadmin](pgadmin/README.md) | Database viewer setup |
| [assets](assets/README.md) | Your private files, never committed |
