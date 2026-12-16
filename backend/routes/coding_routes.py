"""Technical Coding Assessment routes integrated with Judge0 API."""

from flask import Blueprint, g, jsonify, request

from db import execute_query, fetch_all, fetch_one, parse_json_field, serialize_json
from services.evaluator_service import recalculate_performance_report
from services.judge0_service import evaluate_test_cases
from services.jwt_service import candidate_required

coding_bp = Blueprint("coding", __name__, url_prefix="/api/assessments/coding")

SUPPORTED_LANGUAGES = ["python", "java", "c", "cpp"]


@coding_bp.get("")
@candidate_required
def list_coding_problems():
    invitation_id = g.current_user.get("invitation_id")
    problems = fetch_all("SELECT * FROM coding_problems ORDER BY id ASC")
    submissions = fetch_all(
        """SELECT id, problem_id, language, source_code, status, passed_test_cases,
                  total_test_cases, score_percent, execution_results_json, execution_mode, submitted_at
           FROM coding_submissions
           WHERE invitation_id = %s
           ORDER BY submitted_at DESC, id DESC""",
        (invitation_id,),
    )

    latest_by_problem = {}
    best_by_problem = {}
    for sub in submissions:
        pid = sub["problem_id"]
        parsed_sub = {
            **sub,
            "score_percent": float(sub["score_percent"]),
            "submitted_at": str(sub["submitted_at"]),
            "execution_results": parse_json_field(sub["execution_results_json"], []),
        }
        parsed_sub.pop("execution_results_json", None)
        if pid not in latest_by_problem:
            latest_by_problem[pid] = parsed_sub
        if pid not in best_by_problem or parsed_sub["score_percent"] > best_by_problem[pid]:
            best_by_problem[pid] = parsed_sub["score_percent"]

    formatted = []
    for p in problems:
        formatted.append({
            "id": p["id"],
            "title": p["title"],
            "difficulty": p["difficulty"],
            "description": p["description"],
            "constraints_text": p["constraints_text"],
            "input_format": p["input_format"],
            "output_format": p["output_format"],
            "marks": p["marks"],
            "supported_languages": SUPPORTED_LANGUAGES,
            "starter_code": parse_json_field(p["starter_code_json"], {}),
            "sample_test_cases": parse_json_field(p["sample_test_cases_json"], []),
            "latest_submission": latest_by_problem.get(p["id"]),
            "best_score_percent": best_by_problem.get(p["id"], 0.0),
        })

    return jsonify({"problems": formatted, "supported_languages": SUPPORTED_LANGUAGES})


@coding_bp.post("/run")
@candidate_required
def run_sample_tests():
    data = request.get_json(silent=True) or {}
    problem_id = data.get("problem_id")
    language = (data.get("language") or "python").lower()
    source_code = data.get("source_code") or ""

    if language not in SUPPORTED_LANGUAGES:
        return jsonify({"error": f"Unsupported language. Choose from {SUPPORTED_LANGUAGES}"}), 400
    if not source_code.strip():
        return jsonify({"error": "Source code cannot be empty"}), 400

    problem = fetch_one("SELECT * FROM coding_problems WHERE id = %s", (problem_id,))
    if not problem:
        return jsonify({"error": "Coding problem not found"}), 404

    sample_cases = parse_json_field(problem["sample_test_cases_json"], [])
    eval_result = evaluate_test_cases(language, source_code, sample_cases)
    return jsonify({
        "problem_id": problem_id,
        "language": language,
        "run_type": "sample",
        **eval_result,
    })


@coding_bp.post("/submit")
@candidate_required
def submit_coding_solution():
    invitation_id = g.current_user.get("invitation_id")
    data = request.get_json(silent=True) or {}
    problem_id = data.get("problem_id")
    language = (data.get("language") or "python").lower()
    source_code = data.get("source_code") or ""

    if language not in SUPPORTED_LANGUAGES:
        return jsonify({"error": f"Unsupported language. Choose from {SUPPORTED_LANGUAGES}"}), 400
    if not source_code.strip():
        return jsonify({"error": "Source code cannot be empty"}), 400

    problem = fetch_one("SELECT * FROM coding_problems WHERE id = %s", (problem_id,))
    if not problem:
        return jsonify({"error": "Coding problem not found"}), 404

    sample_cases = parse_json_field(problem["sample_test_cases_json"], [])
    hidden_cases = parse_json_field(problem["hidden_test_cases_json"], [])
    all_cases = sample_cases + hidden_cases

    eval_result = evaluate_test_cases(language, source_code, all_cases)
    passed = eval_result["passed_test_cases"]
    total = eval_result["total_test_cases"]
    score_percent = eval_result["score_percent"]

    if passed == total and total > 0:
        status = "Accepted"
    elif passed > 0:
        status = "Partial"
    else:
        status = "Wrong Answer"

    # Mask hidden test case inputs/outputs in candidate response while preserving pass/fail status
    candidate_results = []
    for idx, res in enumerate(eval_result["results"]):
        is_hidden = idx >= len(sample_cases)
        if is_hidden:
            candidate_results.append({
                "test_case": res["test_case"],
                "hidden": True,
                "passed": res["passed"],
                "status": res["status"],
                "time": res["time"],
            })
        else:
            candidate_results.append({**res, "hidden": False})

    sub_id = execute_query(
        """INSERT INTO coding_submissions
           (invitation_id, problem_id, language, source_code, status, passed_test_cases,
            total_test_cases, score_percent, execution_results_json, execution_mode)
           VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
        (
            invitation_id,
            problem_id,
            language,
            source_code,
            status,
            passed,
            total,
            score_percent,
            serialize_json(eval_result["results"]),
            eval_result["execution_mode"],
        ),
    )

    report = recalculate_performance_report(invitation_id)
    return jsonify({
        "submission_id": sub_id,
        "problem_id": problem_id,
        "language": language,
        "status": status,
        "passed_test_cases": passed,
        "total_test_cases": total,
        "score_percent": score_percent,
        "execution_mode": eval_result["execution_mode"],
        "results": candidate_results,
        "performance_report": report,
    })
