# Autochess Slack Bot

A Slack bot for playing chess games within your workspace.

## Prerequisites

- Python 3.12+
- Poetry
- Slack workspace with admin permissions

## Setup

### 1. Install Dependencies

```bash
poetry install
```

### 2. Environment Configuration

Create a `.env` file:

```bash
SLACK_BOT_TOKEN=xoxb-your-bot-token-here
SLACK_SIGNING_SECRET=your-signing-secret-here
SLACK_APP_TOKEN=xapp-your-app-token-here
```

### 3. Set Up Slack App

These are the following bot token scopes your Slack bot needs permission for:
- `chat:write`
- `commands`
- `app_mentions:read`
- `channels:history`
- `groups:history`
- `links:read`
- `links:write`

## Running

```bash
poetry run autochess-bot
```

## Available Commands

- `/autochess help` - Show help
- `/autochess challenge @user` - Challenge player
- `/autochess move <game_id> <move>` - Make move
- `/autochess board <game_id>` - View board
- `/autochess games` - List active games
- `/autochess notation` - Show notation help
