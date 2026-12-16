"""Automated Assessment Evaluation and Candidate Performance Report routes."""

from flask import Blueprint, g, jsonify

from db import fetch_all, fetch_one, parse_json_field
from services.evaluator_service import recalculate_performance_report
from services.jwt_service import candidate_required

evaluation_bp = Blueprint("reports", __name__, url_prefix="/api/reports")


@evaluation_bp.get("/performance")
@candidate_required
def get_performance_report():
    invitation_id = g.current_user.get("invitation_id")
    report = fetch_one("SELECT * FROM performance_reports WHERE invitation_id = %s", (invitation_id,))
    invitation = fetch_one(
        """SELECT i.company_name, i.job_title, i.application_status, i.recruiter_decision,
                  i.recruiter_notes, c.full_name, c.email
           FROM invitations i
           JOIN candidates c ON c.id = i.candidate_id
           WHERE i.id = %s""",
        (invitation_id,),
    )
    if not invitation:
        return jsonify({"error": "Invitation not found"}), 404

    if not report:
        computed = recalculate_performance_report(invitation_id)
        report = fetch_one("SELECT * FROM performance_reports WHERE invitation_id = %s", (invitation_id,))
        summary = computed["summary"]
    else:
        summary = parse_json_field(report["report_summary_json"], {})

    coding_subs = fetch_all(
        """SELECT cs.problem_id, cp.title, cs.language, cs.status, cs.passed_test_cases,
                  cs.total_test_cases, cs.score_percent, cs.submitted_at
           FROM coding_submissions cs
           JOIN coding_problems cp ON cp.id = cs.problem_id
           WHERE cs.invitation_id = %s
           ORDER BY cs.submitted_at DESC""",
        (invitation_id,),
    )
    ai_sess = fetch_one(
        "SELECT status, overall_score_percent, summary_feedback, responses_json FROM ai_interview_sessions WHERE invitation_id = %s",
        (invitation_id,),
    )
    video = fetch_one(
        "SELECT room_id, interviewer_name, scheduled_at, status FROM video_interviews WHERE invitation_id = %s ORDER BY id DESC LIMIT 1",
        (invitation_id,),
    )

    return jsonify({
        "candidate": {
            "full_name": invitation["full_name"],
            "email": invitation["email"],
            "company_name": invitation["company_name"],
            "job_title": invitation["job_title"],
            "application_status": invitation["application_status"],
            "recruiter_decision": invitation["recruiter_decision"],
            "recruiter_notes": invitation["recruiter_notes"] or "",
        },
        "scores": {
            "mcq_test": float(report["mcq_score_percent"]),
            "coding_test": float(report["coding_score_percent"]),
            "ai_interview": float(report["ai_interview_score_percent"]),
            "overall_score": float(report["overall_score_percent"]),
            "technical_knowledge": float(report["technical_knowledge_score"]),
        },
        "summary": summary,
        "coding_submissions": [
            {**s, "score_percent": float(s["score_percent"]), "submitted_at": str(s["submitted_at"])}
            for s in coding_subs
        ],
        "ai_interview": {
            "status": ai_sess["status"],
            "score_percent": float(ai_sess["overall_score_percent"]),
            "summary_feedback": ai_sess["summary_feedback"] or "",
            "responses": parse_json_field(ai_sess["responses_json"], []),
        } if ai_sess else None,
        "video_interview": {
            "room_id": video["room_id"],
            "interviewer_name": video["interviewer_name"],
            "scheduled_at": str(video["scheduled_at"]),
            "status": video["status"],
        } if video else None,
        "synced_to_module1": bool(report["synced_to_module1"]),
        "generated_at": str(report["generated_at"]),
    })


@evaluation_bp.post("/evaluate")
@candidate_required
def trigger_evaluation():
    invitation_id = g.current_user.get("invitation_id")
    recalculate_performance_report(invitation_id)
    return get_performance_report()
