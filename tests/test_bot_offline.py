"""Load the real bot and cogs without ever connecting to Discord.

SYNC_MODE=off keeps setup_hook away from the network; everything
else - extension loading, command registration, the context menu -
runs exactly as it would at startup.
"""

import asyncio

import discord
from discord import app_commands

from bot.bot import SlashSeedBot
from bot.config import Settings
from bot.errors import describe_error


def _loaded_bot() -> SlashSeedBot:
    settings = Settings(token="x.y.z", sync_mode="off")
    bot = SlashSeedBot(settings)
    asyncio.run(bot.setup_hook())
    return bot


def test_all_commands_register():
    bot = _loaded_bot()
    names = {cmd.name for cmd in bot.tree.get_commands()}
    assert names == {
        "ping",
        "about",
        "serverinfo",
        "userinfo",
        "avatar",
        "roll",
        "help",
        "kick",
        "ban",
        "timeout",
        "slowmode",
        "User info",  # the right-click context menu
    }


def test_moderation_commands_are_hidden_without_permissions():
    bot = _loaded_bot()
    kick = bot.tree.get_command("kick")
    assert kick is not None
    assert kick.default_permissions is not None
    assert kick.default_permissions.kick_members is True


def test_no_message_content_intent():
    bot = _loaded_bot()
    assert bot.intents.message_content is False
    assert bot.intents.members is True


def test_describe_cooldown_and_permissions():
    title, text = describe_error(app_commands.CommandOnCooldown(1, 90.0))
    assert title == "Slow down a little"
    assert "1 minute 30 seconds" in text

    title, text = describe_error(
        app_commands.MissingPermissions(["manage_messages"])
    )
    assert "Manage Messages" in text

    title, _ = describe_error(app_commands.NoPrivateMessage())
    assert title == "Server only"


def test_help_autocomplete_filters():
    bot = _loaded_bot()
    utility = bot.get_cog("Utility")
    assert utility is not None
    choices = asyncio.run(utility._help_autocomplete(None, "mod"))
    assert [c.value for c in choices] == ["moderation"]
    all_choices = asyncio.run(utility._help_autocomplete(None, ""))
    assert len(all_choices) == 4
    assert all(isinstance(c, app_commands.Choice) for c in all_choices)


def test_error_embed_colour_is_the_accent():
    from bot.errors import ERROR_COLOUR

    assert ERROR_COLOUR == discord.Colour(0xB23A48)
