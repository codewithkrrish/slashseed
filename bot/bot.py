"""The bot class: cog loading, command sync, presence.

Slash commands only, so the privileged Message Content intent is
never requested. Server Members is on because /userinfo and the
moderation guards need real member objects, not just IDs.
"""

from __future__ import annotations

import logging

import discord
from discord.ext import commands

from .config import Settings
from .errors import on_app_command_error

log = logging.getLogger(__name__)

EXTENSIONS = ("bot.cogs.utility", "bot.cogs.moderation")


class SlashSeedBot(commands.Bot):
    def __init__(self, settings: Settings) -> None:
        intents = discord.Intents.default()
        intents.members = True
        # Deliberately NOT intents.message_content: no prefix commands.
        super().__init__(
            command_prefix=commands.when_mentioned,
            intents=intents,
            owner_ids=set(settings.owner_ids) or None,
            help_command=None,
        )
        self.settings = settings
        self.tree.on_error = on_app_command_error

    async def setup_hook(self) -> None:
        for extension in EXTENSIONS:
            await self.load_extension(extension)
            log.info("Loaded %s", extension)
        await self._sync_commands()

    async def _sync_commands(self) -> None:
        mode = self.settings.sync_mode
        if mode == "off":
            log.info("SYNC_MODE=off, skipping command sync")
            return
        if mode == "guild":
            guild = discord.Object(id=self.settings.dev_guild_id)
            # Copy global commands into the dev guild, then sync there:
            # changes appear instantly instead of within the hour.
            self.tree.copy_global_to(guild=guild)
            synced = await self.tree.sync(guild=guild)
            log.info(
                "Synced %d commands to dev guild %s (instant)",
                len(synced),
                self.settings.dev_guild_id,
            )
            return
        synced = await self.tree.sync()
        log.info(
            "Synced %d commands globally (can take up to an hour to appear)",
            len(synced),
        )

    async def on_ready(self) -> None:
        assert self.user is not None
        log.info("Logged in as %s (%s)", self.user, self.user.id)
        await self.change_presence(
            activity=discord.Activity(
                type=discord.ActivityType.listening,
                name=self.settings.status_text,
            )
        )
