"""One global error handler for every slash command.

Users see a short, honest message. The traceback goes to the log,
where it belongs - never into the channel.
"""

from __future__ import annotations

import logging

import discord
from discord import app_commands

from .permissions import format_duration, prettify_permission

log = logging.getLogger(__name__)

# One accent colour for every error embed, no emojis anywhere.
ERROR_COLOUR = discord.Colour(0xB23A48)


def describe_error(error: app_commands.AppCommandError) -> tuple[str, str]:
    """(title, description) a user can act on, for known error types."""
    if isinstance(error, app_commands.CommandOnCooldown):
        return (
            "Slow down a little",
            f"That command is on cooldown. Try again in "
            f"{format_duration(error.retry_after)}.",
        )
    if isinstance(error, app_commands.MissingPermissions):
        missing = ", ".join(prettify_permission(p) for p in error.missing_permissions)
        return (
            "You cannot use that here",
            f"You are missing the {missing} permission in this server.",
        )
    if isinstance(error, app_commands.BotMissingPermissions):
        missing = ", ".join(prettify_permission(p) for p in error.missing_permissions)
        return (
            "I am missing a permission",
            f"I need the {missing} permission to do that. A server "
            "admin can grant it in Server Settings > Roles.",
        )
    if isinstance(error, app_commands.NoPrivateMessage):
        return ("Server only", "That command only works inside a server.")
    if isinstance(error, app_commands.TransformerError):
        return (
            "I could not read that value",
            "One of the options did not parse. Check it and try again.",
        )
    if isinstance(error, app_commands.CheckFailure):
        return ("Not allowed", "You do not meet the requirements for that command.")
    return (
        "Something went wrong",
        "That command hit an unexpected error. It has been logged; "
        "try again in a moment.",
    )


async def on_app_command_error(
    interaction: discord.Interaction, error: app_commands.AppCommandError
) -> None:
    # CommandInvokeError wraps the real exception; unwrap for logging.
    original = getattr(error, "original", error)
    if isinstance(error, app_commands.CommandInvokeError):
        log.exception(
            "Command /%s failed",
            interaction.command.name if interaction.command else "?",
            exc_info=original,
        )
    title, description = describe_error(
        original if isinstance(original, app_commands.AppCommandError) else error
    )
    embed = discord.Embed(title=title, description=description, colour=ERROR_COLOUR)
    try:
        if interaction.response.is_done():
            await interaction.followup.send(embed=embed, ephemeral=True)
        else:
            await interaction.response.send_message(embed=embed, ephemeral=True)
    except discord.HTTPException:
        # The interaction token expired (3 seconds is short). Nothing
        # useful left to do for the user; the log already has it.
        log.warning("Could not deliver error message; interaction expired")
