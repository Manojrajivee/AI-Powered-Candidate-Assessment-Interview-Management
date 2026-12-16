"""Online MCQ Assessment routes (Technical, Aptitude, Programming Fundamentals, Database & SQL)."""

from datetime import datetime, timedelta, timezone
from flask import Blueprint, g, jsonify, request

from db import execute_query, fetch_all, fetch_one, parse_json_field, serialize_json
from services.evaluator_service import recalculate_performance_report
from services.jwt_service import candidate_required

mcq_bp = Blueprint("mcq", __name__, url_prefix="/api/assessments/mcq")

DEFAULT_DURATION_MINUTES = 20


def _sanitize_questions(questions: list, include_answers: bool = False) -> list:
    result = []
    for q in questions:
        item = {
            "id": q["id"],
            "category": q["category"],
            "question_text": q["question_text"],
            "options": parse_json_field(q["options_json"], []),
            "difficulty": q["difficulty"],
            "marks": q["marks"],
        }
        if include_answers:
            item["correct_option_index"] = q["correct_option_index"]
        result.append(item)
    return result


def _compute_remaining_seconds(attempt: dict | None) -> int:
    if not attempt or not attempt.get("started_at"):
        return DEFAULT_DURATION_MINUTES * 60
    started = datetime.strptime(str(attempt["started_at"])[:19], "%Y-%m-%d %H:%M:%S")
    end_time = started + timedelta(minutes=int(attempt["duration_minutes"] or DEFAULT_DURATION_MINUTES))
    remaining = int((end_time - datetime.now(timezone.utc).replace(tzinfo=None)).total_seconds())
    return max(0, remaining)


@mcq_bp.get("")
@candidate_required
def get_mcq_assessment():
    invitation_id = g.current_user.get("invitation_id")
    questions = fetch_all("SELECT * FROM mcq_questions ORDER BY id ASC")
    attempt = fetch_one("SELECT * FROM mcq_attempts WHERE invitation_id = %s", (invitation_id,))

    is_submitted = bool(attempt and attempt["status"] == "Submitted")
    return jsonify({
        "status": attempt["status"] if attempt else "Not Started",
        "duration_minutes": attempt["duration_minutes"] if attempt else DEFAULT_DURATION_MINUTES,
        "remaining_seconds": 0 if is_submitted else _compute_remaining_seconds(attempt),
        "started_at": str(attempt["started_at"]) if attempt and attempt["started_at"] else None,
        "submitted_at": str(attempt["submitted_at"]) if attempt and attempt["submitted_at"] else None,
        "answers": parse_json_field(attempt["answers_json"], {}) if attempt else {},
        "questions": _sanitize_questions(questions, include_answers=is_submitted),
        "result": {
            "total_questions": attempt["total_questions"],
            "correct_answers": attempt["correct_answers"],
            "score_percent": float(attempt["score_percent"]),
            "category_breakdown": parse_json_field(attempt["category_breakdown_json"], {}),
        } if is_submitted else None,
    })


@mcq_bp.post("/start")
@candidate_required
def start_mcq_assessment():
    invitation_id = g.current_user.get("invitation_id")
    attempt = fetch_one("SELECT * FROM mcq_attempts WHERE invitation_id = %s", (invitation_id,))
    questions = fetch_all("SELECT id FROM mcq_questions ORDER BY id ASC")
    q_ids = [q["id"] for q in questions]

    if not attempt:
        now_str = datetime.now(timezone.utc).replace(tzinfo=None).strftime("%Y-%m-%d %H:%M:%S")
        execute_query(
            """INSERT INTO mcq_attempts
               (invitation_id, started_at, duration_minutes, status, question_ids_json, answers_json, total_questions)
               VALUES (%s, %s, %s, 'In Progress', %s, %s, %s)""",
            (invitation_id, now_str, DEFAULT_DURATION_MINUTES, serialize_json(q_ids), serialize_json({}), len(q_ids)),
        )
        execute_query(
            "UPDATE invitations SET application_status = 'Assessment In Progress' WHERE id = %s AND application_status IN ('Invited', 'Verified')",
            (invitation_id,),
        )

    return get_mcq_assessment()


