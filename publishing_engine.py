
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from project_manager import (
    load_project,
    save_project
)

IST = ZoneInfo("Asia/Kolkata")


def get_current_datetime() -> dict:
    """Get the current date, weekday and time in India."""

    now = datetime.now(IST)

    return {
        "date": now.strftime("%Y-%m-%d"),
        "day": now.strftime("%A"),
        "time": now.strftime("%H:%M"),
        "timezone": "Asia/Kolkata",
        "iso_datetime": now.isoformat()
    }


def prepare_publishing_plan(
    mode: str,
    date: str = "",
    time: str = ""
) -> dict:
    """Prepare private upload or scheduled publishing.

    Mode must be private or scheduled.
    Date format: YYYY-MM-DD.
    Time format: HH:MM in Indian Standard Time.
    This function does not upload anything.
    """

    project = load_project()

    if project is None:
        return {
            "success": False,
            "error": "No active project"
        }

    if project.get("status") in {
        "uploading",
        "uploaded",
        "scheduled",
        "upload_uncertain"
      }:
        return {
            "success": False,
            "error": "Project has already been uploaded"
        }

    if not project.get("title", "").strip():
        return {
            "success": False,
            "error": "Video title is missing"
        }

    if mode not in ["private", "scheduled"]:
        return {
            "success": False,
            "error": "Invalid publishing mode"
        }

    publish_at = None

    if mode == "scheduled":

        try:

            scheduled_time = datetime.strptime(
                f"{date} {time}",
                "%Y-%m-%d %H:%M"
            ).replace(tzinfo=IST)

        except ValueError:

            return {
                "success": False,
                "error": "Invalid date or time"
            }

        if scheduled_time <= datetime.now(IST):

            return {
                "success": False,
                "error": "Choose a future date and time"
            }

        publish_at = scheduled_time.isoformat()

    project["publishing_mode"] = mode
    project["publish_at"] = publish_at
    project["approved"] = False
    project["status"] = "awaiting_approval"

    save_project(project)

    return {
        "success": True,
        "message": "Publishing plan prepared",
        "video": project["video"],
        "title": project["title"],
        "description": project["description"],
        "hashtags": project["hashtags"],
        "tags": project["tags"],
        "category_id": project["category_id"],
        "mode": mode,
        "publish_at": publish_at,
        "timezone": "Asia/Kolkata",
        "approval_required": True,
        "uploaded": False
    }


if __name__ == "__main__":

    print("Creator AI Publishing Engine")

    print(get_current_datetime())
