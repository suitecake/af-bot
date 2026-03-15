# Discord Conversation Summarizer Bot — Spec

## Overview

A small Discord bot for a private friend group server. The bot summarizes conversations and optionally ranks participants using the Anthropic API (Claude).

## Tech Stack

- **Language:** Python 3.11+
- **Discord library:** discord.py (latest stable, with app_commands for slash commands)
- **AI:** Anthropic Python SDK (`anthropic`)
- **Config:** Environment variables via a `.env` file (using `python-dotenv`)

## Project Structure

```
discord-summarizer/
├── bot.py              # Entry point — bot setup, event handlers, slash command registration
├── commands/
│   ├── __init__.py
│   ├── summarize.py    # /summarize command logic
│   └── rank.py         # /rank command logic
├── services/
│   ├── __init__.py
│   └── claude.py       # Anthropic API wrapper (summarize + rank prompts)
├── utils/
│   ├── __init__.py
│   ├── messages.py     # Helper to fetch and format Discord message history
│   └── cooldowns.py    # Per-user cooldown tracking
├── .env.example        # Template for required env vars
├── requirements.txt
└── README.md           # Setup instructions (how to create a Discord bot, get tokens, run the bot)
```

## Environment Variables (.env)

```
DISCORD_BOT_TOKEN=       # From Discord Developer Portal
ANTHROPIC_API_KEY=       # From Anthropic Console
GUILD_ID=                # The single server this bot runs on (for instant slash command sync)
```

## Commands

### /summarize

Summarizes the conversation from a given starting point to the present.

**How it works:**

1. The user provides a `start_message` — either a Discord message link (right-click → Copy Message Link) or a raw numeric message ID.
2. The bot fetches the referenced message, then retrieves all messages in the channel after it using `channel.history(after=referenced_message, oldest_first=True)`.
3. It formats the messages (see Message Formatting below) and sends them to the Anthropic API with a summarization prompt.
4. It posts the summary using the output behavior described below.

**If `start_message` cannot be parsed**, the bot responds with an ephemeral message: "Couldn't parse that as a message link or ID. Right-click a message → Copy Message Link, then paste it as `start_message`."

**Parameters:**
- `start_message` (string, required): A Discord message link or raw message ID indicating where the summary should start.

### /rank

Ranks conversation participants by a chosen criterion using AI.

**How it works:**

Same message-fetching mechanism as `/summarize` — the user provides `start_message` as a message link or ID.

**Parameters:**
- `start_message` (string, required): A Discord message link or raw message ID indicating where the ranking should start.
- `criterion` (string, optional): What to rank by. Freeform text input — the user can type anything, e.g. "persuasiveness", "funniest", "most unhinged", "best use of facts". If omitted, Claude picks an interesting or amusing criterion that fits the conversation and states what it chose at the top of its response.

**Output:** A ranked list of participants with short justifications for each ranking, posted using the same output behavior as `/summarize`.

### /help

A simple informational command (ephemeral response) that explains how to use `/summarize` and `/rank`, and how to obtain a message link.

## Output Behavior

Bot output should **never go directly into the main channel** — this avoids wall-of-text clutter and prevents summaries from contaminating future summaries (since `channel.history()` doesn't include thread messages).

**For longer responses (2000+ characters):**

- Send a header message into the channel as a followup (non-ephemeral). The header includes the thread name, the requesting user's mention, the criterion used (for `/rank`), and a jump link to the starting message.
- Create a **thread** off the header message.
- Name the thread descriptively based on the time range of the summarized messages, e.g. "Summary: Feb 28 2:30 PM – 4:15 PM" or "Ranking: Feb 28 2:30 PM – 4:15 PM".
- Post the summary/ranking inside the thread.

**For short responses (under 2000 characters):**

- Send the header and body together as a single followup message in the main channel.

## Message Formatting

Before sending to the API, format the fetched messages into a readable transcript:

```
[2025-02-28 14:32] alice: I think pineapple on pizza is great
[2025-02-28 14:33] bob: You're objectively wrong
[2025-02-28 14:33] charlie: Here we go again...
[2025-02-28 14:35] alice: Name one valid argument against it
```

- Use display names (not usernames or IDs). Resolve server display names via `guild.fetch_member()`, falling back to `msg.author.display_name`.
- Include timestamps so Claude can reference time gaps or pacing.
- Skip bot messages (don't include messages from bots in the transcript).
- If a message has attachments, note it as `[attachment: filename.ext]`.
- If a message is a reply, prefix it with `(replying to <name>)`.

## Anthropic API Usage

### Model

Use `claude-sonnet-4-6` — good balance of quality and cost for a casual bot.

### Summarize Prompt (system)

```
You are a helpful assistant that summarizes Discord conversations. You'll receive a transcript of messages from a Discord channel. Provide a clear, concise summary that:
- Identifies the main topics discussed
- Notes any key disagreements or debates and who held which position
- Highlights any decisions or conclusions reached
- Keeps the summary proportional to the conversation length (short conversations get short summaries)

Use participant names naturally.
```

### Rank Prompt (system)

```
You are a Discord conversation analyst. You'll receive a transcript and optionally a criterion to rank participants by. If no criterion is provided, pick an interesting or amusing one that fits the conversation. Start your response with a line like 'Criterion: <what you chose>' so the reader knows what you picked. Provide a ranked list from best to worst for the criterion. For each participant, give a 2-3 sentence justification referencing specific things they said. Be fair but have fun with it. If someone barely participated, note that.
```

### API Call Parameters

- `max_tokens`: 1024 (summaries shouldn't be essays)
- Handle the case where the transcript is too long for the context window: if the formatted transcript exceeds 120,000 characters, truncate from the middle with a note "[...older messages truncated...]" and keep the beginning and end.

## Error Handling

- **Unparseable `start_message`:** Ephemeral message explaining how to get a message link.
- **Too few messages:** If fewer than 3 messages are found after the starting message, respond with "Not enough messages to summarize." (or "...to rank.").
- **API errors:** Catch Anthropic API errors and respond with a generic "Something went wrong generating the summary, try again in a bit."
- **Discord errors:** Catch `discord.HTTPException` separately and respond with "Something went wrong, try again in a bit."
- **Rate limiting:** The bot is for a small server so this shouldn't be an issue, but add a simple per-user cooldown of 30 seconds between command uses (tracked in `utils/cooldowns.py` using an in-memory dict). The cooldown is checked and recorded before parsing — all command invocations (even ones that fail to parse) consume the cooldown.
- **Permissions:** The bot needs `Read Message History`, `Send Messages`, and `Create Public Threads` permissions in channels where it operates.

## Discord Bot Setup (for README.md)

The README should walk through:

1. Creating a bot application in the Discord Developer Portal
2. Enabling the `Message Content` privileged intent (required to read message content)
3. Generating an invite link with the right permissions (scopes: `bot`, `applications.commands`; permissions: `Read Message History`, `Send Messages`, `Create Public Threads`, `Send Messages in Threads`)
4. Adding the bot to the server
5. Setting up the `.env` file
6. Installing dependencies (`pip install -r requirements.txt`)
7. Running the bot (`python bot.py`)

