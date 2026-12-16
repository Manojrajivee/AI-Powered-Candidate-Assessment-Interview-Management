"""Shared Module 1 <-> Module 2 Integration APIs & Recruiter Dashboard endpoints."""

from datetime import datetime, timedelta, timezone
import secrets
import uuid

from flask import Blueprint, jsonify, request

from config import Config
from db import execute_query, fetch_all, fetch_one, parse_json_field, serialize_json
from services.evaluator_service import recalculate_performance_report
from services.jwt_service import recruiter_or_api_key_required

integration_bp = Blueprint("integration", __name__, url_prefix="/api/integration")

VALID_DECISIONS = {
    "Pending Review",
    "Shortlisted",
    "Interview Scheduled",
    "Selected",
    "On Hold",
    "Rejected",
}


@integration_bp.post("/invitations")
@recruiter_or_api_key_required
def create_invitation_from_module1():
    """Receive shortlisted candidate + job details from Module 1 and generate a unique invitation link."""
    data = request.get_json(silent=True) or {}
    full_name = (data.get("full_name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    company_name = (data.get("company_name") or "Partner Company").strip()
    job_title = (data.get("job_title") or "").strip()
    job_description = (data.get("job_description") or "").strip()
    required_skills = data.get("required_skills", [])
    if isinstance(required_skills, str):
        required_skills = [s.strip() for s in required_skills.split(",") if s.strip()]
    assessment_instructions = (
        data.get("assessment_instructions")
        or "Complete the MCQ Assessment, Technical Coding Challenge, and AI Preliminary Interview before the deadline."
    ).strip()
    external_candidate_id = (data.get("external_candidate_id") or f"MOD1-{uuid.uuid4().hex[:6].upper()}").strip()
    deadline_days = int(data.get("deadline_days") or 7)

    if not full_name or not email or not job_title or not job_description:
        return jsonify({"error": "full_name, email, job_title, and job_description are required"}), 400

    verification_code = (data.get("verification_code") or secrets.token_hex(3).upper()).strip()
    existing_cand = fetch_one("SELECT id FROM candidates WHERE LOWER(email) = %s", (email,))

    if existing_cand:
        candidate_id = existing_cand["id"]
        execute_query(
            "UPDATE candidates SET full_name = %s, skills = %s, verification_code = %s WHERE id = %s",
            (full_name, serialize_json(required_skills), verification_code, candidate_id),
        )
    else:
        candidate_id = execute_query(
            """INSERT INTO candidates
               (external_candidate_id, full_name, email, skills, identity_verified, verification_code)
               VALUES (%s, %s, %s, %s, 0, %s)""",
            (external_candidate_id, full_name, email, serialize_json(required_skills), verification_code),
        )

    invitation_token = f"INV-{uuid.uuid4().hex[:10].upper()}"
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    fmt = "%Y-%m-%d %H:%M:%S"
    invitation_id = execute_query(
        """INSERT INTO invitations
           (candidate_id, invitation_token, company_name, job_title, job_description,
            required_skills, assessment_instructions, available_from, deadline_at,
            application_status, recruiter_decision)
           VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, 'Invited', 'Pending Review')""",
        (
            candidate_id,
            invitation_token,
            company_name,
            job_title,
            job_description,
            serialize_json(required_skills),
            assessment_instructions,
            now.strftime(fmt),
            (now + timedelta(days=deadline_days)).strftime(fmt),
        ),
    )

    invitation_link = f"{Config.FRONTEND_BASE_URL}/invite/{invitation_token}"
    return jsonify({
        "invitation_id": invitation_id,
        "candidate_id": candidate_id,
        "external_candidate_id": external_candidate_id,
        "invitation_token": invitation_token,
        "invitation_link": invitation_link,
        "verification_code": verification_code,
        "status": "Invited",
    }), 201


@integration_bp.get("/results")
@recruiter_or_api_key_required
def list_all_candidate_results():
    """Return consolidated assessment results across all invited candidates for Module 1 & Recruiter Dashboard."""
    rows = fetch_all(
        """SELECT i.id AS invitation_id, i.invitation_token, i.company_name, i.job_title,
                  i.application_status, i.recruiter_decision, i.recruiter_notes, i.deadline_at,
                  c.id AS candidate_id, c.external_candidate_id, c.full_name, c.email, c.skills,
                  pr.mcq_score_percent, pr.coding_score_percent, pr.ai_interview_score_percent,
                  pr.overall_score_percent, pr.technical_knowledge_score, pr.synced_to_module1, pr.generated_at,
                  mcq.status AS mcq_status,
                  ai.status AS ai_status,
                  (SELECT COUNT(DISTINCT problem_id) FROM coding_submissions cs WHERE cs.invitation_id = i.id) AS coding_attempted,
                  (SELECT COUNT(*) FROM coding_problems) AS coding_total,
                  (SELECT status FROM video_interviews vi WHERE vi.invitation_id = i.id ORDER BY vi.id DESC LIMIT 1) AS video_status,
                  (SELECT scheduled_at FROM video_interviews vi WHERE vi.invitation_id = i.id ORDER BY vi.id DESC LIMIT 1) AS video_scheduled_at,
                  (SELECT room_id FROM video_interviews vi WHERE vi.invitation_id = i.id ORDER BY vi.id DESC LIMIT 1) AS video_room_id
           FROM invitations i
           JOIN candidates c ON c.id = i.candidate_id
           LEFT JOIN performance_reports pr ON pr.invitation_id = i.id
           LEFT JOIN mcq_attempts mcq ON mcq.invitation_id = i.id
           LEFT JOIN ai_interview_sessions ai ON ai.invitation_id = i.id
           ORDER BY COALESCE(pr.overall_score_percent, 0) DESC, i.id DESC"""
    )

    results = []
    for r in rows:
        results.append({
            "invitation_id": r["invitation_id"],
            "invitation_token": r["invitation_token"],
            "candidate_id": r["candidate_id"],
            "external_candidate_id": r["external_candidate_id"],
            "full_name": r["full_name"],
            "email": r["email"],
            "skills": parse_json_field(r["skills"], []),
            "company_name": r["company_name"],
            "job_title": r["job_title"],
            "application_status": r["application_status"],
            "recruiter_decision": r["recruiter_decision"],
            "recruiter_notes": r["recruiter_notes"] or "",
            "deadline_at": str(r["deadline_at"]),
            "completion": {
                "mcq_status": r["mcq_status"] or "Not Started",
                "coding_attempted": r["coding_attempted"] or 0,
                "coding_total": r["coding_total"] or 0,
                "ai_interview_status": r["ai_status"] or "Not Started",
                "video_interview_status": r["video_status"] or "Not Scheduled",
                "video_scheduled_at": str(r["video_scheduled_at"]) if r["video_scheduled_at"] else None,
                "video_room_id": r["video_room_id"],
            },
            "scores": {
                "mcq_test": float(r["mcq_score_percent"] or 0),
                "coding_test": float(r["coding_score_percent"] or 0),
                "ai_interview": float(r["ai_interview_score_percent"] or 0),
                "overall_score": float(r["overall_score_percent"] or 0),
                "technical_knowledge": float(r["technical_knowledge_score"] or 0),
            },
            "synced_to_module1": bool(r["synced_to_module1"]),
            "report_generated_at": str(r["generated_at"]) if r["generated_at"] else None,
        })

    return jsonify({"candidates": results, "total": len(results)})


@integration_bp.get("/results/<int:invitation_id>")
@recruiter_or_api_key_required
def get_candidate_detailed_result(invitation_id: int):
    """Detailed breakdown for a single candidate: MCQ, coding source code, AI interview responses, and report."""
    row = fetch_one(
        """SELECT i.*, c.external_candidate_id, c.full_name, c.email, c.phone, c.skills,
                  c.experience_years, c.resume_url, c.portfolio_url
           FROM invitations i
           JOIN candidates c ON c.id = i.candidate_id
           WHERE i.id = %s""",
        (invitation_id,),
    )
    if not row:
        return jsonify({"error": "Candidate invitation not found"}), 404

    report = fetch_one("SELECT * FROM performance_reports WHERE invitation_id = %s", (invitation_id,))
    if not report:
        recalculate_performance_report(invitation_id)
        report = fetch_one("SELECT * FROM performance_reports WHERE invitation_id = %s", (invitation_id,))

    coding_subs = fetch_all(
        """SELECT cs.*, cp.title AS problem_title, cp.difficulty
           FROM coding_submissions cs
           JOIN coding_problems cp ON cp.id = cs.problem_id
           WHERE cs.invitation_id = %s
           ORDER BY cs.submitted_at DESC""",
        (invitation_id,),
    )
    ai_sess = fetch_one("SELECT * FROM ai_interview_sessions WHERE invitation_id = %s", (invitation_id,))
    video_list = fetch_all("SELECT * FROM video_interviews WHERE invitation_id = %s ORDER BY scheduled_at DESC", (invitation_id,))

    return jsonify({
        "invitation_id": invitation_id,
        "external_candidate_id": row["external_candidate_id"],
        "candidate": {
            "full_name": row["full_name"],
            "email": row["email"],
            "phone": row["phone"] or "",
            "skills": parse_json_field(row["skills"], []),
            "experience_years": float(row["experience_years"] or 0),
            "resume_url": row["resume_url"] or "",
            "portfolio_url": row["portfolio_url"] or "",
        },
        "job": {
            "company_name": row["company_name"],
            "job_title": row["job_title"],
            "application_status": row["application_status"],
            "recruiter_decision": row["recruiter_decision"],
            "recruiter_notes": row["recruiter_notes"] or "",
        },
        "scores": {
            "mcq_test": float(report["mcq_score_percent"]),
            "coding_test": float(report["coding_score_percent"]),
            "ai_interview": float(report["ai_interview_score_percent"]),
            "overall_score": float(report["overall_score_percent"]),
            "technical_knowledge": float(report["technical_knowledge_score"]),
        },
        "report_summary": parse_json_field(report["report_summary_json"], {}),
        "coding_submissions": [
            {
                "id": s["id"],
                "problem_id": s["problem_id"],
                "problem_title": s["problem_title"],
                "difficulty": s["difficulty"],
                "language": s["language"],
                "source_code": s["source_code"],
                "status": s["status"],
                "passed_test_cases": s["passed_test_cases"],
                "total_test_cases": s["total_test_cases"],
                "score_percent": float(s["score_percent"]),
                "execution_mode": s["execution_mode"],
                "submitted_at": str(s["submitted_at"]),
            }
            for s in coding_subs
        ],
        "ai_interview": {
            "status": ai_sess["status"],
            "overall_score_percent": float(ai_sess["overall_score_percent"]),
            "summary_feedback": ai_sess["summary_feedback"] or "",
            "responses": parse_json_field(ai_sess["responses_json"], []),
        } if ai_sess else None,
        "video_interviews": [
            {
                "id": v["id"],
                "room_id": v["room_id"],
                "interviewer_name": v["interviewer_name"],
                "scheduled_at": str(v["scheduled_at"]),
                "meeting_link": v["meeting_link"],
                "status": v["status"],
            }
            for v in video_list
        ],
    })


@integration_bp.get("/compare")
@recruiter_or_api_key_required
def compare_candidates():
    """Compare multiple candidates side-by-side by comma-separated invitation_ids."""
    ids_param = (request.args.get("ids") or "").strip()
    if ids_param:
        ids = [int(x) for x in ids_param.split(",") if x.strip().isdigit()]
    else:
        rows = fetch_all("SELECT id FROM invitations ORDER BY id ASC LIMIT 5")
        ids = [r["id"] for r in rows]

    comparison = []
    for inv_id in ids:
        row = fetch_one(
            """SELECT i.id AS invitation_id, i.job_title, i.company_name, i.application_status,
                      i.recruiter_decision, c.full_name, c.experience_years, c.skills,
                      pr.mcq_score_percent, pr.coding_score_percent, pr.ai_interview_score_percent,
                      pr.overall_score_percent, pr.technical_knowledge_score
               FROM invitations i
               JOIN candidates c ON c.id = i.candidate_id
               LEFT JOIN performance_reports pr ON pr.invitation_id = i.id
               WHERE i.id = %s""",
            (inv_id,),
        )
        if row:
            comparison.append({
                "invitation_id": row["invitation_id"],
                "full_name": row["full_name"],
                "job_title": row["job_title"],
                "company_name": row["company_name"],
                "experience_years": float(row["experience_years"] or 0),
                "skills": parse_json_field(row["skills"], []),
                "application_status": row["application_status"],
                "recruiter_decision": row["recruiter_decision"],
                "mcq_test": float(row["mcq_score_percent"] or 0),
                "coding_test": float(row["coding_score_percent"] or 0),
                "ai_interview": float(row["ai_interview_score_percent"] or 0),
                "overall_score": float(row["overall_score_percent"] or 0),
                "technical_knowledge": float(row["technical_knowledge_score"] or 0),
            })

    return jsonify({"comparison": comparison})


@integration_bp.patch("/decisions/<int:invitation_id>")
@recruiter_or_api_key_required
def update_recruitment_decision(invitation_id: int):
    """Update recruiter hiring decision and sync status."""
    data = request.get_json(silent=True) or {}
    decision = (data.get("recruiter_decision") or "").strip()
    notes = data.get("recruiter_notes")
    application_status = (data.get("application_status") or "").strip()

    if decision and decision not in VALID_DECISIONS:
        return jsonify({"error": f"Invalid decision. Allowed: {sorted(VALID_DECISIONS)}"}), 400

    existing = fetch_one("SELECT * FROM invitations WHERE id = %s", (invitation_id,))
    if not existing:
        return jsonify({"error": "Invitation not found"}), 404

    new_decision = decision or existing["recruiter_decision"]
    new_notes = notes if notes is not None else existing["recruiter_notes"]
    new_app_status = application_status or (
        new_decision if new_decision in ("Shortlisted", "Interview Scheduled", "Selected", "On Hold", "Rejected")
        else existing["application_status"]
    )

    execute_query(
        """UPDATE invitations
           SET recruiter_decision = %s, recruiter_notes = %s, application_status = %s
           WHERE id = %s""",
        (new_decision, new_notes, new_app_status, invitation_id),
    )

    execute_query(
        "UPDATE performance_reports SET synced_to_module1 = 1 WHERE invitation_id = %s",
        (invitation_id,),
    )

    return jsonify({
        "invitation_id": invitation_id,
        "recruiter_decision": new_decision,
        "application_status": new_app_status,
        "recruiter_notes": new_notes or "",
        "synced_to_module1": True,
    })
