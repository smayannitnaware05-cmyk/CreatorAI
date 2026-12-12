
import json
import unittest
import tempfile

from pathlib import Path
from datetime import datetime, timedelta
from unittest.mock import patch

import approval_engine as engine
import project_manager


class PublishingTests(unittest.TestCase):

    def setUp(self):

        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        root = Path(self.temp.name)

        videos = root / "videos"
        receipts = root / "receipts"

        videos.mkdir()
        receipts.mkdir()

        (videos / "sample.mp4").write_bytes(
            b"Simulated video content"
        )

        patches = {
            "VIDEO_DIR": videos,
            "RECEIPT_DIR": receipts
        }

        for name, value in patches.items():
            p = patch.object(engine, name, value)
            p.start()
            self.addCleanup(p.stop)

        p = patch.object(
            project_manager,
            "PROJECT_FILE",
            root / "project.json"
        )

        p.start()
        self.addCleanup(p.stop)

        self.publish_at = (
            datetime.now(engine.IST)
            + timedelta(days=1)
        ).isoformat()

        self.project = {
            "video": "sample.mp4",
            "title": "Creator AI Test",
            "description": "Test description",
            "hashtags": ["Test", "CreatorAI"],
            "tags": ["test", "automation"],
            "category_id": "27",
            "publishing_mode": "scheduled",
            "publish_at": self.publish_at,
            "status": "awaiting_approval",
            "approved": False
        }

        project_manager.save_project(self.project)

        self.mock_upload = patch.object(
            engine,
            "upload_video"
        )

        self.upload = self.mock_upload.start()
        self.addCleanup(self.mock_upload.stop)

        self.upload.return_value = {
            "id": "SIMULATED_VIDEO_ID",
            "status": {
                "privacyStatus": "private",
                "publishAt": self.publish_at
            }
        }

    def test_preview(self):

        result = engine.get_publishing_preview()

        self.assertTrue(result["success"])

        self.assertIn(
            "#Test #CreatorAI",
            result["preview"]["description"]
        )

        self.upload.assert_not_called()

    def test_no_approval(self):

        result = engine.execute_approved_upload(
            "test",
            confirmed=False
        )

        self.assertFalse(result["success"])
        self.upload.assert_not_called()

    def test_invalid_fingerprint(self):

        result = engine.execute_approved_upload(
            "incorrect",
            confirmed=True
        )

        self.assertFalse(result["success"])
        self.upload.assert_not_called()

    def test_metadata_changed(self):

        preview = engine.get_publishing_preview()

        project = project_manager.load_project()
        project["title"] = "Changed title"

        project_manager.save_project(project)

        result = engine.execute_approved_upload(
            preview["fingerprint"],
            confirmed=True
        )

        self.assertFalse(result["success"])
        self.upload.assert_not_called()

    def test_successful_schedule(self):

        preview = engine.get_publishing_preview()

        result = engine.execute_approved_upload(
            preview["fingerprint"],
            confirmed=True
        )

        self.assertTrue(result["success"])
        self.assertTrue(result["schedule_confirmed"])
        self.assertEqual(result["status"], "scheduled")

        self.upload.assert_called_once()

        project = project_manager.load_project()

        self.assertEqual(
            project["youtube_video_id"],
            "SIMULATED_VIDEO_ID"
        )

    def test_duplicate_upload(self):

        preview = engine.get_publishing_preview()

        first = engine.execute_approved_upload(
            preview["fingerprint"],
            confirmed=True
        )

        self.assertTrue(first["success"])

        # Simulate a newly prepared project
        # containing the same video.
        project_manager.save_project(self.project)

        second = engine.get_publishing_preview()

        self.assertFalse(second["success"])
        self.upload.assert_called_once()

    def test_upload_failure(self):

        self.upload.side_effect = RuntimeError(
            "Simulated connection failure"
        )

        preview = engine.get_publishing_preview()

        result = engine.execute_approved_upload(
            preview["fingerprint"],
            confirmed=True
        )

        self.assertFalse(result["success"])

        project = project_manager.load_project()

        self.assertEqual(
            project["status"],
            "upload_uncertain"
        )

    def test_unconfirmed_schedule(self):

        self.upload.return_value = {
            "id": "SIMULATED_PRIVATE_VIDEO",
            "status": {
                "privacyStatus": "private"
            }
        }

        preview = engine.get_publishing_preview()

        result = engine.execute_approved_upload(
            preview["fingerprint"],
            confirmed=True
        )

        self.assertTrue(result["success"])
        self.assertFalse(result["schedule_confirmed"])
        self.assertEqual(result["status"], "uploaded")


if __name__ == "__main__":

    unittest.main(verbosity=2)
