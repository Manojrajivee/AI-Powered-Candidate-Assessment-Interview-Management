"""Python Automated Assessment Evaluation engine and Module 1 webhook sync."""

import requests

from config import Config
from db import execute_query, fetch_all, fetch_one, parse_json_field, serialize_json


def recalculate_performance_report(invitation_id: int) -> dict:
    """Aggregate MCQ, Coding, and AI Interview scores into a consolidated performance report."""
    invitation = fetch_one(
        """SELECT i.*, c.full_name, c.email, c.external_candidate_id
           FROM invitations i
           JOIN candidates c ON c.id = i.candidate_id
           WHERE i.id = %s""",
        (invitation_id,),
    )
    if not invitation:
        raise ValueError(f"Invitation {invitation_id} not found")

    # 1. MCQ Score
    mcq_attempt = fetch_one(
        "SELECT * FROM mcq_attempts WHERE invitation_id = %s",
        (invitation_id,),
    )
    mcq_completed = bool(mcq_attempt and mcq_attempt["status"] == "Submitted")
    mcq_score = float(mcq_attempt["score_percent"]) if mcq_completed else 0.0
    mcq_breakdown = parse_json_field(mcq_attempt["category_breakdown_json"], {}) if mcq_attempt else {}

    # 2. Coding Score (average of best submission per coding problem)
    problems = fetch_all("SELECT id, title FROM coding_problems ORDER BY id ASC")
    submissions = fetch_all(
        """SELECT problem_id, MAX(score_percent) AS best_score
           FROM coding_submissions
           WHERE invitation_id = %s
           GROUP BY problem_id""",
        (invitation_id,),
    )
    best_by_problem = {row["problem_id"]: float(row["best_score"]) for row in submissions}
    coding_completed = len(best_by_problem) > 0
    if problems and coding_completed:
        coding_score = round(
            sum(best_by_problem.get(p["id"], 0.0) for p in problems) / len(problems),
            2,
        )
    else:
        coding_score = 0.0

    # 3. AI Interview Score
    ai_session = fetch_one(
        "SELECT * FROM ai_interview_sessions WHERE invitation_id = %s",
        (invitation_id,),
    )
    ai_completed = bool(ai_session and ai_session["status"] == "Completed")
    ai_score = float(ai_session["overall_score_percent"]) if ai_completed else 0.0

    # Overall Score (arithmetic mean of completed sections; 0 if none)
    completed_scores = []
    if mcq_completed:
        completed_scores.append(mcq_score)
    if coding_completed:
        completed_scores.append(coding_score)
    if ai_completed:
        completed_scores.append(ai_score)

    overall_score = round(sum(completed_scores) / len(completed_scores), 2) if completed_scores else 0.0

    # Technical knowledge combines technical MCQ categories + coding + AI interview
    tech_parts = []
    for cat in ("Technical", "Programming Fundamentals", "Database and SQL"):
        if cat in mcq_breakdown:
            tech_parts.append(float(mcq_breakdown[cat].get("percent", 0.0)))
    if coding_completed:
        tech_parts.append(coding_score)
    if ai_completed:
        tech_parts.append(ai_score)
    technical_knowledge_score = round(sum(tech_parts) / len(tech_parts), 2) if tech_parts else overall_score

    strengths = []
    improvements = []
    if mcq_completed:
        if mcq_score >= 75:
            strengths.append(f"Strong objective assessment performance ({mcq_score}%).")
        else:
            improvements.append(f"Strengthen core MCQ fundamentals ({mcq_score}%).")
    if coding_completed:
        if coding_score >= 75:
            strengths.append(f"Solid algorithmic & coding test-case pass rate ({coding_score}%).")
        else:
            improvements.append(f"Practice edge cases and time complexity in coding ({coding_score}%).")
    if ai_completed:
        if ai_score >= 75:
            strengths.append(f"Clear technical articulation in AI preliminary interview ({ai_score}%).")
        else:
            improvements.append(f"Provide deeper technical examples in interview answers ({ai_score}%).")

    recommendation = (
        "Strongly Recommended for Final Video Interview" if overall_score >= 80
        else "Recommended for Recruiter Review" if overall_score >= 60
        else "Needs Further Screening" if completed_scores
        else "Assessment Pending"
    )

    summary_payload = {
        "strengths": strengths or ["Assessments are currently in progress."],
        "improvements": improvements or ["Complete all modules for full diagnostic insights."],
        "recommendation": recommendation,
        "completion": {
            "mcq_completed": mcq_completed,
            "coding_completed": coding_completed,
            "ai_interview_completed": ai_completed,
        },
        "mcq_category_breakdown": mcq_breakdown,
    }

    existing = fetch_one(
        "SELECT id FROM performance_reports WHERE invitation_id = %s",
        (invitation_id,),
    )
    if existing:
        execute_query(
            """UPDATE performance_reports
               SET mcq_score_percent = %s,
                   coding_score_percent = %s,
                   ai_interview_score_percent = %s,
                   overall_score_percent = %s,
                   technical_knowledge_score = %s,
                   report_summary_json = %s,
                   generated_at = CURRENT_TIMESTAMP
               WHERE invitation_id = %s""",
            (
                mcq_score,
                coding_score,
                ai_score,
                overall_score,
                technical_knowledge_score,
                serialize_json(summary_payload),
                invitation_id,
            ),
        )
    else:
        execute_query(
            """INSERT INTO performance_reports
               (invitation_id, mcq_score_percent, coding_score_percent, ai_interview_score_percent,
                overall_score_percent, technical_knowledge_score, report_summary_json, synced_to_module1)
               VALUES (%s, %s, %s, %s, %s, %s, %s, 0)""",
            (
                invitation_id,
                mcq_score,
                coding_score,
                ai_score,
                overall_score,
                technical_knowledge_score,
                serialize_json(summary_payload),
            ),
        )

    # Update application_status if all 3 assessments are completed
    if mcq_completed and coding_completed and ai_completed and invitation["application_status"] in ("Invited", "Verified", "Assessment In Progress"):
        execute_query(
            "UPDATE invitations SET application_status = 'Completed' WHERE id = %s",
            (invitation_id,),
        )
    elif (mcq_completed or coding_completed or ai_completed) and invitation["application_status"] in ("Invited", "Verified"):
        execute_query(
            "UPDATE invitations SET application_status = 'Assessment In Progress' WHERE id = %s",
            (invitation_id,),
        )

    # Optional webhook push to Module 1
    synced = 0
    if Config.MODULE1_WEBHOOK_URL:
        try:
            requests.post(
                Config.MODULE1_WEBHOOK_URL,
                json={
                    "external_candidate_id": invitation["external_candidate_id"],
                    "invitation_token": invitation["invitation_token"],
                    "mcq_score": mcq_score,
                    "coding_score": coding_score,
                    "ai_interview_score": ai_score,
                    "overall_score": overall_score,
                },
                headers={"X-Module-API-Key": Config.MODULE1_API_KEY},
                timeout=5,
            )
            synced = 1
            execute_query(
                "UPDATE performance_reports SET synced_to_module1 = 1 WHERE invitation_id = %s",
                (invitation_id,),
            )
        except Exception:
            synced = 0

    return {
        "invitation_id": invitation_id,
        "candidate_name": invitation["full_name"],
        "candidate_email": invitation["email"],
        "job_title": invitation["job_title"],
        "company_name": invitation["company_name"],
        "mcq_score_percent": mcq_score,
        "coding_score_percent": coding_score,
        "ai_interview_score_percent": ai_score,
        "overall_score_percent": overall_score,
        "technical_knowledge_score": technical_knowledge_score,
        "summary": summary_payload,
        "synced_to_module1": bool(synced),
    }
