"""Small pure helpers the moderation cog leans on.

Kept free of discord.py types (plain ints and strings) so the
role-hierarchy rules can be unit-tested without a live guild.
"""

from __future__ import annotations


def hierarchy_problem(
    *,
    actor_top_role: int,
    target_top_role: int,
    bot_top_role: int,
    target_is_guild_owner: bool = False,
    actor_is_guild_owner: bool = False,
) -> str | None:
    """Why *actor* cannot moderate *target*, or None if they can.

    Discord compares highest-role positions; equal is not enough, you
    must be strictly above. The guild owner outranks every role, and
    nobody can moderate the guild owner.
    """
    if target_is_guild_owner:
        return "That member owns the server, so nobody can moderate them."
    if not actor_is_guild_owner and actor_top_role <= target_top_role:
        return (
            "Their highest role is at or above yours, so Discord will "
            "not let you do that."
        )
    if bot_top_role <= target_top_role:
        return (
            "My highest role is at or below theirs. Move my role up in "
            "Server Settings > Roles and try again."
        )
    return None


def prettify_permission(name: str) -> str:
    """'manage_messages' -> 'Manage Messages' for user-facing text."""
    return name.replace("_", " ").title()


def format_duration(seconds: float) -> str:
    """Human cooldown/timeout text: '45 seconds', '2 minutes', '1 hour'."""
    total = max(0, round(seconds))
    if total < 60:
        return f"{total} second" + ("" if total == 1 else "s")
    minutes, secs = divmod(total, 60)
    if minutes < 60:
        text = f"{minutes} minute" + ("" if minutes == 1 else "s")
        if secs:
            text += f" {secs} second" + ("" if secs == 1 else "s")
        return text
    hours, minutes = divmod(minutes, 60)
    text = f"{hours} hour" + ("" if hours == 1 else "s")
    if minutes:
        text += f" {minutes} minute" + ("" if minutes == 1 else "s")
    return text
