import aiohttp
import aiosqlite
import asyncio
import logging
from discord_module import send_message_discord
from my_config import BOT_TOKEN, TELEGRAM_CHANNEL_ID
from notification_tracker import save_notified_video
from pathlib import Path

MESSAGE_FILE = Path(__file__).resolve().parent / "message.txt"
logger = logging.getLogger(__name__)

DEFAULT_MESSAGE = (
    "Ho caricato un nuovo video su YouTube, se potete venite a lasciare un like ed un commento, "
    "sono enormemente di supporto per me e il canale, vi ringrazio ❤️⬇️\n\n"
    "{url}\n\n"
    "{title}"
)


def load_message_template() -> str:
    try:
        return MESSAGE_FILE.read_text(encoding="utf-8").strip()
    except FileNotFoundError:
        return DEFAULT_MESSAGE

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


async def process_video(video: dict,
                        session: aiohttp.ClientSession,
                        db_conn: aiosqlite.Connection
                        ) -> bool:
    video_id = video["video_id"]
    title = video["title"]
    url = video["url"]

    try:
        logger.info(f"Sending notification for video: {title} (ID: {video_id})")
        msg = load_message_template().replace("{url}", url).replace("{title}", title)

        await send_message(session, TELEGRAM_CHANNEL_ID, msg)
        
        try:
            await send_message_discord(session, msg)
            discord_status = "and Discord"
        except Exception as e:
            logger.error(f"Discord notification failed for '{title}', but Telegram was sent: {e}")
            discord_status = "(Discord failed)"

        await save_notified_video(video_id, db_conn)

        logger.info(f"✓ Successfully notified {discord_status}: {title}")
        return True

    except Exception as e:
        logger.error(f"✗ Critical failure for video '{title}' (ID: {video_id}): {e}")
        return False


async def send_videos_async(videos: list, db_conn: aiosqlite.Connection):
    if not videos:
        return

    logger.info(f"Preparing to send {len(videos)} new videos")
    videos_to_send = videos[::-1]

    success_count = 0
    failure_count = 0

    async with aiohttp.ClientSession() as session:
        for video in videos_to_send:
            success = await process_video(video, session, db_conn)
            
            if success:
                success_count += 1
                await asyncio.sleep(2.0)
            else:
                failure_count += 1

    logger.info(
        f"Notification summary: {success_count} succeeded, {failure_count} failed "
        f"out of {len(videos)} total"
    )
