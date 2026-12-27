#!/usr/bin/env python3
"""Entry point.

    python run.py            start the bot
    python run.py --check    validate .env and exit (no connection)
    python run.py --invite   print the invite URL and exit
"""

from __future__ import annotations

import argparse
import sys

from bot.config import ConfigError, invite_url, load_settings
from bot.logging_setup import setup_logging


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="slashseed - discord.py slash bot")
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--check",
        action="store_true",
        help="validate configuration and exit without connecting",
    )
    group.add_argument(
        "--invite",
        action="store_true",
        help="print the OAuth invite URL (needs CLIENT_ID) and exit",
    )
    args = parser.parse_args(argv)

    try:
        from dotenv import load_dotenv

        load_dotenv()
    except ImportError:
        pass  # real environment variables work just as well

    try:
        settings = load_settings()
    except ConfigError as exc:
        print("Configuration problems:", file=sys.stderr)
        for problem in exc.problems:
            print(f"  - {problem}", file=sys.stderr)
        return 2

    if args.check:
        print(f"Token:      {settings.masked_token}")
        print(f"Client ID:  {settings.client_id or 'not set'}")
        print(f"Sync mode:  {settings.sync_mode}", end="")
        if settings.sync_mode == "guild":
            print(f" (dev guild {settings.dev_guild_id})")
        else:
            print()
        print(f"Log level:  {settings.log_level} (json={settings.log_json})")
        print("Configuration looks good.")
        return 0

    if args.invite:
        if settings.client_id is None:
            print(
                "Set CLIENT_ID in .env first (developer portal > "
                "your app > General Information > Application ID).",
                file=sys.stderr,
            )
            return 2
        print(invite_url(settings.client_id))
        return 0

    setup_logging(settings.log_level, json_logs=settings.log_json)

    # Imported late so --check works even before discord.py is installed.
    from bot.bot import SlashSeedBot

    bot = SlashSeedBot(settings)
    try:
        bot.run(settings.token, log_handler=None)
    except Exception as exc:  # login failures land here
        name = type(exc).__name__
        if name == "LoginFailure":
            print(
                "Discord rejected the token. Reset it in the developer "
                "portal and paste the new one into .env.",
                file=sys.stderr,
            )
            return 1
        if name == "PrivilegedIntentsRequired":
            print(
                "Enable the Server Members intent for your bot in the "
                "developer portal (Bot page), then run again.",
                file=sys.stderr,
            )
            return 1
        raise
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
