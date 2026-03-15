from __future__ import annotations

from anthropic import AsyncAnthropic

MODEL = "claude-sonnet-4-6"
MAX_TOKENS = 1024

SUMMARIZE_SYSTEM = (
    "You are a helpful assistant that summarizes Discord conversations. "
    "You'll receive a transcript of messages from a Discord channel. "
    "Provide a clear, concise summary that:\n"
    "- Identifies the main topics discussed\n"
    "- Notes any key disagreements or debates and who held which position\n"
    "- Highlights any decisions or conclusions reached\n"
    "- Keeps the summary proportional to the conversation length "
    "(short conversations get short summaries)\n\n"
    "Use participant names naturally."
)


RANK_SYSTEM = (
    "You are a Discord conversation analyst. You'll receive a transcript and optionally "
    "a criterion to rank participants by. If no criterion is provided, pick an interesting "
    "or amusing one that fits the conversation. Start your response with a line like "
    "'Criterion: <what you chose>' so the reader knows what you picked. "
    "Provide a ranked list from best to worst for the criterion. For each participant, "
    "give a 2-3 sentence justification referencing specific things they said. "
    "Be fair but have fun with it. If someone barely participated, note that."
)


class ClaudeService:
    def __init__(self, api_key: str) -> None:
        self._client = AsyncAnthropic(api_key=api_key)

    async def close(self) -> None:
        await self._client.close()

    async def _call(self, system: str, user_content: str) -> str:
        response = await self._client.messages.create(
            model=MODEL,
            max_tokens=MAX_TOKENS,
            system=system,
            messages=[{"role": "user", "content": user_content}],
        )
        return response.content[0].text

    async def summarize(self, transcript: str) -> str:
        return await self._call(SUMMARIZE_SYSTEM, transcript)

    async def rank(self, transcript: str, criterion: str | None) -> str:
        if criterion:
            user_content = f"Here is the transcript:\n\n{transcript}\n\nRank the participants by: {criterion}"
        else:
            user_content = f"Here is the transcript:\n\n{transcript}\n\nNo criterion was specified — pick an interesting one yourself."
        return await self._call(RANK_SYSTEM, user_content)
