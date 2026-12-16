"""Candidate Dashboard, Profile Management, and Assigned Job Details routes."""

from datetime import datetime, timezone
from flask import Blueprint, g, jsonify, request

from db import execute_query, fetch_all, fetch_one, parse_json_field, serialize_json
from services.jwt_service import candidate_required

candidate_bp = Blueprint("candidate", __name__, url_prefix="/api/candidate")


def _get_current_invitation():
    invitation_id = g.current_user.get("invitation_id")
    return fetch_one(
        """SELECT i.*, c.full_name, c.email, c.phone, c.skills, c.experience_years,
                  c.resume_url, c.portfolio_url, c.bio, c.identity_verified
           FROM invitations i
           JOIN candidates c ON c.id = i.candidate_id
           WHERE i.id = %s""",
        (invitation_id,),
    )


@candidate_bp.get("/dashboard")
@candidate_required
def get_dashboard():
    row = _get_current_invitation()
    if not row:
        return jsonify({"error": "Invitation not found"}), 404

    invitation_id = row["id"]
    mcq = fetch_one("SELECT status, score_percent, submitted_at FROM mcq_attempts WHERE invitation_id = %s", (invitation_id,))
    coding_subs = fetch_all(
        "SELECT problem_id, MAX(score_percent) AS best_score FROM coding_submissions WHERE invitation_id = %s GROUP BY problem_id",
        (invitation_id,),
    )
    total_problems = fetch_one("SELECT COUNT(*) AS cnt FROM coding_problems")
    ai_sess = fetch_one("SELECT status, overall_score_percent, completed_at FROM ai_interview_sessions WHERE invitation_id = %s", (invitation_id,))
    video = fetch_one(
        "SELECT id, room_id, interviewer_name, scheduled_at, duration_minutes, meeting_link, status FROM video_interviews WHERE invitation_id = %s ORDER BY id DESC LIMIT 1",
        (invitation_id,),
    )
    report = fetch_one("SELECT overall_score_percent, generated_at FROM performance_reports WHERE invitation_id = %s", (invitation_id,))

    now_str = datetime.now(timezone.utc).replace(tzinfo=None).strftime("%Y-%m-%d %H:%M:%S")
    is_available = str(row["available_from"]) <= now_str <= str(row["deadline_at"])

    return jsonify({
        "candidate": {
            "id": row["candidate_id"],
            "full_name": row["full_name"],
            "email": row["email"],
            "identity_verified": bool(row["identity_verified"]),
        },
        "dashboard": {
            "company_name": row["company_name"],
            "job_title": row["job_title"],
            "job_description": row["job_description"],
            "required_skills": parse_json_field(row["required_skills"], []),
            "assessment_instructions": row["assessment_instructions"],
            "available_from": str(row["available_from"]),
            "deadline_at": str(row["deadline_at"]),
            "test_availability": "Available Now" if is_available else "Check Assessment Window",
            "application_status": row["application_status"],
            "recruiter_decision": row["recruiter_decision"],
            "interview_schedule": {
                "id": video["id"],
                "room_id": video["room_id"],
                "interviewer_name": video["interviewer_name"],
                "scheduled_at": str(video["scheduled_at"]),
                "duration_minutes": video["duration_minutes"],
                "meeting_link": video["meeting_link"],
                "status": video["status"],
            } if video else None,
            "progress": {
                "mcq": {
                    "status": mcq["status"] if mcq else "Not Started",
                    "score_percent": float(mcq["score_percent"]) if mcq and mcq["status"] == "Submitted" else None,
                },
                "coding": {
                    "solved_or_attempted": len(coding_subs),
                    "total_problems": total_problems["cnt"] if total_problems else 0,
                    "status": "Completed" if coding_subs and total_problems and len(coding_subs) >= total_problems["cnt"] else ("In Progress" if coding_subs else "Not Started"),
                },
                "ai_interview": {
                    "status": ai_sess["status"] if ai_sess else "Not Started",
                    "score_percent": float(ai_sess["overall_score_percent"]) if ai_sess and ai_sess["status"] == "Completed" else None,
                },
                "performance_report": {
                    "available": bool(report),
                    "overall_score_percent": float(report["overall_score_percent"]) if report else None,
                },
            },
        },
    })


@candidate_bp.get("/job-details")
@candidate_required
def get_job_details():
    row = _get_current_invitation()
    if not row:
        return jsonify({"error": "Job details not found"}), 404
    return jsonify({
        "company_name": row["company_name"],
        "job_title": row["job_title"],
        "job_description": row["job_description"],
        "required_skills": parse_json_field(row["required_skills"], []),
        "assessment_instructions": row["assessment_instructions"],
        "available_from": str(row["available_from"]),
        "deadline_at": str(row["deadline_at"]),
        "application_status": row["application_status"],
    })


@candidate_bp.get("/profile")
@candidate_required
def get_profile():
    candidate_id = g.current_user.get("candidate_id")
    candidate = fetch_one("SELECT * FROM candidates WHERE id = %s", (candidate_id,))
    if not candidate:
        return jsonify({"error": "Candidate not found"}), 404
    return jsonify({
        "id": candidate["id"],
        "full_name": candidate["full_name"],
        "email": candidate["email"],
        "phone": candidate["phone"] or "",
        "skills": parse_json_field(candidate["skills"], []),
        "experience_years": float(candidate["experience_years"] or 0),
        "resume_url": candidate["resume_url"] or "",
        "portfolio_url": candidate["portfolio_url"] or "",
        "bio": candidate["bio"] or "",
        "identity_verified": bool(candidate["identity_verified"]),
    })


@candidate_bp.put("/profile")
@candidate_required
def update_profile():
    candidate_id = g.current_user.get("candidate_id")
    data = request.get_json(silent=True) or {}

    full_name = (data.get("full_name") or "").strip()
    phone = (data.get("phone") or "").strip()
    skills = data.get("skills", [])
    if isinstance(skills, str):
        skills = [s.strip() for s in skills.split(",") if s.strip()]
    experience_years = float(data.get("experience_years") or 0)
    resume_url = (data.get("resume_url") or "").strip()
    portfolio_url = (data.get("portfolio_url") or "").strip()
    bio = (data.get("bio") or "").strip()

    if not full_name:
        return jsonify({"error": "Full name is required"}), 400

    execute_query(
        """UPDATE candidates
           SET full_name = %s, phone = %s, skills = %s, experience_years = %s,
               resume_url = %s, portfolio_url = %s, bio = %s
           WHERE id = %s""",
        (full_name, phone, serialize_json(skills), experience_years, resume_url, portfolio_url, bio, candidate_id),
    )
    return get_profile()
