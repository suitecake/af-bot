# Discord Conversation Summarizer Bot

A Discord bot that summarizes conversations and ranks participants using Claude.

## Setup

### 1. Create a Discord Bot

1. Go to the [Discord Developer Portal](https://discord.com/developers/applications)
2. Click **New Application**, give it a name
3. Go to **Bot** → click **Add Bot**
4. Under **Privileged Gateway Intents**, enable **Message Content Intent**
5. Copy the bot token for later

### 2. Invite the Bot

1. Go to **OAuth2 → URL Generator**
2. Scopes: `bot`, `applications.commands`
3. Permissions: `Read Message History`, `Send Messages`, `Create Public Threads`, `Send Messages in Threads`
4. Open the generated URL in your browser and add the bot to your server

### 3. Get an Anthropic API Key

1. Go to the [Anthropic Console](https://console.anthropic.com/)
2. Create an API key

### 4. Configure Environment

```bash
cp .env.example .env
```

Fill in your `.env`:

```
DISCORD_BOT_TOKEN=your-discord-token
ANTHROPIC_API_KEY=your-anthropic-key
GUILD_ID=your-server-id
```

To get your Guild ID: enable Developer Mode in Discord settings, then right-click your server name and click **Copy Server ID**.

### 5. Install Dependencies

```bash
pip install -r requirements.txt
```

### 6. Run

```bash
python bot.py
```

## Usage

- **`/summarize`** — Provide a `start_message` (message link or ID) to summarize everything from that message to now.
- **`/rank`** — Provide a `start_message` and a `criterion` (e.g. `funniest`, `most persuasive`) to rank participants.
- **`/help`** — Shows usage instructions.
