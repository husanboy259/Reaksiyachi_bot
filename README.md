# 🔥 Reaksiyachi Bot

Production-oriented Telegram **reaction management bot**. It watches posts in
channels and groups you explicitly authorize, reacts **as the bot itself** using
the official Bot API `setMessageReaction` method, and exposes a web admin
dashboard with analytics and an audit trail.

> ⚠️ Scope and safety: this project only uses the official Telegram **Bot API**.
> It never asks for login codes, never stores personal-account session strings,
> and never automates reactions through personal accounts or fake engagement
> networks. The bot acts only in chats where it has been granted permission.

## Features

- 🔐 Admin-only commands with database-backed authorization.
- 📢 Channel and group registration with permission verification.
- 📡 New post detection (`channel_post` + forwarded posts in groups).
- 😀 Configurable reaction pool per chat (validated against Telegram's emoji set).
- 🤖 Multi-bot reactions: each configured bot adds one reaction to the same post.
- ✋ Manual approval flow and 🤖 automatic mode per chat.
- 🧾 Full reaction history and error logging.
- 📈 Analytics: totals, success rate, pending/failed/skipped breakdown.
- 🛠️ Bot-only management: no web dashboard, all actions via Telegram commands.
- 🌐 Uzbek / Russian / English bot UI.
- 🛡️ Rate limiting, duplicate prevention, secrets via `.env`, signed sessions.
- 🧪 40+ pytest tests running on async SQLite.

## Tech stack

| Layer | Technology |
| --- | --- |
| Language | Python 3.12+ |
| Telegram | aiogram 3 |
| Database | PostgreSQL + SQLAlchemy 2 (async) |
| Migrations | Alembic |
| Cache (optional) | Redis |
| Deployment | Docker Compose |
| Tests | pytest + pytest-asyncio |

## Project structure

```
app/
  bot/            # aiogram bot: handlers, keyboards, middlewares, entry point
  core/           # config, logging, security, i18n, constants
  database/       # models, repositories, migrations, session
  services/       # reaction, monitoring, analytics
  tests/          # pytest suite
  main.py         # FastAPI app + optional bot polling
docker-compose.yml
Dockerfile
alembic.ini
requirements.txt
.env.example
```

## Quick start (local)

```bash
python -m venv .venv
# Windows
.\.venv\Scripts\activate
# Linux/macOS
source .venv/bin/activate

pip install -r requirements-dev.txt
copy .env.example .env      # Windows
# cp .env.example .env      # Linux/macOS
```

Edit `.env` and set at minimum:

- `BOT_TOKEN` — from [@BotFather](https://t.me/BotFather), or `BOT_TOKENS` for multiple bots
- `ADMIN_IDS` — comma separated Telegram user IDs
- `DATABASE_URL` — PostgreSQL async DSN (SQLite also works locally)
- `SECRET_KEY` — long random string used by the security helpers

Create the schema (development shortcut):

```bash
python -c "import asyncio; from app.database.session import init_db; asyncio.run(init_db())"
```

Run the bot:

```bash
python -m app.main
# or
python -m app.bot
```

There is no web dashboard. Only a public `/healthz` endpoint remains for uptime checks.

## Docker

```bash
copy .env.example .env
docker compose up -d --build
```

`docker compose` starts PostgreSQL, Redis and the app. The schema is created on
startup; for production you can run migrations instead:

```bash
docker compose exec app alembic upgrade head
```

## Telegram setup

1. Create one or more bots with @BotFather and copy their tokens into `.env`
   as `BOT_TOKENS=token1,...,token10` (a single `BOT_TOKEN` still works). Send
   `/start` to the primary bot to see every configured bot username.
2. Add every bot to the target **channel** as an administrator with the ability
   to post messages.
3. Add every bot to the target **group** (administrator recommended). To receive
   forwarded posts in groups, either make a bot an admin or disable privacy mode
   via @BotFather.
4. In the bot, send `/register`, then the chat ID (`-100...`) or `@username`.
   The bot verifies that at least one configured bot can react before enabling
   monitoring.
5. Each bot can add only one reaction per post; N configured bots give up to N
   reactions on the same post. Bots rotate through `REACTION_VARIANTS` distinct
   emojis from the chat's reaction pool, so one post gets multiple reaction types.
6. Telegram groups identical emoji reactions in the UI, so 10 bots with 5 variants
   appear as 5 emoji counters, two bots per emoji (counts may differ if some bots
   lack permissions).

## Bot commands

| Command | Who | Description |
| --- | --- | --- |
| `/start` | everyone | Main menu |
| `/help` | everyone | Help |
| `/settings` | everyone | Language selection |
| `/stats` | everyone | Aggregated statistics |
| `/history` | everyone | Recent reactions |
| `/register` | active user | Connect a channel/group |
| `/react <emoji>` | active user | React to a replied message in a registered chat |
| `/approve \| /reject \| /retry <log_id>` | active user | Resolve a pending reaction |
| `/chats` | admin | List all registered chats |
| `/chat <id> mode <auto\|manual>` | admin | Set reaction mode |
| `/chat <id> monitor <on\|off>` | admin | Enable/disable monitoring |
| `/chat <id> active <on\|off>` | admin | Enable/disable a chat |
| `/chat <id> reactions <emoji...>` | admin | Replace the reaction pool |
| `/logs [status]` | admin | Recent reaction logs |
| `/users` | admin | List users |
| `/user <id> <admin\|active> <on\|off>` | admin | Change a user role/state |
| `/config <key> <value>` | admin | Save a key/value setting |
| `/configdel <key>` | admin | Delete a setting |

The admin-only **Admin panel** reply button opens an inline keyboard with
Chats, Logs, Users, Settings, Reactions and Commands shortcuts.

`auto` mode reacts immediately; `manual` mode queues a reaction and notifies the
owner/admins with **Approve / Reject / Retry** buttons. All management happens
inside Telegram — the web dashboard and JSON API have been removed.

## Database schema

`users`, `chats`, `reactions`, `reaction_logs`, `bot_settings`, `audit_logs`.

- `chats.telegram_id` is unique; duplicates are rejected.
- `reaction_logs` prevents reacting twice to the same message (only successful
  attempts block duplicates).
- `reactions` holds the per-chat emoji pool with weights.

## Migrations

```bash
alembic revision --autogenerate -m "describe change"
alembic upgrade head
```

The initial migration (`0001_initial`) creates the full schema.

## Testing

```bash
python -m pytest
```

Tests use in-memory async SQLite and a fake Telegram bot, so no network or
PostgreSQL is required. They cover repositories, reaction validation, monitoring
(auto/manual/duplicate), permission checks and bot management commands.

## Security notes

- Secrets only via environment variables (`.env` is git-ignored).
- Optional Fernet encryption helper for any secret stored at rest.
- Registration/reaction commands require an active database user; management
  commands additionally require `is_admin` or an ID from `ADMIN_IDS`.
- Rate limiting middleware protects against accidental Telegram flood control.
- Duplicate prevention avoids double reactions on the same message.
- `setMessageReaction` errors (including flood control) are logged with reasons.

## Environment variables

| Variable | Default | Notes |
| --- | --- | --- |
| `BOT_TOKEN` | — | Single BotFather token (fallback) |
| `BOT_TOKENS` | empty | Comma/semicolon/newline separated tokens for multi-bot reactions |
| `ADMIN_IDS` | — | Comma separated Telegram IDs |
| `DATABASE_URL` | local DSN | `postgresql+asyncpg://...` |
| `REDIS_URL` | empty | Optional cache |
| `SECRET_KEY` | dev value | Security helper signing |
| `ENCRYPTION_KEY` | derived | Fernet key for secrets at rest |
| `DEFAULT_LANGUAGE` | `uz` | `uz` / `ru` / `en` |
| `DEFAULT_REACTION_MODE` | `manual` | `manual` / `auto` |
| `REACTION_VARIANTS` | `5` | Distinct emoji types rotated across bots on one post |
| `LOG_LEVEL` | `INFO` | Logging verbosity |
| `SQL_ECHO` | `false` | Log SQL statements |
| `RUN_BOT` | `true` | Reserved for compatibility (bot always polls) |

> Run a single app replica; multiple workers would start multiple polling instances.

## Roadmap status

- [x] Phase 1 — Foundation: architecture, config, logging, DB, bot init
- [x] Phase 2 — Telegram integration: commands, admin auth, registration, permissions
- [x] Phase 3 — Reaction engine: detection, selection, `setMessageReaction`, approval
- [x] Phase 4 — Database system: models, repositories, audit
- [x] Phase 5 — Bot-only management: chats, logs, users, settings commands
- [x] Phase 6 — Security: admin checks, rate limiting, duplicate prevention
- [x] Phase 7 — Testing & deployment: pytest, Docker, migrations

Possible next steps: Redis-backed throttling, richer charts, per-chat analytics,
webhook mode, and granular role-based access.
