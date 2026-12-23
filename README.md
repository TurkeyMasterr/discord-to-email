# discord-to-gmail

A Discord bot that emails every new post in one channel to your Gmail.

I use it for job posts. You can't add a bot to someone else's server, but you can **Follow** their announcement channels into your own. I follow job boards into one `#jobs` channel, and this bot turns each post into an email.

- Connects out to Discord, so no open ports.
- Remembers the last post it sent, catches up after downtime, and retries failed sends every 15 minutes.
- Only new posts. Edits, deletes and old history are ignored.

## Setup

1. **Discord bot:** create an app in the [Developer Portal](https://discord.com/developers/applications). Turn on Message Content Intent, give it only View Channels and Read Message History, and add it to your server.
2. **Sending Gmail:** use a separate account, not your main one, because an app password can open the whole mailbox. Turn on 2-Step Verification and create an [app password](https://myaccount.google.com/apppasswords).
3. **Config:** `cp .env.example bot.env`, fill it in (`KEY=value`, no quotes), then `chmod 600 bot.env`.

## Run

```sh
docker build -t discord-to-gmail .
docker run -d --name discord-to-gmail --restart unless-stopped \
  --env-file bot.env -v discord-to-gmail-data:/data discord-to-gmail
```

Keep the volume. Without it, the bot loses its place and skips posts made while it was down. A "no state file" warning on the first run is expected.
