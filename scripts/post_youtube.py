"""
Uploads the finished video as a YouTube Short, using the YouTube Data API
v3 with a refresh token (so no human needs to click "Allow" every run).

Required GitHub secrets:
  YT_CLIENT_ID
  YT_CLIENT_SECRET
  YT_REFRESH_TOKEN     - generated ONCE on your own computer (see README),
                         never expires unless you revoke it.

Usage: python post_youtube.py video.mp4 "Title" "description text"
"""
import os
import sys

import google.auth.transport.requests
import google.oauth2.credentials
import googleapiclient.discovery
import googleapiclient.http

def _clean(name: str) -> str:
    """Tolerate stray whitespace / 'Value:' prefixes accidentally pasted into secrets."""
    parts = os.environ[name].split()
    return parts[-1] if parts else ""


YT_CLIENT_ID = _clean("YT_CLIENT_ID")
YT_CLIENT_SECRET = _clean("YT_CLIENT_SECRET")
YT_REFRESH_TOKEN = _clean("YT_REFRESH_TOKEN")


def get_service():
    creds = google.oauth2.credentials.Credentials(
        token=None,
        refresh_token=YT_REFRESH_TOKEN,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=YT_CLIENT_ID,
        client_secret=YT_CLIENT_SECRET,
        scopes=["https://www.googleapis.com/auth/youtube.upload"],
    )
    creds.refresh(google.auth.transport.requests.Request())
    return googleapiclient.discovery.build("youtube", "v3", credentials=creds)


def upload(video_path: str, title: str, description: str) -> str:
    youtube = get_service()
    body = {
        "snippet": {
            "title": title[:95],
            "description": description,
            "categoryId": "22",
        },
        "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False},
    }
    media = googleapiclient.http.MediaFileUpload(video_path, chunksize=-1, resumable=True)
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
    response = None
    while response is None:
        status, response = request.next_chunk()
    return response["id"]


if __name__ == "__main__":
    video_path, title, description = sys.argv[1], sys.argv[2], sys.argv[3]
    vid = upload(video_path, title, description)
    print(f"Uploaded YouTube Short, video_id={vid}")
