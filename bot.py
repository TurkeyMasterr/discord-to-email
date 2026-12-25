"""Forward each new post in one Discord channel to an email inbox over SMTP."""

import asyncio
import logging
import os
import smtplib
import sys
from email.message import EmailMessage
from pathlib import Path

import discord

log = logging.getLogger("jobs-bot")
POLL_SECONDS = 900  # also re-check every 15 minutes, in case a gateway event was missed


def env(name, default=None):
    value = os.environ.get(name, default)
    if not value:
        sys.exit(f"missing environment variable {name}")
    return value


def format_email(message, prefix):
    """Turn a Discord message into (subject, body). Crossposts often keep their text in embeds."""
    parts = (
        [message.content.strip()] if message.content and message.content.strip() else []
    )
    for embed in message.embeds:
        parts += [
            value.strip()
            for value in (embed.title, embed.description, embed.url)
            if value
        ]
        parts += [f"{field.name}: {field.value}" for field in embed.fields]
    text = "\n\n".join(parts) or "(no text)"
    first_line = next(line.strip() for line in text.splitlines() if line.strip())
    subject = f"{prefix} {first_line[:120]}"
    body = (
        f"From: {message.author.display_name}\n"
        f"Posted: {message.created_at:%Y-%m-%d %H:%M} UTC\n"
        f"Link: {message.jump_url}\n\n{text}\n"
    )
    return subject, body


def send_mail(mail, subject, body):
    """Send over SMTP with STARTTLS (port 587 style). Providers that only offer implicit TLS on 465 are not supported."""
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = mail["user"], mail["to"], subject
    msg.set_content(body)
    with smtplib.SMTP(mail["host"], mail["port"], timeout=30) as smtp:
        smtp.starttls()
        smtp.login(mail["user"], mail["password"])
        smtp.send_message(msg)


class JobsBot(discord.Client):
    def __init__(self, channel_id, state_path, mail, prefix):
        discord.VoiceClient.warn_nacl = discord.VoiceClient.warn_dave = (
            False  # no voice here
        )
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(intents=intents)
        self.channel_id, self.state_path, self.mail, self.prefix = (
            channel_id,
            state_path,
            mail,
            prefix,
        )
        self.lock = asyncio.Lock()

    def last_id(self):
        try:
            return int(self.state_path.read_text().strip())
        except (FileNotFoundError, ValueError):
            return None

    def save(self, message_id):
        tmp = self.state_path.with_suffix(".tmp")
        tmp.write_text(str(message_id))
        tmp.replace(self.state_path)

    async def setup_hook(self):
        self.loop.create_task(self.poll())

    async def on_ready(self):
        log.info("logged in as %s, watching channel %s", self.user, self.channel_id)
        await self.sync()

    async def on_message(self, message):
        if message.channel.id == self.channel_id:
            await self.sync()

    async def poll(self):
        await self.wait_until_ready()
        while not self.is_closed():
            await asyncio.sleep(POLL_SECONDS)
            try:
                await self.sync()
            except discord.HTTPException:
                log.exception("periodic check failed")

    async def sync(self):
        """Email every post after the last one sent, oldest first. Stops at the first failed send."""
        async with self.lock:
            channel = self.get_channel(self.channel_id) or await self.fetch_channel(
                self.channel_id
            )
            last = self.last_id()
            if (
                last is None
            ):  # first run: start from now instead of emailing the whole backlog
                newest = [m async for m in channel.history(limit=1)]
                self.save(newest[0].id if newest else 0)
                log.warning(
                    "no state file at %s, starting after message %s. Expected on the first run only. "
                    "If the bot ran before, the state was lost and posts made while it was down were skipped.",
                    self.state_path,
                    newest[0].id if newest else "none",
                )
                return
            async for message in channel.history(
                after=discord.Object(id=last), oldest_first=True, limit=None
            ):
                subject, body = format_email(message, self.prefix)
                try:
                    await asyncio.to_thread(send_mail, self.mail, subject, body)
                except (smtplib.SMTPException, OSError):
                    log.exception(
                        "could not email message %s, will retry later", message.id
                    )
                    return
                self.save(message.id)
                log.info("emailed %s: %s", message.id, subject)


def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        stream=sys.stdout,
    )
    user = env("SMTP_USER")
    port = env("SMTP_PORT", "587")
    if not port.isdigit():
        sys.exit(f"SMTP_PORT must be a number, got {port!r}")
    mail = {
        "host": env("SMTP_HOST", "smtp.gmail.com"),
        "port": int(port),
        "user": user,
        "password": env("SMTP_PASSWORD"),
        "to": env("MAIL_TO"),
    }
    if mail["to"].strip().lower() == user.strip().lower():
        log.warning(
            "MAIL_TO is the sending account. Use a separate account for SMTP_USER so its password can't open your main inbox."
        )
    bot = JobsBot(
        channel_id=int(env("CHANNEL_ID")),
        state_path=Path(env("STATE_PATH", "/data/last_message_id")),
        mail=mail,
        prefix=os.environ.get("SUBJECT_PREFIX", "[Unreal Source freelance]"),
    )
    bot.run(env("DISCORD_TOKEN"), log_handler=None)


if __name__ == "__main__":
    main()
