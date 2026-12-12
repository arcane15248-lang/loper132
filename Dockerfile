FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Persist the bot identity (keypair + account database) on a mounted volume.
ENV BOT_DATA_DIR=/data \
    PORT=8080

VOLUME ["/data"]
EXPOSE 8080

CMD ["python", "bot.py"]
