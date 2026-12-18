import aiohttp
import asyncio
import logging
from my_config import BOT_TOKEN
 
logger = logging.getLogger(__name__)
 
 
async def send_message(session: aiohttp.ClientSession,
                       chat_id: str, text: str,
                       max_retries: int = 3):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML"
    }
 
    for attempt in range(max_retries):
        try:
            async with session.post(url, data=payload) as resp:
                if resp.status != 200:
                    body = await resp.text()
                    raise Exception(f"Telegram API error {resp.status}: {body}")
                return await resp.json()
 
        except Exception as e:
            if attempt == max_retries - 1:
                logger.exception(f"Failed to send Telegram message after {max_retries} attempts: {e}")
                raise
 
            backoff_delay = 2 ** attempt
            logger.warning(
                f"Attempt {attempt + 1}/{max_retries} failed: {e}. "
                f"Retrying in {backoff_delay}s..."
            )
            await asyncio.sleep(backoff_delay)
 
