FROM python:3.13-slim

ENV PYTHONUNBUFFERED=1 \
STATE_PATH=/data/last_message_id

WORKDIR /jf_bot

RUN useradd --create-home bot && \
mkdir /data && \
chown bot /data

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY bot.py .

USER bot
VOLUME /data

CMD ["python", "bot.py"]
