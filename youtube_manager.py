
import os

from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

SCOPES = [
    "https://www.googleapis.com/auth/youtube.readonly",
    "https://www.googleapis.com/auth/youtube.upload"
]


def connect_youtube():

    credentials = None

    # Load existing login credentials
    if os.path.exists("token.json"):
        credentials = Credentials.from_authorized_user_file(
            "token.json", SCOPES
        )

    # Authenticate if necessary
    if not credentials or not credentials.valid:

        if credentials and credentials.expired and credentials.refresh_token:
            credentials.refresh(Request())

        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                "client_secret.json",
                SCOPES
            )

            credentials = flow.run_local_server(port=0)

        # Save credentials for future sessions
        with open("token.json", "w") as token:
            token.write(credentials.to_json())

    youtube = build(
        "youtube",
        "v3",
        credentials=credentials
    )

    return youtube


def get_channel_info():

    youtube = connect_youtube()

    response = youtube.channels().list(
        part="snippet,statistics",
        mine=True
    ).execute()

    return response

from googleapiclient.http import MediaFileUpload



def upload_video(
    video_path,
    title,
    description,
    tags,
    publish_at=None,
    category_id="27"
):

    from datetime import datetime, timezone

    body = {
        "snippet": {
            "title": title,
            "description": description,
            "tags": tags,
            "categoryId": category_id
        },
        "status": {
            "privacyStatus": "private",
            "selfDeclaredMadeForKids": False
        }
    }

    if publish_at:

        scheduled_time = datetime.fromisoformat(
            publish_at.replace("Z", "+00:00")
        )

        if scheduled_time.tzinfo is None:
            raise ValueError(
                "Publishing time must include timezone"
            )

        if scheduled_time <= datetime.now(timezone.utc):
            raise ValueError(
                "Publishing time must be in the future"
            )

        body["status"]["publishAt"] = (
            scheduled_time
            .astimezone(timezone.utc)
            .isoformat()
            .replace("+00:00", "Z")
        )

    youtube = connect_youtube()

    media = MediaFileUpload(
        video_path,
        chunksize=5 * 1024 * 1024,
        resumable=True
    )

    request = youtube.videos().insert(
        part="snippet,status",
        body=body,
        media_body=media
    )

    response = None

    while response is None:

        status, response = request.next_chunk()

        if status:

            progress = int(
                status.progress() * 100
            )

            print(f"Upload progress: {progress}%")

    return response

def upload_thumbnail(video_id, thumbnail_path):

    from pathlib import Path
    from PIL import Image

    path = Path(thumbnail_path)

    if not path.is_file():
        raise FileNotFoundError(
            "Thumbnail file not found."
        )

    if path.stat().st_size > 2 * 1024 * 1024:
        raise ValueError(
            "Thumbnail must be smaller than 2 MB."
        )

    with Image.open(path) as image:

        image_format = image.format
        image.verify()

    mime_types = {
        "JPEG": "image/jpeg",
        "PNG": "image/png"
    }

    if image_format not in mime_types:
        raise ValueError(
            "Thumbnail must be JPEG or PNG."
        )

    youtube = connect_youtube()

    media = MediaFileUpload(
        str(path),
        mimetype=mime_types[image_format],
        resumable=False
    )

    response = youtube.thumbnails().set(
        videoId=video_id,
        media_body=media
    ).execute()

    return response

