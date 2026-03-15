from __future__ import annotations

import logging
from typing import TYPE_CHECKING

import discord
from discord import app_commands

from services.claude import ClaudeService
from utils.messages import build_thread_name, fetch_and_format_transcript, send_result, setup_command

if TYPE_CHECKING:
    from discord import Interaction

logger = logging.getLogger(__name__)


class RankCommand:
    def __init__(self, tree: app_commands.CommandTree, claude: ClaudeService, guild: discord.Object) -> None:
        self._claude = claude

        @tree.command(name="rank", description="Rank conversation participants by a criterion", guild=guild)
        @app_commands.describe(
            start_message="Link or ID of the message to start the ranking from",
            criterion="What to rank by, e.g. 'funniest', 'most persuasive' (optional — Claude will pick if omitted)",
        )
        async def rank(interaction: Interaction, start_message: str, criterion: str | None = None) -> None:
            await self._handle(interaction, start_message, criterion)

    async def _handle(self, interaction: Interaction, start_message: str, criterion: str | None) -> None:
        setup = await setup_command(interaction, start_message)
        if setup is None:
            return
        channel, ref_msg = setup

        try:
            result_pair = await fetch_and_format_transcript(
                interaction, channel, ref_msg, "Not enough messages to rank."
            )
            if result_pair is None:
                return
            messages, transcript = result_pair
            result = await self._claude.rank(transcript, criterion)
            thread_name = build_thread_name("Ranking", messages)
            criterion_label = criterion or "Claude's choice"
            header = (
                f"**{thread_name}**\n"
                f"Requested by {interaction.user.mention} · Criterion: {criterion_label} · "
                f"Starting from {ref_msg.jump_url}"
            )
            await send_result(interaction, header, result, thread_name)
        except discord.HTTPException:
            logger.exception("Discord error in /rank")
            await interaction.followup.send("Something went wrong, try again in a bit.", ephemeral=True)
        except Exception:
            logger.exception("Error in /rank")
            await interaction.followup.send("Something went wrong generating the ranking, try again in a bit.", ephemeral=True)
