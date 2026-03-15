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


class SummarizeCommand:
    def __init__(self, tree: app_commands.CommandTree, claude: ClaudeService, guild: discord.Object) -> None:
        self._claude = claude

        @tree.command(name="summarize", description="Summarize the conversation from a starting message to now", guild=guild)
        @app_commands.describe(
            start_message="Link or ID of the message to start the summary from",
        )
        async def summarize(
            interaction: Interaction,
            start_message: str,
        ) -> None:
            await self._handle(interaction, start_message)

    async def _handle(
        self,
        interaction: Interaction,
        start_message: str,
    ) -> None:
        setup = await setup_command(interaction, start_message)
        if setup is None:
            return
        channel, ref_msg = setup

        try:
            result_pair = await fetch_and_format_transcript(
                interaction, channel, ref_msg, "Not enough messages to summarize."
            )
            if result_pair is None:
                return
            messages, transcript = result_pair
            summary = await self._claude.summarize(transcript)
            thread_name = build_thread_name("Summary", messages)
            header = (
                f"**{thread_name}**\n"
                f"Requested by {interaction.user.mention} · "
                f"Starting from {ref_msg.jump_url}"
            )
            await send_result(interaction, header, summary, thread_name)
        except discord.HTTPException:
            logger.exception("Discord error in /summarize")
            await interaction.followup.send("Something went wrong, try again in a bit.", ephemeral=True)
        except Exception:
            logger.exception("Error in /summarize")
            await interaction.followup.send("Something went wrong generating the summary, try again in a bit.", ephemeral=True)
