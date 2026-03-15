from __future__ import annotations

import asyncio
import math
import re
import discord
from datetime import datetime
from typing import TYPE_CHECKING

from utils.cooldowns import check_cooldown, touch_cooldown

if TYPE_CHECKING:
    from discord import Interaction

MAX_TRANSCRIPT_CHARS = 120_000
THREAD_THRESHOLD = 2000


async def fetch_messages(
    channel: discord.TextChannel,
    after: discord.Message,
) -> list[discord.Message]:
    """Fetch all messages in *channel* after *after*, oldest-first, skipping bots."""
    messages: list[discord.Message] = []
    async for msg in channel.history(after=after, oldest_first=True, limit=None):
        if not msg.author.bot:
            messages.append(msg)
    return messages


def format_transcript(
    messages: list[discord.Message],
    names: dict[int, str] | None = None,
) -> str:
    """Turn a list of Discord messages into a plain-text transcript for the AI.

    *names* maps user IDs to resolved server display names.  When provided,
    these take priority over the (often un-cached) ``msg.author`` attributes.
    """
    resolved_names = names or {}
    lines: list[str] = []
    for msg in messages:
        ts = msg.created_at.strftime("%Y-%m-%d %H:%M")
        name = resolved_names.get(msg.author.id) or msg.author.display_name

        parts: list[str] = []

        reply_ref = msg.reference and msg.reference.resolved
        if isinstance(reply_ref, discord.Message):
            reply_name = resolved_names.get(reply_ref.author.id) or reply_ref.author.display_name
            parts.append(f"(replying to {reply_name})")

        if msg.content:
            parts.append(msg.content)

        for att in msg.attachments:
            parts.append(f"[attachment: {att.filename}]")

        body = " ".join(parts) if parts else "[empty message]"
        lines.append(f"[{ts}] {name}: {body}")

    transcript = "\n".join(lines)
    return _truncate_if_needed(transcript)


def build_thread_name(label: str, messages: list[discord.Message]) -> str:
    """Return a thread name like 'Summary: Feb 28 2:30 PM – 4:15 PM'."""
    first: datetime = messages[0].created_at
    last: datetime = messages[-1].created_at
    start = first.strftime("%b %-d %-I:%M %p")
    end = last.strftime("%-I:%M %p") if first.date() == last.date() else last.strftime("%b %-d %-I:%M %p")
    return f"{label}: {start} – {end}"


def parse_message_link(text: str) -> int | None:
    """Extract a message ID from a Discord message link or a raw numeric ID.

    Accepts:
      - https://discord.com/channels/GUILD/CHANNEL/MESSAGE_ID
      - https://ptb.discord.com/channels/...
      - https://canary.discord.com/channels/...
      - A plain numeric message ID string
    Returns the message ID as an int, or None if not parseable.
    """
    match = re.search(r"/channels/\d+/\d+/(\d+)", text)
    if match:
        return int(match.group(1))
    stripped = text.strip()
    if stripped.isdigit():
        return int(stripped)
    return None


async def resolve_display_names(
    guild: discord.Guild,
    messages: list[discord.Message],
) -> dict[int, str]:
    """Resolve server display names for all unique message authors concurrently."""
    author_ids: set[int] = {msg.author.id for msg in messages}
    for msg in messages:
        ref = msg.reference and msg.reference.resolved
        if isinstance(ref, discord.Message):
            author_ids.add(ref.author.id)

    sem = asyncio.Semaphore(10)

    async def _resolve(uid: int) -> tuple[int, str] | None:
        try:
            member = guild.get_member(uid)
            if member is None:
                async with sem:
                    member = await guild.fetch_member(uid)
            return uid, member.display_name
        except discord.HTTPException:
            return None

    results = await asyncio.gather(*(_resolve(uid) for uid in author_ids))
    return dict(r for r in results if r is not None)


async def fetch_and_format_transcript(
    interaction: "Interaction",
    channel: discord.TextChannel,
    ref_msg: discord.Message,
    not_enough_msg: str,
) -> tuple[list[discord.Message], str] | None:
    """Fetch messages and format a transcript, or send an error and return None."""
    messages = await fetch_messages(channel, after=ref_msg)
    if len(messages) < 3:
        await interaction.followup.send(not_enough_msg, ephemeral=True)
        return None
    names = await resolve_display_names(channel.guild, messages)
    transcript = format_transcript(messages, names=names)
    return messages, transcript


async def send_result(
    interaction: Interaction,
    header: str,
    body: str,
    thread_name: str,
) -> None:
    """Send a command result: in a thread if long, as a followup message if short."""
    if len(body) >= THREAD_THRESHOLD:
        msg = await interaction.followup.send(header, wait=True)
        thread = await interaction.channel.create_thread(name=thread_name, message=msg)
        await thread.send(body)
    else:
        await interaction.followup.send(f"{header}\n\n{body}")


def _truncate_if_needed(transcript: str) -> str:
    if len(transcript) <= MAX_TRANSCRIPT_CHARS:
        return transcript

    half = MAX_TRANSCRIPT_CHARS // 2
    marker = "\n[...older messages truncated...]\n"
    return transcript[:half] + marker + transcript[-half:]


async def setup_command(
    interaction: Interaction,
    start_message: str,
) -> tuple[discord.TextChannel, discord.Message] | None:
    """Validate and set up a command invocation.

    Checks cooldown, parses the message link, validates the channel type,
    fetches the reference message, defers the interaction, and records the
    cooldown.  Returns ``(channel, ref_msg)`` on success, or ``None`` if an
    error response has already been sent.
    """
    remaining = check_cooldown(interaction.user.id)
    if remaining > 0:
        await interaction.response.send_message(
            f"Please wait {math.ceil(remaining)}s before using this command again.",
            ephemeral=True,
        )
        return None

    touch_cooldown(interaction.user.id)

    message_id = parse_message_link(start_message)
    if not message_id:
        await interaction.response.send_message(
            "Couldn't parse that as a message link or ID. "
            "Right-click a message → Copy Message Link, then paste it as `start_message`.",
            ephemeral=True,
        )
        return None

    channel = interaction.channel
    if not isinstance(channel, discord.TextChannel):
        await interaction.response.send_message(
            "This command can only be used in a text channel.",
            ephemeral=True,
        )
        return None

    try:
        ref_msg = await channel.fetch_message(message_id)
    except discord.NotFound:
        await interaction.response.send_message(
            "Couldn't find that message. Make sure it's in this channel.",
            ephemeral=True,
        )
        return None

    await interaction.response.defer()
    return channel, ref_msg
