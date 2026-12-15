from dotenv import load_dotenv
import os
import requests
import logging

load_dotenv()
logger = logging.getLogger(__name__)

API_KEY = os.getenv("YOUTUBE_API_KEY", "")
BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
CHANNEL_ID = os.getenv("YOUTUBE_CHANNEL_ID", "")
TELEGRAM_CHANNEL_ID = os.getenv("TELEGRAM_CHANNEL_ID", "")
WEBHOOK_ID = os.getenv("WEBHOOK_ID", "")
WEBHOOK_TOKEN = os.getenv("WEBHOOK_TOKEN", "")

required_vars = [
    (API_KEY, "YOUTUBE_API_KEY"),
    (BOT_TOKEN, "TELEGRAM_BOT_TOKEN"),
    (CHANNEL_ID, "YOUTUBE_CHANNEL_ID"),
    (TELEGRAM_CHANNEL_ID, "TELEGRAM_CHANNEL_ID"),
    (WEBHOOK_ID, "WEBHOOK_ID"),
    (WEBHOOK_TOKEN, "WEBHOOK_TOKEN")
]

for value, name in required_vars:
    if not value:
        logger.warning(f"{name} environment variable is not set")
        raise ValueError(f"{name} environment variable is not set")

logger.info(f"Configuration loaded - Channel ID: {CHANNEL_ID}, Telegram Channel: {TELEGRAM_CHANNEL_ID}")
