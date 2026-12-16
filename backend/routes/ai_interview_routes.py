"""AI-Powered Preliminary Interview routes (Gemini API + Text/Voice response evaluation)."""

from datetime import datetime, timezone
from flask import Blueprint, g, jsonify, request

from db import execute_query, fetch_one, parse_json_field, serialize_json
from services.evaluator_service import recalculate_performance_report
from services.gemini_service import DEFAULT_CRITERIA, evaluate_interview_answer, generate_interview_questions
from services.jwt_service import candidate_required

ai_interview_bp = Blueprint("ai_interview", __name__, url_prefix="/api/assessments/ai-interview")


def _format_session(session: dict, generation_mode: str = "saved") -> dict:
    return {
        "id": session["id"],
        "job_role": session["job_role"],
        "status": session["status"],
        "questions": parse_json_field(session["questions_json"], []),
        "responses": parse_json_field(session["responses_json"], []),
        "overall_score_percent": float(session["overall_score_percent"] or 0),
        "summary_feedback": session["summary_feedback"] or "",
        "evaluation_criteria": parse_json_field(session["evaluation_criteria_json"], DEFAULT_CRITERIA),
        "started_at": str(session["started_at"]) if session["started_at"] else None,
        "completed_at": str(session["completed_at"]) if session["completed_at"] else None,
        "generation_mode": generation_mode,
        "disclaimer": "This is an AI-assisted preliminary evaluation. Final hiring decisions remain with the recruiter.",
    }


@ai_interview_bp.get("")
@candidate_required
def get_or_initialize_interview():
    invitation_id = g.current_user.get("invitation_id")
    session = fetch_one("SELECT * FROM ai_interview_sessions WHERE invitation_id = %s", (invitation_id,))

    if session:
        return jsonify(_format_session(session))

    invitation = fetch_one("SELECT * FROM invitations WHERE id = %s", (invitation_id,))
    if not invitation:
        return jsonify({"error": "Invitation not found"}), 404

    generated = generate_interview_questions(
        invitation["job_title"],
        invitation["job_description"],
        parse_json_field(invitation["required_skills"], []),
    )
    now_str = datetime.now(timezone.utc).replace(tzinfo=None).strftime("%Y-%m-%d %H:%M:%S")
    execute_query(
        """INSERT INTO ai_interview_sessions
           (invitation_id, job_role, questions_json, responses_json, evaluation_criteria_json, status, started_at)
           VALUES (%s, %s, %s, %s, %s, 'In Progress', %s)""",
        (
            invitation_id,
            invitation["job_title"],
            serialize_json(generated["questions"]),
            serialize_json([]),
            serialize_json(generated["criteria"]),
            now_str,
        ),
    )
    session = fetch_one("SELECT * FROM ai_interview_sessions WHERE invitation_id = %s", (invitation_id,))
    return jsonify(_format_session(session, generation_mode=generated["mode"]))


@ai_interview_bp.post("/answer")
@candidate_required
def submit_interview_answer():
    invitation_id = g.current_user.get("invitation_id")
    data = request.get_json(silent=True) or {}
    question_id = data.get("question_id")
    answer_text = (data.get("answer_text") or "").strip()
    input_mode = (data.get("input_mode") or "text").lower()

    if input_mode not in ("text", "voice"):
        input_mode = "text"
    if not answer_text:
        return jsonify({"error": "Answer text or voice transcript is required"}), 400

    session = fetch_one("SELECT * FROM ai_interview_sessions WHERE invitation_id = %s", (invitation_id,))
    if not session:
        return jsonify({"error": "AI interview session not initialized"}), 404

    questions = parse_json_field(session["questions_json"], [])
    target_q = next((q for q in questions if int(q["id"]) == int(question_id)), None)
    if not target_q:
        return jsonify({"error": "Question not found in session"}), 404

    eval_res = evaluate_interview_answer(
        session["job_role"],
        target_q["question"],
        target_q.get("expected_points", []),
        answer_text,
    )

    responses = parse_json_field(session["responses_json"], [])
    responses = [r for r in responses if int(r["question_id"]) != int(question_id)]
    new_entry = {
        "question_id": int(question_id),
        "topic": target_q.get("topic", "Technical"),
        "question": target_q["question"],
        "answer_text": answer_text,
        "input_mode": input_mode,
        "score": eval_res["score"],
        "criteria_scores": eval_res.get("criteria_scores", {}),
        "feedback": eval_res.get("feedback", ""),
        "strengths": eval_res.get("strengths", []),
        "improvements": eval_res.get("improvements", []),
        "evaluation_mode": eval_res.get("evaluation_mode", "gemini"),
    }
    responses.append(new_entry)
    responses.sort(key=lambda x: x["question_id"])

    avg_score = round(sum(float(r["score"]) for r in responses) / len(responses), 2) if responses else 0.0
    execute_query(
        "UPDATE ai_interview_sessions SET responses_json = %s, overall_score_percent = %s WHERE invitation_id = %s",
        (serialize_json(responses), avg_score, invitation_id),
    )

    updated = fetch_one("SELECT * FROM ai_interview_sessions WHERE invitation_id = %s", (invitation_id,))
    return jsonify({
        "evaluated_response": new_entry,
        "session": _format_session(updated),
    })


@ai_interview_bp.post("/complete")
@candidate_required
def complete_ai_interview():
    invitation_id = g.current_user.get("invitation_id")
    session = fetch_one("SELECT * FROM ai_interview_sessions WHERE invitation_id = %s", (invitation_id,))
    if not session:
        return jsonify({"error": "AI interview session not found"}), 404

    questions = parse_json_field(session["questions_json"], [])
    responses = parse_json_field(session["responses_json"], [])
    if not responses:
        return jsonify({"error": "Please answer at least one question before completing the interview"}), 400

    # Average across all questions in the interview (unanswered count as 0)
    resp_map = {int(r["question_id"]): float(r["score"]) for r in responses}
    total_q = max(len(questions), len(responses))
    overall_score = round(sum(resp_map.get(int(q["id"]), 0.0) for q in questions) / total_q, 2)

    summary = (
        f"Completed {len(responses)} of {len(questions)} preliminary interview questions for {session['job_role']}. "
        f"Preliminary AI score: {overall_score}%. "
        + (
            "Strong conceptual clarity and role alignment." if overall_score >= 80
            else "Solid baseline understanding; recruiter review recommended for deeper architectural nuances." if overall_score >= 60
            else "Needs further technical probing during live video interview."
        )
    )
    now_str = datetime.now(timezone.utc).replace(tzinfo=None).strftime("%Y-%m-%d %H:%M:%S")
    execute_query(
        """UPDATE ai_interview_sessions
           SET overall_score_percent = %s, summary_feedback = %s, status = 'Completed', completed_at = %s
           WHERE invitation_id = %s""",
        (overall_score, summary, now_str, invitation_id),
    )

    report = recalculate_performance_report(invitation_id)
    updated = fetch_one("SELECT * FROM ai_interview_sessions WHERE invitation_id = %s", (invitation_id,))
    return jsonify({
        "session": _format_session(updated),
        "performance_report": report,
    })
