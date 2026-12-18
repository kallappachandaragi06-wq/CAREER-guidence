from io import BytesIO
import tempfile
import unittest
from pathlib import Path

import app as portal


class PortalFlowTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        portal.DATABASE = Path(self.temp_dir.name) / "test.sqlite3"
        portal.app.config.update(TESTING=True, SECRET_KEY="test-secret")
        portal.init_db()
        self.client = portal.app.test_client()

    def tearDown(self):
        self.temp_dir.cleanup()

    def register_student(self):
        return self.client.post("/register", data={
            "name": "Jordan Student",
            "email": "jordan@example.test",
            "password": "long-password-123",
            "college": "North College",
            "department": "Computing",
            "year": "Year 2",
        }, follow_redirects=True)

    def test_registration_login_and_profile(self):
        response = self.register_student()
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Jordan Student", response.data)
        with portal.connect_db() as db:
            student = db.execute("SELECT * FROM students WHERE email=?", ("jordan@example.test",)).fetchone()
        self.assertNotEqual(student["password_hash"], "long-password-123")
        self.client.get("/logout")
        response = self.client.post("/login", data={"email": "jordan@example.test", "password": "long-password-123"}, follow_redirects=True)
        self.assertIn(b"Dashboard", response.data)

    def test_student_pages_render_after_registration(self):
        self.register_student()
        for path in (
            "/profile", "/assessment", "/recommendations", "/trial-room", "/wallet",
            "/aptitude", "/scholarships", "/deadlines", "/guidance",
        ):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 200)

    def test_assessment_recommendations_and_saved_deadline(self):
        self.register_student()
        response = self.client.post("/assessment", data={
            "interests": "web, design, technology",
            "technical_skills": "HTML, CSS",
            "soft_skills": "communication",
            "fields": "technology, design",
            "education": "Undergraduate - Year 2",
            "goals": "Build a portfolio",
        }, follow_redirects=True)
        self.assertIn(b"Opportunities for your next step", response.data)
        self.assertLess(response.data.find(b"Frontend Practice Sprint"), response.data.find(b"Python Foundations"))
        response = self.client.post("/save-item", data={
            "item_type": "custom", "title": "Practice application", "deadline": "2027-05-01",
        }, follow_redirects=True)
        self.assertIn(b"Practice application", response.data)

    def test_wallet_record_can_be_edited_and_is_owner_only(self):
        self.register_student()
        self.client.post("/wallet", data={
            "kind": "Technical skill", "title": "Python", "details": "Built a small project",
        })
        with portal.connect_db() as db:
            item_id = db.execute("SELECT id FROM wallet_items WHERE title='Python'").fetchone()["id"]
        response = self.client.get(f"/wallet/{item_id}/edit")
        self.assertEqual(response.status_code, 200)
        self.client.post(f"/wallet/{item_id}/edit", data={
            "kind": "Certificate", "title": "Python Foundations", "details": "Course completed",
        })
        with portal.connect_db() as db:
            item = db.execute("SELECT kind,title FROM wallet_items WHERE id=?", (item_id,)).fetchone()
        self.assertEqual((item["kind"], item["title"]), ("Certificate", "Python Foundations"))
        self.client.get("/logout")
        self.client.post("/register", data={
            "name": "Another Student", "email": "another@example.test", "password": "long-password-456",
            "college": "South College", "department": "Arts", "year": "Year 1",
        })
        self.assertEqual(self.client.get(f"/wallet/{item_id}/edit").status_code, 404)

    def test_wallet_upload_is_private_to_its_owner(self):
        self.register_student()
        response = self.client.post("/wallet", data={
            "kind": "Certificate", "title": "Sample certificate", "details": "Issued by a course provider",
            "document": (BytesIO(b"%PDF-1.4 sample"), "certificate.pdf"),
        }, content_type="multipart/form-data", follow_redirects=True)
        self.assertIn(b"Sample certificate", response.data)
        with portal.connect_db() as db:
            item_id = db.execute("SELECT id FROM wallet_items WHERE title='Sample certificate'").fetchone()["id"]
        attachment = self.client.get(f"/wallet/file/{item_id}")
        self.assertEqual(attachment.status_code, 200)
        attachment.close()
        self.client.get("/logout")
        self.client.post("/register", data={
            "name": "Another Student", "email": "another@example.test", "password": "long-password-456",
            "college": "South College", "department": "Arts", "year": "Year 1",
        })
        self.assertEqual(self.client.get(f"/wallet/file/{item_id}").status_code, 404)
        self.client.get("/logout")
        self.client.post("/login", data={"email": "jordan@example.test", "password": "long-password-123"})
        self.client.post(f"/wallet/{item_id}/delete")

    def test_saved_scholarship_uses_database_deadline_and_can_be_completed(self):
        self.register_student()
        with portal.connect_db() as db:
            scholarship = db.execute("SELECT id,name,deadline FROM scholarships LIMIT 1").fetchone()
        self.client.post("/save-item", data={
            "item_type": "scholarship", "item_id": str(scholarship["id"]),
            "title": "Tampered title", "deadline": "2027-01-01",
        })
        with portal.connect_db() as db:
            item = db.execute("SELECT id,title,deadline FROM saved_items WHERE title=?", (scholarship["name"],)).fetchone()
        self.assertEqual(item["title"], scholarship["name"])
        self.assertEqual(item["deadline"], scholarship["deadline"])
        self.client.post("/deadlines", data={"action": "complete", "item_id": str(item["id"])})
        with portal.connect_db() as db:
            status = db.execute("SELECT status FROM saved_items WHERE id=?", (item["id"],)).fetchone()["status"]
        self.assertEqual(status, "Completed")

    def test_trial_room_ignores_client_supplied_answer_key(self):
        self.register_student()
        response = self.client.post(
            "/trial-room?career=Data+Analyst",
            data={"answer": "fabricated", "challenge": "fabricated"},
        )
        self.assertIn(b"That is one possible instinct", response.data)

    def test_aptitude_result_is_persisted(self):
        self.register_student()
        with portal.connect_db() as db:
            question = db.execute("SELECT * FROM aptitude_questions LIMIT 1").fetchone()
            self.assertTrue(all(question[key] for key in ("option_a", "option_b", "option_c", "option_d")))
        self.client.post("/aptitude", data={"action": "start", "category": "Mixed", "difficulty": "Easy"})
        response = self.client.post("/aptitude", data={"action": "submit"}, follow_redirects=True)
        self.assertIn(b"0 /", response.data)
        with portal.connect_db() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM test_results").fetchone()[0], 1)

    def test_admin_can_add_reference_content(self):
        response = self.client.post("/admin/login", data={"username": "admin", "password": "admin12345"}, follow_redirects=True)
        self.assertIn(b"Pathfinder administration", response.data)
        self.client.post("/admin", data={
            "entity": "career", "title": "Test Career", "field": "Testing", "description": "A test role",
            "skills": "careful reading", "tools": "checklists", "responsibilities": "Review workflows", "growth": "Analyst to lead",
        })
        with portal.connect_db() as db:
            career = db.execute("SELECT id FROM careers WHERE title=?", ("Test Career",)).fetchone()
            self.assertIsNotNone(career)
        response = self.client.get(f"/admin/edit/career/{career['id']}")
        self.assertEqual(response.status_code, 200)

    def test_admin_can_edit_question_and_reject_invalid_answer(self):
        self.client.post("/admin/login", data={"username": "admin", "password": "admin12345"})
        with portal.connect_db() as db:
            question = db.execute("SELECT id,option_a,option_b,option_c,option_d FROM aptitude_questions LIMIT 1").fetchone()
        response = self.client.post(f"/admin/edit/question/{question['id']}", data={
            "category": "Quantitative", "difficulty": "Easy", "prompt": "Edited question",
            "answer": "not an option", "option_a": question["option_a"], "option_b": question["option_b"],
            "option_c": question["option_c"], "option_d": question["option_d"], "explanation": "Review the arithmetic.",
        }, follow_redirects=True)
        self.assertIn(b"must exactly match", response.data)
        with portal.connect_db() as db:
            original = db.execute("SELECT prompt FROM aptitude_questions WHERE id=?", (question["id"],)).fetchone()
        self.assertNotEqual(original["prompt"], "Edited question")


if __name__ == "__main__":
    unittest.main()
