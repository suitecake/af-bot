from __future__ import annotations

import logging
import os
import sys

import discord
from discord import app_commands
from dotenv import load_dotenv

from commands.rank import RankCommand
from commands.summarize import SummarizeCommand
from services.claude import ClaudeService

load_dotenv()

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)


def _check_env() -> None:
    required = ["DISCORD_BOT_TOKEN", "ANTHROPIC_API_KEY", "GUILD_ID"]
    missing = [var for var in required if not os.getenv(var)]
    if missing:
        for var in missing:
            logger.error("Missing required environment variable: %s", var)
        sys.exit(1)


def main() -> None:
    _check_env()
    token = os.environ["DISCORD_BOT_TOKEN"]
    api_key = os.environ["ANTHROPIC_API_KEY"]
    guild_id = os.environ["GUILD_ID"]

    guild = discord.Object(id=int(guild_id))
    claude = ClaudeService(api_key)

    intents = discord.Intents.default()

    client = discord.Client(intents=intents)
    tree = app_commands.CommandTree(client)

    # Register commands
    SummarizeCommand(tree, claude, guild)
    RankCommand(tree, claude, guild)

    @tree.command(name="help", description="How to use the summarizer bot", guild=guild)
    async def help_cmd(interaction: discord.Interaction) -> None:
        await interaction.response.send_message(
            "**Summarizer Bot**\n\n"
            "**`/summarize`** — Summarize a conversation. Provide `start_message` as a "
            "message link (right-click a message → Copy Message Link) or a raw message ID.\n\n"
            "**`/rank`** — Rank participants by any criterion. Provide `start_message` the "
            "same way, then set `criterion` to anything — e.g. *funniest*, *most persuasive*.\n\n"
            "To get a message link: right-click (or long-press) a message → **Copy Message Link**.",
            ephemeral=True,
        )

    @client.event
    async def on_ready() -> None:
        await tree.sync(guild=guild)
        logger.info("Logged in as %s — commands synced to guild %s", client.user, guild_id)

    @client.event
    async def on_close() -> None:
        await claude.close()

    client.run(token, log_handler=None)


if __name__ == "__main__":
    main()
