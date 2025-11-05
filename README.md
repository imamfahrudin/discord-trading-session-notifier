## Discord Trading Session Notifier

![license](https://img.shields.io/github/license/imamfahrudin/discord-trading-session-notifier)
![last commit](https://img.shields.io/github/last-commit/imamfahrudin/discord-trading-session-notifier)
![stars](https://img.shields.io/github/stars/imamfahrudin/discord-trading-session-notifier?style=social)
![python](https://img.shields.io/badge/python-3.9%2B-blue)

A small, lightweight Python notifier that posts messages to Discord via webhooks when trading sessions start across different timezones. Designed to be simple to configure and run (locally or in Docker).

Author: Mukhammad Imam Fahrudin

## Features

- Send notifications to multiple Discord servers via webhooks
- Support multiple trading sessions with configurable timezones and colors
- Automatically sync session times (handles DST)
- Load server configurations from a `.env` file

## Requirements

- Python 3.9+
- See `requirements.txt` for the required Python packages (requests, apscheduler, python-dotenv, pytz)

## Quickstart

1. Clone the repository:

```powershell
git clone https://github.com/imamfahrudin/discord-trading-session-notifier.git
cd discord-trading-session-notifier
```

2. Install dependencies:

```powershell
pip install -r requirements.txt
```

3. Create and configure `.env` (see Configuration below), then run:

```powershell
python main.py
```

## Docker

Build and run with Docker Compose:

```powershell
docker compose up --build -d
```

## Configuration

Create a `.env` file in the project root and add server lines in this format:

```
SERVER_1=webhook_url|name|icon_url|role_id
SERVER_2=webhook_url|name|icon_url|role_id
```

- `webhook_url`: The Discord webhook URL for the server
- `name`: Optional bot name (defaults to "Trading Bot")
- `icon_url`: Optional bot avatar URL
- `role_id`: Optional role ID to mention when a session starts

## Session configuration

Trading sessions are defined in the `SESSIONS` dictionary in `main.py`. You can edit them directly or extend the project to load from `sessions.json`.

## Scheduling

This project uses `apscheduler` to:

- Sync sessions daily (06:00 UTC)
- Post session start notifications at configured times

## License

This project is licensed under the MIT License — see the `LICENSE` file for details.

## Suggested commit messages

Here are a few suggested commit message prefixes and examples you can use:

- feat:  — Use for new features
    - Example: `feat: add badges and author to README`
- fix:  — Use for bug fixes
    - Example: `fix: correct environment variable parsing in README example`
- docs: — Documentation-only changes
    - Example: `docs: update README with license and usage instructions`
- chore: — Misc tasks (formatting, tooling)
    - Example: `chore: add LICENSE (MIT) and update README`

Recommended single-line commit message for this change:

`docs: add badges, author (Mukhammad Imam Fahrudin) and MIT license`

---

If you'd like I can also add a CODE_OF_CONDUCT, CONTRIBUTING guide, or a GitHub Actions CI badge next — tell me which you'd prefer.
