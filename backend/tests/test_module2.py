"""Comprehensive test suite for Module 2: AI-Powered Candidate Assessment & Interview Management."""

import os
import tempfile
import unittest

_tmp_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp_db.close()
os.environ["USE_SQLITE_FALLBACK"] = "true"
os.environ["SQLITE_PATH"] = _tmp_db.name
os.environ["JWT_SECRET_KEY"] = "test-jwt-secret"
os.environ["MODULE1_API_KEY"] = "test-mod1-key"

from app import create_app  # noqa: E402


class Module2TestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.client = cls.app.test_client()

    @classmethod
    def tearDownClass(cls):
        if os.path.exists(_tmp_db.name):
            os.remove(_tmp_db.name)

    def _get_candidate_headers(self):
        resp = self.client.post(
            "/api/auth/verify",
            json={
                "invitation_token": "INV-JAVA-2026-001",
                "email": "aarav.sharma@example.com",
                "verification_code": "JAVA2026",
                "password": "Password123!",
            },
        )
        self.assertEqual(resp.status_code, 200)
        token = resp.get_json()["access_token"]
        return {"Authorization": f"Bearer {token}"}

    def _get_recruiter_headers(self):
        resp = self.client.post(
            "/api/auth/recruiter-login",
            json={"email": "recruiter@apexcloud.example", "name": "Tech Recruiter"},
        )
        self.assertEqual(resp.status_code, 200)
        token = resp.get_json()["access_token"]
        return {"Authorization": f"Bearer {token}"}

    def test_01_health_and_invitation_inspection(self):
        res = self.client.get("/api/health")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.get_json()["status"], "ok")

        inv = self.client.get("/api/auth/invite/INV-JAVA-2026-001")
        self.assertEqual(inv.status_code, 200)
        self.assertEqual(inv.get_json()["job_title"], "Java Developer")

        bad_inv = self.client.get("/api/auth/invite/DOES-NOT-EXIST")
        self.assertEqual(bad_inv.status_code, 404)

        demo = self.client.get("/api/auth/demo-invitations")
        self.assertEqual(demo.status_code, 200)
        self.assertGreaterEqual(len(demo.get_json()["invitations"]), 3)

    def test_02_auth_guards_dashboard_job_and_profile(self):
        # Unauthenticated dashboard access should return 401
        unauth = self.client.get("/api/candidate/dashboard")
        self.assertEqual(unauth.status_code, 401)

        # Wrong verification code should return 401
        wrong_code = self.client.post(
            "/api/auth/verify",
            json={
                "invitation_token": "INV-JAVA-2026-001",
                "email": "aarav.sharma@example.com",
                "verification_code": "WRONGCODE",
            },
        )
        self.assertEqual(wrong_code.status_code, 401)

        headers = self._get_candidate_headers()

        # Candidate should not be allowed to access Recruiter integration routes
        forbidden = self.client.get("/api/integration/results", headers=headers)
        self.assertEqual(forbidden.status_code, 403)

        # Login with password
        login_res = self.client.post(
            "/api/auth/login",
            json={"email": "aarav.sharma@example.com", "password": "Password123!"},
        )
        self.assertEqual(login_res.status_code, 200)

        dash = self.client.get("/api/candidate/dashboard", headers=headers)
        self.assertEqual(dash.status_code, 200)
        self.assertEqual(dash.get_json()["dashboard"]["company_name"], "ApexCloud Technologies")

        jd = self.client.get("/api/candidate/job-details", headers=headers)
        self.assertEqual(jd.status_code, 200)
        self.assertIn("Java", jd.get_json()["required_skills"])

        update = self.client.put(
            "/api/candidate/profile",
            headers=headers,
            json={
                "full_name": "Aarav Sharma",
                "phone": "+91-9999988888",
                "skills": ["Java", "Spring Boot", "MySQL"],
                "experience_years": 3.0,
                "resume_url": "https://example.com/aarav.pdf",
                "portfolio_url": "https://github.com/aarav",
                "bio": "Updated Java engineer profile",
            },
        )
        self.assertEqual(update.status_code, 200)
        self.assertEqual(update.get_json()["phone"], "+91-9999988888")

    def test_03_mcq_assessment_save_and_submit(self):
        headers = self._get_candidate_headers()
        start = self.client.post("/api/assessments/mcq/start", headers=headers)
        self.assertEqual(start.status_code, 200)
        questions = start.get_json()["questions"]
        self.assertEqual(len(questions), 12)
        self.assertNotIn("correct_option_index", questions[0])

        save = self.client.post(
            "/api/assessments/mcq/save",
            headers=headers,
            json={"answers": {str(questions[0]["id"]): 1}},
        )
        self.assertEqual(save.status_code, 200)
        self.assertTrue(save.get_json()["saved"])

        # Answer all 12 correctly (known key indices from seed)
        correct_answers = {
            "1": 1, "2": 2, "3": 1,
            "4": 1, "5": 1, "6": 1,
            "7": 2, "8": 1, "9": 0,
            "10": 2, "11": 1, "12": 2,
        }
        submit = self.client.post("/api/assessments/mcq/submit", headers=headers, json={"answers": correct_answers})
        self.assertEqual(submit.status_code, 200)
        data = submit.get_json()
        self.assertEqual(data["status"], "Submitted")
        self.assertEqual(data["result"]["score_percent"], 100.0)
        self.assertEqual(
            set(data["result"]["category_breakdown"].keys()),
            {"Technical", "Programming Fundamentals", "Database and SQL", "Aptitude"},
        )

    def test_04_coding_assessment_all_problems(self):
        headers = self._get_candidate_headers()
        probs = self.client.get("/api/assessments/coding", headers=headers)
        self.assertEqual(probs.status_code, 200)
        self.assertEqual(len(probs.get_json()["problems"]), 2)

        bad_lang = self.client.post(
            "/api/assessments/coding/run",
            headers=headers,
            json={"problem_id": 1, "language": "ruby", "source_code": "puts 1"},
        )
        self.assertEqual(bad_lang.status_code, 400)

        two_sum_code = (
            "n = int(input())\n"
            "nums = list(map(int, input().split()))\n"
            "target = int(input())\n"
            "seen = {}\n"
            "for i, x in enumerate(nums):\n"
            "    if target - x in seen:\n"
            "        print(seen[target - x], i)\n"
            "        break\n"
            "    seen[x] = i\n"
        )
        run_res = self.client.post(
            "/api/assessments/coding/run",
            headers=headers,
            json={"problem_id": 1, "language": "python", "source_code": two_sum_code},
        )
        self.assertEqual(run_res.status_code, 200)
        self.assertEqual(run_res.get_json()["passed_test_cases"], 2)

        sub_1 = self.client.post(
            "/api/assessments/coding/submit",
            headers=headers,
            json={"problem_id": 1, "language": "python", "source_code": two_sum_code},
        )
        self.assertEqual(sub_1.status_code, 200)
        self.assertEqual(sub_1.get_json()["status"], "Accepted")
        self.assertEqual(sub_1.get_json()["score_percent"], 100.0)

        brackets_code = (
            "s = input().strip()\n"
            "st = []\n"
            "pairs = {')': '(', '}': '{', ']': '['}\n"
            "ok = True\n"
            "for ch in s:\n"
            "    if ch in '({[':\n"
            "        st.append(ch)\n"
            "    elif ch in pairs:\n"
            "        if not st or st.pop() != pairs[ch]:\n"
            "            ok = False\n"
            "            break\n"
            "print('true' if ok and not st else 'false')\n"
        )
        sub_2 = self.client.post(
            "/api/assessments/coding/submit",
            headers=headers,
            json={"problem_id": 2, "language": "python", "source_code": brackets_code},
        )
        self.assertEqual(sub_2.status_code, 200)
        self.assertEqual(sub_2.get_json()["status"], "Accepted")
        self.assertEqual(sub_2.get_json()["score_percent"], 100.0)

    def test_05_ai_interview_and_consolidated_report(self):
        headers = self._get_candidate_headers()
        init_res = self.client.get("/api/assessments/ai-interview", headers=headers)
        self.assertEqual(init_res.status_code, 200)
        questions = init_res.get_json()["questions"]
        self.assertEqual(len(questions), 4)

        sample_answers = [
            "JVM is the Java Virtual Machine executing bytecode. JRE includes JVM and standard libraries. JDK includes JRE plus compiler and development tools.",
            "Object-oriented programming models software via classes and objects using encapsulation, inheritance, polymorphism, and abstraction.",
            "ArrayList uses a dynamic array offering O(1) random access while LinkedList uses doubly linked nodes favoring frequent insertions and deletions with more memory overhead.",
            "Optimize MySQL queries using proper indexes, EXPLAIN plans, avoiding N+1 queries, tuning joins, and using connection pooling.",
        ]
        for q, ans in zip(questions, sample_answers):
            ans_res = self.client.post(
                "/api/assessments/ai-interview/answer",
                headers=headers,
                json={"question_id": q["id"], "input_mode": "voice", "answer_text": ans},
            )
            self.assertEqual(ans_res.status_code, 200)
            self.assertGreater(ans_res.get_json()["evaluated_response"]["score"], 70)

        done_res = self.client.post("/api/assessments/ai-interview/complete", headers=headers)
        self.assertEqual(done_res.status_code, 200)
        self.assertEqual(done_res.get_json()["session"]["status"], "Completed")

        rep_res = self.client.get("/api/reports/performance", headers=headers)
        self.assertEqual(rep_res.status_code, 200)
        scores = rep_res.get_json()["scores"]
        self.assertEqual(scores["mcq_test"], 100.0)
        self.assertEqual(scores["coding_test"], 100.0)
        self.assertGreater(scores["ai_interview"], 70.0)
        self.assertGreater(scores["overall_score"], 90.0)

    def test_06_video_interview_webrtc_and_recruiter_integration(self):
        cand_headers = self._get_candidate_headers()
        rec_headers = self._get_recruiter_headers()

        sched = self.client.post(
            "/api/video-interviews/schedule",
            headers=cand_headers,
            json={"interviewer_name": "Tech Lead", "scheduled_at": "2026-12-20T14:00", "duration_minutes": 45},
        )
        self.assertEqual(sched.status_code, 201)
        interview = sched.get_json()["interview"]
        room_id = interview["room_id"]

        # Candidate joins and sends chat/offer; Recruiter polls signals
        self.client.post(
            f"/api/video-interviews/room/{room_id}/signal",
            headers=cand_headers,
            json={"sender_id": "cand-peer", "signal_type": "join", "payload": {"name": "Aarav"}},
        )
        self.client.post(
            f"/api/video-interviews/room/{room_id}/signal",
            headers=cand_headers,
            json={"sender_id": "cand-peer", "signal_type": "offer", "payload": {"sdp": "dummy-sdp"}},
        )
        poll = self.client.get(
            f"/api/video-interviews/room/{room_id}/signals?after_id=0&sender_id=rec-peer",
            headers=rec_headers,
        )
        self.assertEqual(poll.status_code, 200)
        self.assertEqual(len(poll.get_json()["signals"]), 2)

        patch_status = self.client.patch(
            f"/api/video-interviews/{interview['id']}/status",
            headers=rec_headers,
            json={"status": "Completed"},
        )
        self.assertEqual(patch_status.status_code, 200)
        self.assertEqual(patch_status.get_json()["interview"]["status"], "Completed")

        # Module 1 shared API: create invitation, list results, detail, compare, and update decision
        mod1_headers = {"X-Module-API-Key": "test-mod1-key"}
        create_inv = self.client.post(
            "/api/integration/invitations",
            headers=mod1_headers,
            json={
                "full_name": "Kiran Rao",
                "email": "kiran.rao@example.com",
                "company_name": "CloudNine",
                "job_title": "Java Developer",
                "job_description": "Core Java and MySQL backend developer",
                "required_skills": ["Java", "MySQL"],
            },
        )
        self.assertEqual(create_inv.status_code, 201)
        new_inv_id = create_inv.get_json()["invitation_id"]

        results = self.client.get("/api/integration/results", headers=rec_headers)
        self.assertEqual(results.status_code, 200)
        self.assertGreaterEqual(results.get_json()["total"], 4)

        detail = self.client.get("/api/integration/results/1", headers=rec_headers)
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(len(detail.get_json()["coding_submissions"]), 2)

        compare = self.client.get("/api/integration/compare?ids=1,3", headers=rec_headers)
        self.assertEqual(compare.status_code, 200)
        self.assertEqual(len(compare.get_json()["comparison"]), 2)

        dec = self.client.patch(
            f"/api/integration/decisions/{new_inv_id}",
            headers=mod1_headers,
            json={"recruiter_decision": "Shortlisted", "recruiter_notes": "Invited for round 2"},
        )
        self.assertEqual(dec.status_code, 200)
        self.assertEqual(dec.get_json()["recruiter_decision"], "Shortlisted")


if __name__ == "__main__":
    unittest.main()
