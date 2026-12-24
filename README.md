# discord-to-email

[![Build and Publish image](https://github.com/TurkeyMasterr/discord-to-email/actions/workflows/publish.yaml/badge.svg)](https://github.com/TurkeyMasterr/discord-to-email/actions/workflows/publish.yaml)

A Discord bot that emails every new post in one channel to your inbox.

I use it for job posts. You can't add a bot to someone else's server, but you can **Follow** their announcement channels into your own. I follow job boards into one `#jobs` channel, and this bot turns each post into an email.

- Connects out to Discord, so no open ports.
- Remembers the last post it sent, catches up after downtime, and retries failed sends every 15 minutes.
- Only new posts. Edits, deletes and old history are ignored.
- Works with any SMTP provider that supports STARTTLS on port 587. Defaults to Gmail.

## Setup

1. **Discord bot:** create an app in the [Developer Portal](https://discord.com/developers/applications). Turn on Message Content Intent, give it only View Channels and Read Message History, and add it to your server.
2. **Sending email account:** use a separate account, not your main one, because its password can open the whole mailbox. For Gmail, turn on 2-Step Verification and create an [app password](https://myaccount.google.com/apppasswords).
3. **Config:** `cp .env.example bot.env`, fill it in (`KEY=value`, no quotes), then `chmod 600 bot.env`.

| Variable | Required | What it is |
|---|---|---|
| `DISCORD_TOKEN` | yes | Your bot's token |
| `CHANNEL_ID` | yes | The channel to watch |
| `SMTP_USER` | yes | Sending account's address |
| `SMTP_PASSWORD` | yes | Its password or app password |
| `MAIL_TO` | yes | Where the emails go |
| `SMTP_HOST` | no | Default `smtp.gmail.com` |
| `SMTP_PORT` | no | Default `587` |
| `SUBJECT_PREFIX` | no | Text at the start of each subject |

## Run

Every push to `main` builds the image and publishes it to GHCR with GitHub Actions. To run it:

```sh
docker compose up -d
docker compose logs -f
```

`compose.yaml` pulls `ghcr.io/turkeymasterr/discord-to-email:latest`, reads `bot.env`, and keeps the bot's state in a named volume. To update, run `docker compose pull && docker compose up -d`.

Keep the volume. Without it, the bot loses its place and skips posts made while it was down. A "no state file" warning on the first run is expected.
