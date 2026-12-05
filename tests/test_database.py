import json
import os
import tempfile
import unittest

import database


class NoticeBuddyDatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        os.environ["NOTICEBUDDY_DB_PATH"] = os.path.join(self.temp_dir.name, "test.db")
        database.init_db()
        self.email = "student@example.edu"
        self.assertTrue(database.create_student({
            "name": "Test Student",
            "email": self.email,
            "college": "Test College",
            "course": "B.Tech CSE",
            "year": "2nd Year",
            "password_hash": "salted-hash-placeholder",
        }))

    def tearDown(self):
        self.temp_dir.cleanup()
        os.environ.pop("NOTICEBUDDY_DB_PATH", None)

    def test_student_registration_and_duplicate_email(self):
        student = database.get_student(self.email)
        self.assertEqual(student["name"], "Test Student")
        self.assertEqual(student["course"], "B.Tech CSE")
        self.assertFalse(database.create_student({
            "name": "Duplicate",
            "email": self.email.upper(),
            "college": "Other",
            "course": "Other",
            "year": "1st Year",
            "password_hash": "another-hash",
        }))

    def test_notice_saved_state_and_delete(self):
        record = {
            "id": "notice-1",
            "title": "Exam notice",
            "source_text": "Submit form by 20 December 2026",
            "explanation": "Exam form deadline is 20 December.",
            "language": "English",
            "analyzed_at": "05 Dec 2026, 10:00 PM",
            "dates": [{"date": "2026-12-20", "label": "Submit form"}],
            "saved": False,
        }
        database.save_notice(self.email, record)
        notices = database.list_notices(self.email)
        self.assertEqual(len(notices), 1)
        self.assertEqual(notices[0]["id"], "notice-1")
        self.assertEqual(notices[0]["dates"][0]["date"], "2026-12-20")
        database.set_notice_saved(self.email, "notice-1", True)
        self.assertTrue(database.list_notices(self.email)[0]["saved"])
        database.save_notice_chat(self.email, "notice-1", [{"role": "user", "text": "When?"}])
        self.assertEqual(database.list_notice_chats(self.email)["notice-1"][0]["text"], "When?")
        database.delete_notice(self.email, "notice-1")
        self.assertEqual(database.list_notices(self.email), [])
        self.assertEqual(database.list_notice_chats(self.email), {})

    def test_deadlines_and_action_tasks(self):
        deadline = {
            "id": "deadline-1",
            "date": "2026-12-20",
            "label": "Submit application",
            "note": "Bring marksheet",
            "kind": "Manual reminder",
        }
        database.save_manual_deadline(self.email, deadline)
        self.assertEqual(database.list_manual_deadlines(self.email)[0]["label"], "Submit application")

        tasks = [
            {"id": "task-1", "title": "Scan marksheet", "completed": False},
            {"id": "task-2", "title": "Submit form", "completed": True},
        ]
        database.replace_action_tasks(self.email, tasks)
        self.assertEqual(database.list_action_tasks(self.email), tasks)
        tasks[0]["completed"] = True
        database.replace_action_tasks(self.email, tasks)
        self.assertTrue(database.list_action_tasks(self.email)[0]["completed"])

    def test_standalone_chat_workspace_survives_reload(self):
        workspace = {
            "id": "workspace-1",
            "title": "Scholarship notice",
            "source_text": "Apply before 20 December 2026.",
            "language": "Hinglish",
        }
        messages = [
            {"role": "user", "content": "Last date kya hai?"},
            {"role": "assistant", "content": "20 December 2026."},
        ]
        database.save_chat_workspace(self.email, workspace, messages)
        loaded = database.get_latest_chat_workspace(self.email)
        self.assertEqual(loaded["id"], "workspace-1")
        self.assertEqual(loaded["source_text"], workspace["source_text"])
        self.assertEqual(loaded["messages"], messages)


if __name__ == "__main__":
    unittest.main()
