# LunchBot

Telegram bot for tracking office lunches, expenses, and payment queues across multiple workspaces (SaaS). Each Telegram group is one workspace.

## Stack
- Aiogram 3 (async FSM backed by Redis)
- SQLAlchemy async + asyncpg + PostgreSQL
- Alembic for migrations
- Redis (Upstash)
- Deploy: Railway / Docker

## Quickstart

```bash
cp .env.example .env
# fill BOT_TOKEN and URLs
docker compose up --build
```

The container runs `alembic upgrade head` then starts polling.

## Local dev (without Docker)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
alembic upgrade head
python -m lunchbot.bot
```

## Commands

| Command | Role | Description |
|---|---|---|
| `/start` | all | Greeting |
| `/join` | all | Join workspace (first joiner becomes leader) |
| `/newlunch` | leader | Start a new lunch session |
| `/restaurants` | leader | Manage restaurants and menus |
| `/profile` | all | Save Click / Payme details |
| `/stats` | all | Leaderboard (today / week / month) |
| `/queue` | all | Payment queue |
| `/members` | leader | Member list |
| `/cancel` | all | Cancel current FSM flow |
| `/help` | all | Help |

## Project layout

```
lunchbot/
├── bot.py              # Entry point
├── config.py
├── database/           # models, crud, connection
├── handlers/           # one file per command area
├── services/           # calculator, leaderboard, payment queue
├── keyboards/          # inline + callback data
├── middlewares/        # auth + throttle
├── utils/              # formatters, message constants
└── alembic/            # migrations
```

## Environment

```
BOT_TOKEN=
DATABASE_URL=postgresql+asyncpg://user:pass@host:5432/db
REDIS_URL=redis://...
LOG_LEVEL=INFO
```
