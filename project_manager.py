
import json

from pathlib import Path
from datetime import datetime

BASE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BASE_DIR / "projects"

PROJECT_DIR.mkdir(exist_ok=True)

PROJECT_FILE = PROJECT_DIR / "current_project.json"



def create_project(filename: str, analysis: str) -> dict:
    """Save a video analysis as the current project."""

    existing = load_project()

    if existing and existing.get("status") in {
        "uploading",
        "upload_uncertain"
    }:
        raise RuntimeError(
            "An upload is active or unresolved. "
            "Verify its status before creating another project."
        )

    project = {
        "video": filename,
        "analysis": analysis,
        "title": "",
        "description": "",
        "hashtags": [],
        "tags": [],
        "category_id": "27",
        "publish_at": None,
        "status": "draft",
        "approved": False,
        "created_at": datetime.now().astimezone().isoformat(),
        "updated_at": datetime.now().astimezone().isoformat()
    }

    save_project(project)

    return project


    project = {
        "video": filename,
        "analysis": analysis,
        "title": "",
        "description": "",
        "hashtags": [],
        "tags": [],
        "category_id": "27",
        "publish_at": None,
        "status": "draft",
        "approved": False,
        "created_at": datetime.now().astimezone().isoformat(),
        "updated_at": datetime.now().astimezone().isoformat()
    }

    save_project(project)

    return project


def save_project(project):

    project["updated_at"] = (
        datetime.now().astimezone().isoformat()
    )

    temporary_file = PROJECT_FILE.with_suffix(".tmp")

    with open(
        temporary_file,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            project,
            file,
            indent=4,
            ensure_ascii=False
        )

    temporary_file.replace(PROJECT_FILE)


def load_project():

    if not PROJECT_FILE.exists():
        return None

    with open(
        PROJECT_FILE,
        "r",
        encoding="utf-8"
    ) as file:

        return json.load(file)


def get_current_project() -> dict:
    """Retrieve the saved current video project."""

    project = load_project()

    if project is None:

        return {
            "success": False,
            "error": "No active project"
        }

    return {
        "success": True,
        "project": project
    }



def update_project_metadata(
    title: str,
    description: str,
    hashtags: list[str],
    tags: list[str]
) -> dict:
    """Save edited YouTube metadata for the current project."""

    project = load_project()

    if project is None:
        return {
            "success": False,
            "error": "No active project"
        }

    # Protect projects with an existing upload state
    if project.get("status") in {
        "uploading",
        "uploaded",
        "scheduled",
        "upload_uncertain"
    }:
        return {
            "success": False,
            "error": "This project is locked because of its upload status."
        }

    if not title.strip() or len(title) > 100:
        return {
            "success": False,
            "error": "Title must contain 1 to 100 characters"
        }

    if len(description) > 5000:
        return {
            "success": False,
            "error": "Description is too long"
        }

    project["title"] = title.strip()
    project["description"] = description
    project["hashtags"] = hashtags
    project["tags"] = tags

    # Metadata changes invalidate previous approval
    project["approved"] = False
    project["status"] = "draft"

    save_project(project)

    return {
        "success": True,
        "message": "Metadata saved successfully",
        "project": project
    }


if __name__ == "__main__":

    print("Creator AI Project Manager")

    print(get_current_project())
