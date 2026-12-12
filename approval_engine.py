
import hashlib
import json
import re

from pathlib import Path
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from project_manager import load_project, save_project
from youtube_manager import upload_video


BASE_DIR = Path(__file__).resolve().parent
VIDEO_DIR = BASE_DIR / "videos"
RECEIPT_DIR = BASE_DIR / "projects" / "upload_receipts"

RECEIPT_DIR.mkdir(parents=True, exist_ok=True)

IST = ZoneInfo("Asia/Kolkata")


def file_hash(path):

    digest = hashlib.sha256()

    with open(path, "rb") as file:

        for chunk in iter(
            lambda: file.read(1024 * 1024), b""
        ):
            digest.update(chunk)

    return digest.hexdigest()


def build_preview():

    project = load_project()

    if not project:
        raise ValueError("No active project.")

    if project.get("status") != "awaiting_approval":
        raise ValueError(
            "Prepare a publishing plan first."
        )

    video_path = (
        VIDEO_DIR / project["video"]
    ).resolve()

    if not video_path.is_relative_to(
        VIDEO_DIR.resolve()
    ):
        raise ValueError("Invalid video path.")

    if not video_path.is_file():
        raise FileNotFoundError("Video file not found.")

    title = project.get("title", "").strip()

    if not title or len(title) > 100:
        raise ValueError("Invalid video title.")

    description = project.get(
        "description", ""
    ).strip()

    hashtags = []

    for tag in project.get("hashtags", []):

        tag = tag.strip().lstrip("#")

        if tag and not re.search(r"\s", tag):
            hashtags.append("#" + tag)

    existing = {
        tag.casefold()
        for tag in re.findall(r"#[\w]+", description)
    }

    missing = []

    for tag in hashtags:

        if tag.casefold() not in existing:
            missing.append(tag)
            existing.add(tag.casefold())

    if missing:
        description += "\n\n" + " ".join(missing)

    if len(description) > 5000:
        raise ValueError("Description is too long.")

    tags = project.get("tags", [])
    mode = project.get("publishing_mode")
    publish_at = project.get("publish_at")

    if mode not in ("private", "scheduled"):
        raise ValueError("Invalid publishing mode.")

    if mode == "scheduled":

        if not publish_at:
            raise ValueError("Publishing time missing.")

        scheduled = datetime.fromisoformat(
            publish_at.replace("Z", "+00:00")
        )

        if scheduled.tzinfo is None:
            raise ValueError("Timezone missing.")

        if scheduled <= datetime.now(timezone.utc):
            raise ValueError(
                "Publishing time must be in the future."
            )

        display_time = scheduled.astimezone(
            IST
        ).strftime("%d %B %Y, %I:%M %p IST")

    else:

        publish_at = None
        display_time = "Private upload"

    video_hash = file_hash(video_path)

    receipt = RECEIPT_DIR / (
        video_hash + ".json"
    )

    if receipt.exists():
        raise ValueError(
            "This video has a previous upload attempt. "
            "Check YouTube Studio before retrying."
        )

    preview = {
        "video": project["video"],
        "video_path": str(video_path),
        "video_hash": video_hash,
        "title": title,
        "description": description,
        "tags": tags,
        "category_id": project.get(
            "category_id", "27"
        ),
        "mode": mode,
        "publish_at": publish_at,
        "display_time": display_time,
        "project_updated_at": project.get(
            "updated_at"
        ),
        "made_for_kids": False
    }

    return preview


def preview_fingerprint(preview):

    data = json.dumps(
        preview,
        sort_keys=True,
        ensure_ascii=False
    )

    return hashlib.sha256(
        data.encode("utf-8")
    ).hexdigest()


def get_publishing_preview():

    try:

        preview = build_preview()

        return {
            "success": True,
            "preview": preview,
            "fingerprint": preview_fingerprint(
                preview
            )
        }

    except Exception as error:

        return {
            "success": False,
            "error": str(error)
        }


def execute_approved_upload(
    fingerprint,
    confirmed=False
):

    # Only call this from a trusted UI
    # after explicit human confirmation.

    if confirmed is not True:

        return {
            "success": False,
            "error": "Explicit approval required."
        }

    try:

        preview = build_preview()

        if preview_fingerprint(
            preview
        ) != fingerprint:

            raise ValueError(
                "Project changed after review. "
                "Review and approve it again."
            )

        project = load_project()

        receipt = RECEIPT_DIR / (
            preview["video_hash"] + ".json"
        )

        attempt = {
            "status": "uploading",
            "video": preview["video"],
            "title": preview["title"],
            "started_at": datetime.now(
                IST
            ).isoformat()
        }

        # Exclusive creation prevents another
        # upload attempt for the same file.

        with open(
            receipt, "x", encoding="utf-8"
        ) as file:

            json.dump(
                attempt,
                file,
                indent=4,
                ensure_ascii=False
            )

        project["approved"] = True
        project["status"] = "uploading"

        save_project(project)

    except Exception as error:

        return {
            "success": False,
            "error": str(error)
        }

    try:

        response = upload_video(
            video_path=preview["video_path"],
            title=preview["title"],
            description=preview["description"],
            tags=preview["tags"],
            publish_at=preview["publish_at"],
            category_id=preview["category_id"]
        )

        video_id = response.get("id")

        if not video_id:

            raise RuntimeError(
                "YouTube did not return a video ID."
            )

        youtube_status = response.get(
            "status", {}
        )

        actual_publish_at = youtube_status.get(
            "publishAt"
        )

        schedule_confirmed = False

        if (
            preview["mode"] == "scheduled"
            and actual_publish_at
            and youtube_status.get(
                "privacyStatus"
            ) == "private"
        ):

            requested = datetime.fromisoformat(
                preview["publish_at"]
            )

            actual = datetime.fromisoformat(
                actual_publish_at.replace(
                    "Z", "+00:00"
                )
            )

            schedule_confirmed = requested == actual

        final_status = (
            "scheduled"
            if schedule_confirmed
            else "uploaded"
        )

        result = {
            "success": True,
            "status": final_status,
            "video_id": video_id,
            "video_url": (
                "https://www.youtube.com/watch?v="
                + video_id
            ),
            "privacy_status": youtube_status.get(
                "privacyStatus"
            ),
            "publish_at": actual_publish_at,
            "schedule_confirmed": schedule_confirmed
        }

        receipt.write_text(
            json.dumps(
                result,
                indent=4,
                ensure_ascii=False
            ),
            encoding="utf-8"
        )

        project["status"] = final_status
        project["youtube_video_id"] = video_id
        project["youtube_url"] = result["video_url"]
        project["youtube_publish_at"] = (
            actual_publish_at
        )

        save_project(project)

        return result

    except Exception as error:

        project["status"] = "upload_uncertain"
        project["approved"] = False

        save_project(project)

        return {
            "success": False,
            "error": str(error),
            "message": (
                "Check YouTube Studio before retrying. "
                "The upload may have reached YouTube."
            )
        }


if __name__ == "__main__":

    result = get_publishing_preview()

    print(
        json.dumps(
            result,
            indent=4,
            ensure_ascii=False
        )
    )
