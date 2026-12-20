"""
Fetches current channel-level stats (total views, subscribers, video count)
to include in the daily Telegram summary. Reuses the same refresh-token
credentials as post_youtube.py.

Usage: python report_youtube_stats.py YOUR_CHANNEL_ID
"""
import os
import sys

import google.auth.transport.requests
import google.oauth2.credentials
import googleapiclient.discovery

YT_CLIENT_ID = os.environ["YT_CLIENT_ID"]
YT_CLIENT_SECRET = os.environ["YT_CLIENT_SECRET"]
YT_REFRESH_TOKEN = os.environ["YT_REFRESH_TOKEN"]


def get_service():
    creds = google.oauth2.credentials.Credentials(
        token=None,
        refresh_token=YT_REFRESH_TOKEN,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=YT_CLIENT_ID,
        client_secret=YT_CLIENT_SECRET,
        scopes=["https://www.googleapis.com/auth/youtube.readonly"],
    )
    creds.refresh(google.auth.transport.requests.Request())
    return googleapiclient.discovery.build("youtube", "v3", credentials=creds)


def stats(channel_id: str) -> str:
    youtube = get_service()
    resp = youtube.channels().list(part="statistics", id=channel_id).execute()
    s = resp["items"][0]["statistics"]
    return (
        f"Views: {s.get('viewCount')} | "
        f"Subscribers: {s.get('subscriberCount')} | "
        f"Videos: {s.get('videoCount')}"
    )


if __name__ == "__main__":
    print(stats(sys.argv[1]))
