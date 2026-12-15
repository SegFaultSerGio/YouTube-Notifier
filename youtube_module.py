from my_config import API_KEY
import requests
import logging

logger = logging.getLogger(__name__)


def fetch_channel_videos(channel_id: str, max_results: int = 15) -> list:
    logger.info(f"Fetching videos for channel: {channel_id}, max_results: {max_results}")

    try:
        channel_url = "https://www.googleapis.com/youtube/v3/channels"
        channel_params = {
            'key': API_KEY,
            'id': channel_id,
            'part': 'contentDetails'
        }

        logger.debug(f"Requesting channel info from: {channel_url}")
        channel_resp = requests.get(channel_url, params=channel_params, timeout=10)

        if channel_resp.status_code != 200:
            logger.error(
                f"Failed to fetch channel info, status: {channel_resp.status_code}, "
                f"response: {channel_resp.text}"
            )
            return []

        channel_data = channel_resp.json()
        
        uploads_playlist_id = channel_data['items'][0]['contentDetails']['relatedPlaylists']['uploads']
        logger.info(f"Found uploads playlist ID: {uploads_playlist_id}")

        playlist_url = "https://www.googleapis.com/youtube/v3/playlistItems"
        params = {
            'key': API_KEY,
            'playlistId': uploads_playlist_id,
            'part': 'snippet',
            'maxResults': max_results
        }

        logger.debug(f"Requesting playlist items from: {playlist_url}")
        resp = requests.get(playlist_url, params=params, timeout=10)

        if resp.status_code != 200:
            logger.error(
                f"Failed to fetch videos, status: {resp.status_code}, "
                f"response: {resp.text}"
            )
            return []

        data = resp.json()
        videos = []

        for item in data.get('items', []):
            video_id = item['snippet']['resourceId']['videoId']
            video_data = {
                'video_id': video_id,
                'url': f"https://www.youtube.com/watch?v={video_id}",
                'title': item['snippet']['title']
            }
            videos.append(video_data)

        logger.info(f"Successfully fetched {len(videos)} videos")
        return videos

    except requests.exceptions.Timeout:
        logger.exception(f"Request timed out while fetching channel videos")
        return []
    except requests.exceptions.RequestException as e:
        logger.exception(f"Request exception occurred: {e}")
        return []
    except KeyError as e:
        logger.exception(f"Key error while parsing response - missing field: {e}")
        return []
    except Exception as e:
        logger.exception(f"Unexpected error occurred while parsing response: {e}")
        return []
