import os
import time
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

THUMB_MAP = [
    ("10 HÁBITOS", "assets/thumbnails/ZDIBhIOPlGA_thumb.jpg"),
    ("Enamore", "assets/thumbnails/ei4AR3q1wH4_thumb.jpg"),
    ("PREGUNTAN", "assets/thumbnails/6Ce0o4t-ReE_thumb.jpg"),
]


def get_youtube_client():
    creds = Credentials(
        token=None,
        refresh_token=os.environ["YOUTUBE_REFRESH_TOKEN"],
        token_uri="https://oauth2.googleapis.com/token",
        client_id=os.environ["YOUTUBE_CLIENT_ID"],
        client_secret=os.environ["YOUTUBE_CLIENT_SECRET"],
    )
    creds.refresh(Request())
    return build("youtube", "v3", credentials=creds)


def main():
    yt = get_youtube_client()
    ch = yt.channels().list(part="contentDetails", mine=True).execute()
    uploads_id = ch["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]

    pl = yt.playlistItems().list(part="contentDetails", playlistId=uploads_id, maxResults=15).execute()
    video_ids = [item["contentDetails"]["videoId"] for item in pl.get("items", [])]

    vids = yt.videos().list(part="snippet,status", id=",".join(video_ids)).execute()
    scheduled = [
        v for v in vids.get("items", [])
        if v["status"].get("privacyStatus") == "private" and v["status"].get("publishAt")
    ]
    print(f"Found {len(scheduled)} scheduled videos.")

    for idx, v in enumerate(scheduled):
        vid = v["id"]
        title = v["snippet"]["title"]
        desc = v["snippet"].get("description", "")
        topic_core = title.split("|")[0].strip()

        thumb_path = None
        for keyword, path in THUMB_MAP:
            if keyword.lower() in title.lower() and os.path.exists(path):
                thumb_path = path
                break

        if not thumb_path:
            print(f"[{vid}] No matching thumbnail found for title: {title}")
            continue

        print(f"[{idx + 1}/{len(scheduled)}] Updating {vid} ({title[:45]}...) with {thumb_path}")
        yt.thumbnails().set(
            videoId=vid,
            media_body=MediaFileUpload(thumb_path, mimetype="image/jpeg", resumable=True),
        ).execute()

        old_prefix = "Reflexión profunda de Nilda Chiaraviglio sobre psicología femenina"
        if old_prefix in desc:
            new_opening = (
                f"En esta charla sobre «{topic_core}», Nilda Chiaraviglio analiza las claves "
                f"psicológicas para fortalecer tu amor propio, poner límites sanos y transformar tus relaciones."
            )
            lines = desc.split("\n")
            updated_lines = [
                new_opening if line.strip().startswith(old_prefix) else line
                for line in lines
            ]
            v["snippet"]["description"] = "\n".join(updated_lines)
            yt.videos().update(part="snippet", body={"id": vid, "snippet": v["snippet"]}).execute()
            print(f"[{vid}] Description updated.")

        if idx < len(scheduled) - 1:
            print("Waiting 60 seconds before next video...")
            time.sleep(60)

    print("All scheduled videos updated successfully.")


if __name__ == "__main__":
    main()
