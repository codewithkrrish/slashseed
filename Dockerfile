FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY bot ./bot
COPY run.py .

# Run as nobody special; the bot needs no files at runtime.
USER nobody

# Pass config with --env-file .env (see README). No port to expose:
# a Discord bot only makes outbound connections.
CMD ["python", "run.py"]
