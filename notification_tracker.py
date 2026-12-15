import asyncio
import aiosqlite
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

# Change the base directory to open the file where the script is saved
# to write there the log file
BASE_DIR = Path(__file__).resolve().parent
DB_FILE = BASE_DIR / "notified_videos.db"

# Make sure to avoid race conditions
db_lock = asyncio.Lock()

async def init_db(db_path: Path = DB_FILE):
    try:
        async with aiosqlite.connect(db_path) as db:
            await db.execute('''
                CREATE TABLE IF NOT EXISTS notified_videos (
                    video_id TEXT PRIMARY KEY
                ) WITHOUT ROWID
            ''')
            await db.commit()
    except Exception as e:
        logger.exception(f"Error initializing database {db_path}")


async def save_notified_video(video_id: str, conn: aiosqlite.Connection):
    async with db_lock:
        try:
            await conn.execute(
                'INSERT OR IGNORE INTO notified_videos (video_id) VALUES (?)',
                (video_id,)
            )
            await conn.commit()
        except Exception as e:
            logger.exception(f"Failed to save video ID {video_id}: {e}")
            raise

async def load_notified_videos(filename: Path = DB_FILE) -> set:
    logger.debug(f"Loading notified videos from: {filename}")

    await init_db(filename)
    
    try:
        async with aiosqlite.connect(filename) as db:
            async with db.execute('SELECT video_id FROM notified_videos') as cursor:
                rows = await cursor.fetchall()
                videos = {row[0] for row in rows}
        
        logger.info(f"Loaded {len(videos)} notified videos from database")
        return videos
    except Exception as e:
        logger.exception(f"Error loading notified videos: {e}")
        return set()
