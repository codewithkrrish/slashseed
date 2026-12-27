"""Environment-based settings, validated up front.

The whole point: if your .env is wrong, you find out in one readable
message listing every problem, not one crash at a time after login.
Nothing in here imports discord.py, so the tests run anywhere.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Mapping
from urllib.parse import urlencode

SYNC_MODES = ("guild", "global", "off")

# Permission bits the example cogs actually use. Kept as plain ints so
# the invite URL can be built (and tested) without discord.py loaded.
# If you delete the moderation cog, drop kick/ban/moderate/manage too.
PERMISSION_BITS = {
    "view_channel": 1 << 10,
    "send_messages": 1 << 11,
    "manage_messages": 1 << 13,
    "embed_links": 1 << 14,
    "read_message_history": 1 << 16,
    "manage_channels": 1 << 4,
    "kick_members": 1 << 1,
    "ban_members": 1 << 2,
    "moderate_members": 1 << 40,
}
DEFAULT_PERMISSIONS = sum(PERMISSION_BITS.values())

_TRUE = {"1", "true", "yes", "on"}
_FALSE = {"0", "false", "no", "off", ""}


class ConfigError(ValueError):
    """Raised with every config problem found, one per line."""

    def __init__(self, problems: list[str]) -> None:
        self.problems = problems
        super().__init__("\n".join(problems))


@dataclass(frozen=True)
class Settings:
    token: str
    client_id: int | None = None
    dev_guild_id: int | None = None
    sync_mode: str = "guild"
    log_level: str = "INFO"
    log_json: bool = False
    owner_ids: frozenset[int] = field(default_factory=frozenset)
    status_text: str = "/help"

    @property
    def masked_token(self) -> str:
        """Enough to recognise which token loaded, never the token."""
        if len(self.token) <= 8:
            return "********"
        return f"{self.token[:4]}...{self.token[-4:]}"


def _parse_id(raw: str, name: str, problems: list[str]) -> int | None:
    raw = raw.strip()
    if not raw:
        return None
    if not raw.isdigit():
        problems.append(f"{name} must be a numeric Discord ID, got {raw!r}")
        return None
    return int(raw)


def load_settings(env: Mapping[str, str] | None = None) -> Settings:
    """Build Settings from *env* (defaults to os.environ).

    Collects every problem before raising, so one fix pass in .env
    is usually enough.
    """
    env = os.environ if env is None else env
    problems: list[str] = []

    token = env.get("DISCORD_TOKEN", "").strip()
    if not token:
        problems.append(
            "DISCORD_TOKEN is missing. Copy .env.example to .env and "
            "paste the bot token from the Discord developer portal."
        )
    elif any(ch.isspace() for ch in token):
        problems.append(
            "DISCORD_TOKEN contains spaces - it was probably pasted with "
            "extra text around it. Paste only the token itself."
        )

    client_id = _parse_id(env.get("CLIENT_ID", ""), "CLIENT_ID", problems)
    dev_guild_id = _parse_id(env.get("DEV_GUILD_ID", ""), "DEV_GUILD_ID", problems)

    sync_mode = env.get("SYNC_MODE", "guild").strip().lower()
    if sync_mode not in SYNC_MODES:
        problems.append(
            f"SYNC_MODE must be one of {', '.join(SYNC_MODES)}, got {sync_mode!r}"
        )
    elif sync_mode == "guild" and dev_guild_id is None and not problems:
        problems.append(
            "SYNC_MODE=guild needs DEV_GUILD_ID set to your test server's "
            "ID (right-click the server icon with Developer Mode on, "
            "Copy Server ID). Guild sync is instant, which is why it is "
            "the default while developing."
        )

    log_level = env.get("LOG_LEVEL", "INFO").strip().upper()
    if log_level not in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}:
        problems.append(f"LOG_LEVEL {log_level!r} is not a standard log level")

    raw_json = env.get("LOG_JSON", "").strip().lower()
    if raw_json in _TRUE:
        log_json = True
    elif raw_json in _FALSE:
        log_json = False
    else:
        problems.append(f"LOG_JSON must be true or false, got {raw_json!r}")
        log_json = False

    owner_ids: set[int] = set()
    for chunk in env.get("OWNER_IDS", "").split(","):
        parsed = _parse_id(chunk, "OWNER_IDS", problems)
        if parsed is not None:
            owner_ids.add(parsed)

    if problems:
        raise ConfigError(problems)

    return Settings(
        token=token,
        client_id=client_id,
        dev_guild_id=dev_guild_id,
        sync_mode=sync_mode,
        log_level=log_level,
        log_json=log_json,
        owner_ids=frozenset(owner_ids),
        status_text=env.get("STATUS_TEXT", "/help").strip() or "/help",
    )


def invite_url(client_id: int, permissions: int = DEFAULT_PERMISSIONS) -> str:
    """OAuth invite link with the bot + applications.commands scopes.

    Forgetting the second scope is the classic reason a bot joins a
    server but its slash commands never show up.
    """
    query = urlencode(
        {
            "client_id": client_id,
            "permissions": permissions,
            "scope": "bot applications.commands",
        }
    )
    return f"https://discord.com/oauth2/authorize?{query}"
