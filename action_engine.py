
from project_manager import create_project
from pathlib import Path

from video_analyzer import analyze_video
from youtube_manager import get_channel_info


BASE_DIR = Path(__file__).resolve().parent
VIDEO_DIR = BASE_DIR / "videos"

VIDEO_DIR.mkdir(exist_ok=True)

VIDEO_EXTENSIONS = {
    ".mp4", ".mov", ".avi", ".mkv", ".webm"
}


def list_available_videos() -> dict:
    """List videos available in the local video library."""

    videos = [
        file.name
        for file in VIDEO_DIR.iterdir()
        if file.is_file()
        and file.suffix.lower() in VIDEO_EXTENSIONS
    ]

    return {
        "success": True,
        "total": len(videos),
        "videos": sorted(videos)
    }


def search_video(query: str) -> dict:
    """Search the local video library by filename."""

    videos = list_available_videos()["videos"]

    matches = [
        name for name in videos
        if query.lower().strip() in name.lower()
    ]

    return {
        "success": True,
        "matches": matches,
        "total": len(matches)
    }



def analyze_selected_video(filename: str) -> dict:
    """Analyze a specific video from the local library."""

    try:
        video_path = (VIDEO_DIR / filename).resolve()

        if video_path.parent != VIDEO_DIR.resolve():
            return {
                "success": False,
                "error": "Invalid video location"
            }

        if not video_path.is_file():
            return {
                "success": False,
                "error": "Video not found"
            }

        if video_path.suffix.lower() not in VIDEO_EXTENSIONS:
            return {
                "success": False,
                "error": "Unsupported video format"
            }

        print(f"\n[ACTION] Analyzing {filename}...")

        result = analyze_video(str(video_path))

        if not result:
            raise RuntimeError("Empty analysis received")

        create_project(filename, result)

        print("[PROJECT] Video analysis saved successfully")

        return {
            "success": True,
            "video": filename,
            "analysis": result
        }

    except Exception as error:
        return {
            "success": False,
            "error": type(error).__name__
        }


def fetch_channel_statistics() -> dict:
    """Retrieve current YouTube channel statistics."""

    try:
        response = get_channel_info()

        items = response.get("items", [])

        if not items:
            return {
                "success": False,
                "error": "No channel found"
            }

        channel = items[0]
        stats = channel.get("statistics", {})

        return {
            "success": True,
            "channel": channel["snippet"]["title"],
            "subscribers": stats.get("subscriberCount"),
            "views": stats.get("viewCount"),
            "videos": stats.get("videoCount")
        }

    except Exception as error:
        return {
            "success": False,
            "error": type(error).__name__
        }


if __name__ == "__main__":

    print("\n===== CREATOR AI ACTION ENGINE =====")

    print("\nAvailable videos:")
    print(list_available_videos())

    print("\nYouTube channel statistics:")
    print(fetch_channel_statistics())
