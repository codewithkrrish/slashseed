"""Everyday slash commands, plus the patterns worth copying.

In here on purpose: an autocomplete parameter (/help), a cooldown
(/roll), optional member arguments defaulting to the caller, and a
right-click user context menu - the four things people usually go
hunting through docs for.
"""

from __future__ import annotations

import random
import time

import discord
from discord import app_commands
from discord.ext import commands

ACCENT = discord.Colour(0x2B2D31)

HELP_TOPICS = {
    "getting-started": "Invite the bot, then type / and pick a command. "
    "Commands marked server-only will not appear in DMs.",
    "moderation": "/kick, /ban, /timeout and /slowmode need the matching "
    "Discord permission and only work on members below your highest role.",
    "syncing": "New commands appear instantly in the dev guild "
    "(SYNC_MODE=guild) and within an hour everywhere else "
    "(SYNC_MODE=global).",
    "privacy": "This bot reads no message content. It only sees the "
    "options you type into a slash command.",
}


class Utility(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self.started_at = time.monotonic()
        # Context menus are not discovered from the cog automatically;
        # register it here and remove it again on unload.
        self.user_info_menu = app_commands.ContextMenu(
            name="User info", callback=self._user_info_menu
        )
        bot.tree.add_command(self.user_info_menu)

    async def cog_unload(self) -> None:
        self.bot.tree.remove_command(
            self.user_info_menu.name, type=self.user_info_menu.type
        )

    @app_commands.command(description="Check the bot is awake and how fast it is")
    async def ping(self, interaction: discord.Interaction) -> None:
        latency_ms = round(self.bot.latency * 1000)
        uptime = int(time.monotonic() - self.started_at)
        hours, rest = divmod(uptime, 3600)
        minutes, seconds = divmod(rest, 60)
        await interaction.response.send_message(
            f"Pong. Gateway latency {latency_ms} ms, "
            f"up {hours}h {minutes}m {seconds}s.",
            ephemeral=True,
        )

    @app_commands.command(description="What this bot is and where it came from")
    async def about(self, interaction: discord.Interaction) -> None:
        embed = discord.Embed(
            title="slashseed",
            description=(
                "A slash-command-only discord.py starter. Clone it, "
                "rename it, and build your commands on top."
            ),
            colour=ACCENT,
        )
        embed.add_field(
            name="Commands",
            value=f"{len(self.bot.tree.get_commands())} registered, "
            "type / to browse them",
            inline=False,
        )
        embed.add_field(
            name="Source",
            value="https://github.com/codewithkrrish/slashseed",
            inline=False,
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(description="Facts about this server")
    @app_commands.guild_only()
    async def serverinfo(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        assert guild is not None  # guild_only guarantees it
        embed = discord.Embed(title=guild.name, colour=ACCENT)
        if guild.icon:
            embed.set_thumbnail(url=guild.icon.url)
        embed.add_field(name="Members", value=str(guild.member_count))
        embed.add_field(name="Owner", value=f"<@{guild.owner_id}>")
        embed.add_field(
            name="Created", value=guild.created_at.strftime("%d %b %Y")
        )
        embed.add_field(name="Roles", value=str(len(guild.roles)))
        embed.add_field(name="Channels", value=str(len(guild.channels)))
        embed.add_field(name="Boost level", value=str(guild.premium_tier))
        await interaction.response.send_message(embed=embed)

    async def _send_user_info(
        self, interaction: discord.Interaction, member: discord.Member
    ) -> None:
        embed = discord.Embed(title=member.display_name, colour=ACCENT)
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.add_field(name="Username", value=str(member))
        embed.add_field(name="ID", value=str(member.id))
        embed.add_field(
            name="Account created",
            value=member.created_at.strftime("%d %b %Y"),
        )
        if member.joined_at:
            embed.add_field(
                name="Joined server",
                value=member.joined_at.strftime("%d %b %Y"),
            )
        roles = [r.mention for r in member.roles[1:]][-8:]
        embed.add_field(
            name="Roles", value=" ".join(roles) if roles else "None", inline=False
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(description="Show a member's profile card")
    @app_commands.guild_only()
    @app_commands.describe(member="Defaults to you")
    async def userinfo(
        self,
        interaction: discord.Interaction,
        member: discord.Member | None = None,
    ) -> None:
        target = member or interaction.user
        assert isinstance(target, discord.Member)
        await self._send_user_info(interaction, target)

    async def _user_info_menu(
        self, interaction: discord.Interaction, member: discord.Member
    ) -> None:
        await self._send_user_info(interaction, member)

    @app_commands.command(description="Get a member's avatar at full size")
    @app_commands.guild_only()
    @app_commands.describe(member="Defaults to you")
    async def avatar(
        self,
        interaction: discord.Interaction,
        member: discord.Member | None = None,
    ) -> None:
        target = member or interaction.user
        embed = discord.Embed(title=f"{target.display_name}'s avatar", colour=ACCENT)
        embed.set_image(url=target.display_avatar.replace(size=1024).url)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(description="Roll a die")
    @app_commands.describe(sides="How many sides, 2 to 1000")
    @app_commands.checks.cooldown(1, 5.0)
    async def roll(
        self,
        interaction: discord.Interaction,
        sides: app_commands.Range[int, 2, 1000] = 6,
    ) -> None:
        result = random.randint(1, sides)
        await interaction.response.send_message(
            f"{interaction.user.mention} rolled **{result}** on a d{sides}."
        )

    @app_commands.command(description="Short help on a topic")
    @app_commands.describe(topic="Start typing to see topics")
    async def help(
        self, interaction: discord.Interaction, topic: str | None = None
    ) -> None:
        if topic is None:
            lines = "\n".join(f"- `{name}`" for name in HELP_TOPICS)
            await interaction.response.send_message(
                f"Pick a topic:\n{lines}", ephemeral=True
            )
            return
        text = HELP_TOPICS.get(topic.lower())
        if text is None:
            await interaction.response.send_message(
                f"No help topic called {topic!r}. Try /help with no topic.",
                ephemeral=True,
            )
            return
        await interaction.response.send_message(text, ephemeral=True)

    @help.autocomplete("topic")
    async def _help_autocomplete(
        self, interaction: discord.Interaction, current: str
    ) -> list[app_commands.Choice[str]]:
        return [
            app_commands.Choice(name=name, value=name)
            for name in HELP_TOPICS
            if current.lower() in name
        ][:25]  # Discord caps autocomplete at 25 choices


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Utility(bot))
