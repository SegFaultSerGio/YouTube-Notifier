import aiosqlite
import asyncio
import logging
import sys
from pathlib import Path
from my_config import CHANNEL_ID
from notification_tracker import DB_FILE, load_notified_videos, save_notified_video
from telegram_module import send_videos_async
from youtube_module import fetch_channel_videos


# Start logging for this file 
logger = logging.getLogger(__name__)

async def async_main():
    logger.info(f"Fetching videos for channel: {CHANNEL_ID}")
    videos = fetch_channel_videos(CHANNEL_ID)

    # load_notified_videos() returns the loaded videos present in the database as a set
    notified = await load_notified_videos()
    
    logger.info(f"Loaded {len(notified)} previously notified video IDs")

    # No video found, logging is handled by the fetch_channel_videos function
    if not videos:
        return

    # The database is empty. It's probably the first run of the bot
    if len(notified) == 0:
        async with aiosqlite.connect(DB_FILE) as db_conn:
            logger.info(f"Database is empty. Saving {len(videos)} video IDs as notified without sending.")

            for video in videos:
                await save_notified_video(video["video_id"], db_conn)
                
        logger.info("Database successfully initialized. Next run will check for new videos.")
        return

    # Search for new videos
    new_videos = [v for v in videos if v["video_id"] not in notified]

    logger.info(f"Found {len(videos)} total videos")
    logger.info(f"Found {len(new_videos)} new videos")

    if new_videos:
        async with aiosqlite.connect(DB_FILE) as db_conn:
            await send_videos_async(new_videos, db_conn)
        logger.info(f"Finished processing {len(new_videos)} videos.")
    else:
        logger.info("No new videos to notify.")

        
def main():
    base_dir = Path(__file__).resolve().parent
    log_file = base_dir / "youtube_notifier.log"
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler(sys.stdout)
        ]
    )

    logger.info("=" * 50)
    logger.info("YouTube Notifier Bot Started")
    logger.info("=" * 50)

    try:
        asyncio.run(async_main())
    except Exception as e:
        logger.exception(f"Fatal error in main: {e}")
        sys.exit(1)

    logger.info("YouTube Notifier Bot Finished")
    logger.info("=" * 50)

if __name__ == "__main__":
    main()
