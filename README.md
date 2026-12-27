# slashseed

![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-2b2d31.svg)
![discord.py 2.x](https://img.shields.io/badge/discord.py-2.x-2b2d31.svg)
![License: MIT](https://img.shields.io/badge/license-MIT-b23a48.svg)

A discord.py starter that is slash commands only — no prefix commands,
no Message Content intent, none of the old `!command` plumbing.

Every bot I have started in the last year began with the same two
annoyances. First, command sync: I would add a command, restart, and
stare at Discord wondering why it was not there (global sync can take
an hour; nobody tells you that the first time). Second, the invite
link missing the `applications.commands` scope, so the bot joins the
server and its slash commands simply never exist. slashseed is the
starter I wish I had copied from instead: sync mode is one env var,
the invite URL is generated for you, and the example cogs show the
patterns I keep re-googling — autocomplete, cooldowns, context menus,
permission guards.

## Five-minute setup

You need Python 3.10+ and a bot application from the
[Discord developer portal](https://discord.com/developers/applications).
On the Bot page, turn on the **Server Members** intent. That is the
only privileged intent this needs — it never reads message content.

```bash
git clone https://github.com/codewithkrrish/slashseed.git
cd slashseed
pip install -r requirements.txt
cp .env.example .env
```

Fill in `.env`: your token, your application ID, and your test
server's ID (turn on Developer Mode in Discord settings, then
right-click the server icon > Copy Server ID). Then:

```bash
python run.py --check    # validates .env, connects to nothing
python run.py --invite   # prints a correct invite URL
python run.py            # go
```

Open the invite URL, add the bot to your test server, type `/`.
`/ping`, `/serverinfo`, `/userinfo`, `/roll` and friends are already
there. Right-click any member > Apps > **User info** works too.

## The sync thing, explained once

`SYNC_MODE` in `.env` controls how commands reach Discord:

| Mode | What happens | When |
| --- | --- | --- |
| `guild` | Commands sync to your dev server only, instantly | While developing (default) |
| `global` | Commands sync everywhere, up to an hour to appear | Production |
| `off` | No sync on startup | You sync manually, or nothing changed |

Develop in `guild`, flip to `global` when you ship. That one switch
is the difference between "my command is broken" and "oh, it was
never synced".

## What is in the box

- **Utility cog** — `/ping` (latency + uptime), `/about`,
  `/serverinfo`, `/userinfo`, `/avatar`, `/roll` with a cooldown,
  `/help` with an autocomplete topic picker, and a right-click
  **User info** context menu.
- **Moderation cog** — `/kick`, `/ban`, `/timeout`, `/slowmode`.
  Commands hide themselves from members without the permission,
  re-check at runtime anyway, and guard the role hierarchy with a
  plain-English explanation instead of a raw `Forbidden` traceback.
  Kick/ban DM the member first, best-effort.
- **Config that fails helpfully** — every `.env` problem is listed
  in one message before anything connects. `python run.py --check`
  shows what loaded, token masked.
- **One global error handler** — cooldowns, missing permissions and
  the rest become short ephemeral messages; tracebacks go to the
  log, not the channel.
- **Logging** — readable in a terminal, or `LOG_JSON=true` when a
  log collector is reading it.
- **Tests that need no token** — config validation, hierarchy rules
  and full cog loading run offline: `pip install -r
  requirements-dev.txt && pytest` (21 tests).

## Adding your own command

Make a cog in `bot/cogs/`, add its module name to `EXTENSIONS` in
`bot/bot.py`, restart. In `guild` sync mode the new command is in
your test server immediately. Copy the shape of `/roll` for options
with limits (`app_commands.Range`), `/help` for autocomplete, and
anything in the moderation cog for permission-gated commands.

## Docker

```bash
docker build -t slashseed .
docker run --env-file .env slashseed
```

No ports to expose — a Discord bot only makes outbound connections.
The image runs as `nobody`.

## Project structure

```
run.py                  entry point: start, --check, --invite
bot/
  bot.py                bot class, cog loading, sync modes
  config.py             .env parsing + validation, invite URL
  errors.py             global slash-command error handler
  logging_setup.py      plain or JSON logging
  permissions.py        role-hierarchy + formatting helpers
  cogs/
    utility.py          ping, info, roll, help, context menu
    moderation.py       kick, ban, timeout, slowmode
tests/                  offline pytest suite, no token needed
```

## Honest limitations

- No database. The moment you need per-server settings or warnings
  history, add one (SQLite is plenty to start) — I left it out
  rather than guess your schema.
- Single process, no sharding. Fine until your bot is in a few
  thousand servers, at which point you have nicer problems.
- The moderation cog is a starting point, not a full mod suite:
  no warn system, no mod-log channel, no appeal flow.
- `/userinfo` and the moderation guards need the Server Members
  intent. If Discord ever makes you justify it at scale, that is
  the trade-off you accepted for real member objects.

## License

MIT — see [LICENSE](LICENSE). Build your bot on it, rename it,
ship it.

Made by [Krrish](https://github.com/codewithkrrish) ·
[Instagram @espreesio](https://www.instagram.com/espreesio)
