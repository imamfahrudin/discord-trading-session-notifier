# Discord Trading Session Notifier

This project is a simple Python script that sends notifications to Discord channels about the start of trading sessions in different timezones.

## Features

*   Sends notifications to multiple Discord servers via webhooks.
*   Supports multiple trading sessions with configurable timezones and colors.
*   Automatically syncs session times based on DST.
*   Loads server configurations from a `.env` file.

## Requirements

*   Python 3.9+
*   The following Python packages:
    *   `requests`
    *   `apscheduler`
    *   `python-dotenv`
    *   `pytz`

## Installation

1.  Clone the repository:

    ```bash
    git clone https://github.com/imamfahrudin/discord-trading-session-notifier.git
    cd discord-trading-session-notifier
    ```

2.  Install the dependencies:

    ```bash
    pip install -r requirements.txt
    ```

3.  Configure the `.env` file:

    *   Create a `.env` file in the project root.
    *   Add your server configurations in the following format:

        ```
        SERVER_1=webhook_url|name|icon_url|role_id
        SERVER_2=webhook_url|name|icon_url|role_id
        ...
        ```

        *   `webhook_url`: The Discord webhook URL for the server.
        *   `name`: The name of the bot (optional, defaults to "Trading Bot").
        *   `icon_url`: The URL of the bot's icon (optional, defaults to a default icon).
        *   `role_id`: The ID of the role to mention when a session starts (optional).

## Usage

1.  Run the script:

    ```bash
    python main.py
    ```

## Docker

This project includes a `Dockerfile` and `docker-compose.yml` for easy deployment with Docker.

1.  Build and run the Docker container:

    ```bash
    docker compose up --build -d
    ```

    This command will build the image (if changes are detected or if it's the first run) and start the container in detached mode.

## Configuration

The following environment variables can be configured in the `.env` file:

*   `SERVER_N`: Server configurations (see above).

## Session Configuration

The trading sessions are defined in the `SESSIONS` dictionary in [`main.py`](main.py). You can modify these to suit your needs. It is also possible to load the sessions from a `sessions.json` file. See [`main.py`](main.py) for details.

## Scheduling

The script uses `apscheduler` to schedule the following tasks:

*   Daily session sync at 06:00 UTC.
*   Session start notifications at the configured times.
