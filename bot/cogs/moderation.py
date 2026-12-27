"""Example moderation commands with the guards done properly.

Three layers, because each one alone has a hole:
1. default_permissions hides the command from members without the
   permission (but server admins can override that per-channel).
2. app_commands.checks.has_permissions re-checks at runtime.
3. The hierarchy guard stops a mod acting on someone at or above
   their own highest role, and explains the bot-role problem in
   plain words instead of a raw Forbidden error.
"""

from __future__ import annotations

import logging
from datetime import timedelta

import discord
from discord import app_commands
from discord.ext import commands

from ..permissions import format_duration, hierarchy_problem

log = logging.getLogger(__name__)

MAX_TIMEOUT_DAYS = 28  # Discord's own cap on timeouts
MAX_SLOWMODE_SECONDS = 21_600  # 6 hours, also Discord's cap


class Moderation(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    async def _guard(
        self, interaction: discord.Interaction, target: discord.Member
    ) -> bool:
        """Reply with the reason and return False if the action is barred."""
        guild = interaction.guild
        actor = interaction.user
        assert guild is not None and isinstance(actor, discord.Member)
        if target.id == actor.id:
            await interaction.response.send_message(
                "You cannot moderate yourself.", ephemeral=True
            )
            return False
        problem = hierarchy_problem(
            actor_top_role=actor.top_role.position,
            target_top_role=target.top_role.position,
            bot_top_role=guild.me.top_role.position,
            target_is_guild_owner=target.id == guild.owner_id,
            actor_is_guild_owner=actor.id == guild.owner_id,
        )
        if problem:
            await interaction.response.send_message(problem, ephemeral=True)
            return False
        return True

    async def _dm(self, target: discord.Member, text: str) -> None:
        # Best effort only: plenty of people have DMs closed, and that
        # must never block the moderation action itself.
        try:
            await target.send(text)
        except discord.HTTPException:
            log.info("Could not DM %s (DMs closed or blocked)", target.id)

    @app_commands.command(description="Kick a member from the server")
    @app_commands.guild_only()
    @app_commands.default_permissions(kick_members=True)
    @app_commands.checks.has_permissions(kick_members=True)
    @app_commands.checks.bot_has_permissions(kick_members=True)
    @app_commands.describe(member="Who to kick", reason="Shown in the audit log")
    async def kick(
        self,
        interaction: discord.Interaction,
        member: discord.Member,
        reason: str = "No reason given",
    ) -> None:
        if not await self._guard(interaction, member):
            return
        await self._dm(
            member,
            f"You were kicked from {interaction.guild.name}. Reason: {reason}",
        )
        await member.kick(reason=f"{interaction.user}: {reason}")
        await interaction.response.send_message(
            f"Kicked {member.mention}. Reason: {reason}", ephemeral=True
        )

    @app_commands.command(description="Ban a member from the server")
    @app_commands.guild_only()
    @app_commands.default_permissions(ban_members=True)
    @app_commands.checks.has_permissions(ban_members=True)
    @app_commands.checks.bot_has_permissions(ban_members=True)
    @app_commands.describe(
        member="Who to ban",
        reason="Shown in the audit log",
        delete_days="Days of their messages to delete, 0 to 7",
    )
    async def ban(
        self,
        interaction: discord.Interaction,
        member: discord.Member,
        reason: str = "No reason given",
        delete_days: app_commands.Range[int, 0, 7] = 0,
    ) -> None:
        if not await self._guard(interaction, member):
            return
        await self._dm(
            member,
            f"You were banned from {interaction.guild.name}. Reason: {reason}",
        )
        await member.ban(
            reason=f"{interaction.user}: {reason}",
            delete_message_days=delete_days,
        )
        await interaction.response.send_message(
            f"Banned {member.mention}. Reason: {reason}", ephemeral=True
        )

    @app_commands.command(description="Time a member out")
    @app_commands.guild_only()
    @app_commands.default_permissions(moderate_members=True)
    @app_commands.checks.has_permissions(moderate_members=True)
    @app_commands.checks.bot_has_permissions(moderate_members=True)
    @app_commands.describe(
        member="Who to time out",
        minutes="How long, in minutes (max 28 days)",
        reason="Shown in the audit log",
    )
    async def timeout(
        self,
        interaction: discord.Interaction,
        member: discord.Member,
        minutes: app_commands.Range[int, 1, MAX_TIMEOUT_DAYS * 24 * 60],
        reason: str = "No reason given",
    ) -> None:
        if not await self._guard(interaction, member):
            return
        await member.timeout(
            timedelta(minutes=minutes), reason=f"{interaction.user}: {reason}"
        )
        await interaction.response.send_message(
            f"{member.mention} is timed out for "
            f"{format_duration(minutes * 60)}. Reason: {reason}",
            ephemeral=True,
        )

    @app_commands.command(description="Set slowmode on this channel")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_channels=True)
    @app_commands.checks.has_permissions(manage_channels=True)
    @app_commands.checks.bot_has_permissions(manage_channels=True)
    @app_commands.describe(seconds="Delay between messages, 0 turns it off")
    async def slowmode(
        self,
        interaction: discord.Interaction,
        seconds: app_commands.Range[int, 0, MAX_SLOWMODE_SECONDS],
    ) -> None:
        channel = interaction.channel
        if not isinstance(channel, discord.TextChannel):
            await interaction.response.send_message(
                "Slowmode only applies to text channels.", ephemeral=True
            )
            return
        await channel.edit(slowmode_delay=seconds)
        if seconds == 0:
            text = "Slowmode is off in this channel."
        else:
            text = f"Slowmode set to {format_duration(seconds)} in this channel."
        await interaction.response.send_message(text, ephemeral=True)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Moderation(bot))