@mcq_bp.post("/save")
@candidate_required
def save_mcq_progress():
    invitation_id = g.current_user.get("invitation_id")
    data = request.get_json(silent=True) or {}
    answers = data.get("answers", {})

    attempt = fetch_one("SELECT * FROM mcq_attempts WHERE invitation_id = %s", (invitation_id,))
    if not attempt:
        return jsonify({"error": "Assessment has not been started yet"}), 400
    if attempt["status"] == "Submitted":
        return jsonify({"error": "Assessment already submitted"}), 400

    execute_query(
        "UPDATE mcq_attempts SET answers_json = %s WHERE invitation_id = %s",
        (serialize_json(answers), invitation_id),
    )
    return jsonify({"saved": True, "remaining_seconds": _compute_remaining_seconds(attempt)})


@mcq_bp.post("/submit")
@candidate_required
def submit_mcq_assessment():
    invitation_id = g.current_user.get("invitation_id")
    data = request.get_json(silent=True) or {}

    attempt = fetch_one("SELECT * FROM mcq_attempts WHERE invitation_id = %s", (invitation_id,))
    if attempt and attempt["status"] == "Submitted":
        return get_mcq_assessment()

    answers = data.get("answers")
    if answers is None and attempt:
        answers = parse_json_field(attempt["answers_json"], {})
    answers = answers or {}

    questions = fetch_all("SELECT * FROM mcq_questions ORDER BY id ASC")
    total_marks = 0
    earned_marks = 0
    correct_count = 0
    breakdown = {}

    for q in questions:
        cat = q["category"]
        if cat not in breakdown:
            breakdown[cat] = {"total": 0, "correct": 0, "percent": 0.0}
        breakdown[cat]["total"] += 1
        total_marks += int(q["marks"])

        selected = answers.get(str(q["id"]), answers.get(q["id"]))
        if selected is not None and int(selected) == int(q["correct_option_index"]):
            earned_marks += int(q["marks"])
            correct_count += 1
            breakdown[cat]["correct"] += 1

    for cat, stats in breakdown.items():
        stats["percent"] = round((stats["correct"] / stats["total"]) * 100, 2) if stats["total"] else 0.0

    score_percent = round((earned_marks / total_marks) * 100, 2) if total_marks else 0.0
    now_str = datetime.now(timezone.utc).replace(tzinfo=None).strftime("%Y-%m-%d %H:%M:%S")

    if not attempt:
        execute_query(
            """INSERT INTO mcq_attempts
               (invitation_id, started_at, submitted_at, duration_minutes, status, question_ids_json,
                answers_json, total_questions, correct_answers, score_percent, category_breakdown_json)
               VALUES (%s, %s, %s, %s, 'Submitted', %s, %s, %s, %s, %s, %s)""",
            (
                invitation_id, now_str, now_str, DEFAULT_DURATION_MINUTES,
                serialize_json([q["id"] for q in questions]), serialize_json(answers),
                len(questions), correct_count, score_percent, serialize_json(breakdown),
            ),
        )
    else:
        execute_query(
            """UPDATE mcq_attempts
               SET submitted_at = %s, status = 'Submitted', answers_json = %s,
                   total_questions = %s, correct_answers = %s, score_percent = %s,
                   category_breakdown_json = %s
               WHERE invitation_id = %s""",
            (
                now_str, serialize_json(answers), len(questions),
                correct_count, score_percent, serialize_json(breakdown), invitation_id,
            ),
        )

    report = recalculate_performance_report(invitation_id)
    response = get_mcq_assessment().get_json()
    response["performance_report"] = report
    return jsonify(response)
