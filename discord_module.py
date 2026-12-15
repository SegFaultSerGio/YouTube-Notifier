import aiohttp
import asyncio
import logging
from my_config import WEBHOOK_ID, WEBHOOK_TOKEN

logger = logging.getLogger(__name__)

async def send_discord_webhook(session: aiohttp.ClientSession,
                               webhook_url: str, 
                               msg: str,
                               max_retries: int = 3):
    url = f"{webhook_url}?wait=true"
    payload = {"content": msg}

    for attempt in range(max_retries):
        try:
            async with session.post(url, json=payload) as resp:
                if resp.status != 200:
                    body = await resp.text()
                    raise Exception(f"Discord error {resp.status}: {body}")
                return await resp.json()
        except Exception as e:
            if attempt == max_retries - 1:
                logger.exception(f"Discord failure after {max_retries} attempts")
                raise
            await asyncio.sleep(2 ** attempt)

async def send_message_discord(session: aiohttp.ClientSession, text: str):
    webhook_url = f"https://discord.com/api/webhooks/{WEBHOOK_ID}/{WEBHOOK_TOKEN}"
    try:
        result = await send_discord_webhook(session, webhook_url, text)
        logger.info(f"Discord message sent successfully, message ID: {result.get('id')}")
        return result
    except Exception as e:
        logger.error(f"Failed to send Discord message: {e}")
        raise
