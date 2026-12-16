"""Gemini API integration for AI-Powered Preliminary Interview question generation and answer evaluation."""

import json
import re
import requests

from config import Config


DEFAULT_CRITERIA = [
    {"name": "Technical Accuracy", "weight": 0.45, "description": "Correctness of core concepts and terminology"},
    {"name": "Clarity & Depth", "weight": 0.30, "description": "Structured explanation with practical examples"},
    {"name": "Relevance to Role", "weight": 0.25, "description": "Alignment with job description requirements"},
]


def _call_gemini_json(prompt: str) -> dict | list | None:
    if not Config.GEMINI_API_KEY:
        return None
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{Config.GEMINI_MODEL}:generateContent?key={Config.GEMINI_API_KEY}"
    )
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.3,
            "responseMimeType": "application/json",
        },
    }
    resp = requests.post(url, json=payload, timeout=25)
    resp.raise_for_status()
    data = resp.json()
    text = (
        data.get("candidates", [{}])[0]
        .get("content", {})
        .get("parts", [{}])[0]
        .get("text", "")
    )
    if not text:
        return None
    return json.loads(text)


def _fallback_questions(job_title: str, job_description: str, required_skills: list) -> list:
    role_lower = f"{job_title} {job_description} {' '.join(required_skills or [])}".lower()

    if "java" in role_lower:
        return [
            {
                "id": 1,
                "topic": "Java Runtime Architecture",
                "question": "What is the difference between JDK, JRE, and JVM?",
                "expected_points": ["jdk", "jre", "jvm", "bytecode", "compiler", "runtime", "libraries"],
            },
            {
                "id": 2,
                "topic": "Object-Oriented Programming",
                "question": "Explain object-oriented programming and its four core pillars with brief examples.",
                "expected_points": ["encapsulation", "inheritance", "polymorphism", "abstraction", "class", "object"],
            },
            {
                "id": 3,
                "topic": "Java Collections",
                "question": "What is the difference between ArrayList and LinkedList, and when would you choose one over the other?",
                "expected_points": ["array", "doubly linked", "random access", "o(1)", "insertion", "deletion", "memory"],
            },
            {
                "id": 4,
                "topic": "Database & Backend Integration",
                "question": "How do you optimize slow MySQL queries in a backend Java application?",
                "expected_points": ["index", "explain", "join", "n+1", "connection pool", "query"],
            },
        ]

    if "python" in role_lower:
        return [
            {
                "id": 1,
                "topic": "Python Core",
                "question": "What is the difference between a list and a tuple in Python, and how does mutability affect memory and hashing?",
                "expected_points": ["mutable", "immutable", "hashable", "dictionary", "memory", "performance"],
            },
            {
                "id": 2,
                "topic": "Flask & Web APIs",
                "question": "How do you structure a Flask REST API for maintainability, authentication, and error handling?",
                "expected_points": ["blueprint", "jwt", "middleware", "validation", "status code", "service"],
            },
            {
                "id": 3,
                "topic": "Concurrency & Performance",
                "question": "Explain the Global Interpreter Lock (GIL) in Python and when you would use multiprocessing vs asyncio.",
                "expected_points": ["gil", "threads", "cpu-bound", "i/o-bound", "multiprocessing", "asyncio"],
            },
            {
                "id": 4,
                "topic": "Database & SQL",
                "question": "How do database indexes improve SELECT performance, and what trade-offs do they introduce on writes?",
                "expected_points": ["b-tree", "lookup", "insert", "update", "storage", "cardinality"],
            },
        ]

    return [
        {
            "id": 1,
            "topic": "Core Engineering",
            "question": f"What key technical principles and architecture practices are most important for a {job_title}?",
            "expected_points": ["modularity", "testing", "scalability", "api", "security", "performance"],
        },
        {
            "id": 2,
            "topic": "Object-Oriented & Modular Design",
            "question": "Explain object-oriented programming and how you apply SOLID or clean design principles in real projects.",
            "expected_points": ["encapsulation", "inheritance", "polymorphism", "abstraction", "single responsibility"],
        },
        {
            "id": 3,
            "topic": "Data Structures",
            "question": "How do you choose between a hash map, array/list, and balanced tree for solving backend problems?",
            "expected_points": ["o(1)", "lookup", "ordering", "memory", "collision", "complexity"],
        },
        {
            "id": 4,
            "topic": "Databases & APIs",
            "question": "How do you ensure data consistency and security when designing REST APIs backed by a relational database?",
            "expected_points": ["transaction", "acid", "jwt", "validation", "parameterized", "index"],
        },
    ]


def generate_interview_questions(job_title: str, job_description: str, required_skills: list) -> dict:
    prompt = (
        "You are a senior technical interviewer. Generate 4 role-specific preliminary interview questions "
        f"for the role '{job_title}'.\n"
        f"Job Description: {job_description}\n"
        f"Required Skills: {', '.join(required_skills or [])}\n\n"
        "Return a JSON array of objects, each with keys: "
        '"id" (1..4), "topic" (short string), "question" (clear interview question), '
        '"expected_points" (array of 5-7 concise technical keywords/concepts expected in a strong answer).'
    )
    try:
        parsed = _call_gemini_json(prompt)
        if isinstance(parsed, list) and len(parsed) >= 3:
            normalized = []
            for idx, item in enumerate(parsed[:5], start=1):
                normalized.append({
                    "id": item.get("id", idx),
                    "topic": item.get("topic", "Technical"),
                    "question": item.get("question", ""),
                    "expected_points": item.get("expected_points", []),
                })
            return {"questions": normalized, "mode": "gemini", "criteria": DEFAULT_CRITERIA}
    except Exception:
        pass

    return {
        "questions": _fallback_questions(job_title, job_description, required_skills),
        "mode": "jd_fallback",
        "criteria": DEFAULT_CRITERIA,
    }


def _fallback_evaluate_answer(question: str, expected_points: list, candidate_answer: str) -> dict:
    clean_answer = (candidate_answer or "").strip()
    if not clean_answer:
        return {
            "score": 0.0,
            "criteria_scores": {"Technical Accuracy": 0, "Clarity & Depth": 0, "Relevance to Role": 0},
            "feedback": "No response was provided for this question.",
            "strengths": [],
            "improvements": ["Provide a clear explanation covering core concepts and examples."],
            "evaluation_mode": "heuristic_fallback",
        }

    lower = clean_answer.lower()
    words = re.findall(r"\b\w+\b", lower)
    word_count = len(words)

    matched = [kw for kw in (expected_points or []) if kw.lower() in lower]
    kw_ratio = (len(matched) / max(len(expected_points or []), 1)) if expected_points else min(word_count / 30.0, 1.0)

    technical_accuracy = min(100.0, round(35.0 + kw_ratio * 65.0, 1))
    clarity_depth = min(100.0, round(30.0 + min(word_count / 45.0, 1.0) * 55.0 + (15.0 if len(clean_answer) > 120 else 0.0), 1))
    relevance = min(100.0, round(40.0 + kw_ratio * 50.0 + (10.0 if word_count >= 15 else 0.0), 1))

    if word_count < 8:
        technical_accuracy = min(technical_accuracy, 45.0)
        clarity_depth = min(clarity_depth, 35.0)
        relevance = min(relevance, 45.0)

    overall = round(technical_accuracy * 0.45 + clarity_depth * 0.30 + relevance * 0.25, 2)

    strengths = []
    if matched:
        strengths.append(f"Covered key concepts: {', '.join(matched[:4])}.")
    if word_count >= 25:
        strengths.append("Provided a structured and reasonably detailed explanation.")

    missing = [kw for kw in (expected_points or []) if kw.lower() not in lower]
    improvements = []
    if missing:
        improvements.append(f"Could expand on: {', '.join(missing[:3])}.")
    if word_count < 20:
        improvements.append("Include a concrete example or comparison to demonstrate deeper understanding.")

    feedback = (
        "Strong response addressing core technical details." if overall >= 80
        else "Good foundational answer; adding deeper technical specifics would strengthen it." if overall >= 60
        else "Brief or incomplete answer; review core concepts and provide clearer technical reasoning."
    )

    return {
        "score": overall,
        "criteria_scores": {
            "Technical Accuracy": technical_accuracy,
            "Clarity & Depth": clarity_depth,
            "Relevance to Role": relevance,
        },
        "feedback": feedback,
        "strengths": strengths or ["Attempted the question."],
        "improvements": improvements or ["Keep practicing concise real-world examples."],
        "evaluation_mode": "heuristic_fallback",
    }


def evaluate_interview_answer(job_title: str, question: str, expected_points: list, candidate_answer: str) -> dict:
    prompt = (
        f"You are evaluating a candidate's preliminary interview response for the role '{job_title}'.\n"
        f"Question: {question}\n"
        f"Expected Key Concepts: {', '.join(expected_points or [])}\n"
        f"Candidate Response: {candidate_answer}\n\n"
        "Evaluate objectively against: Technical Accuracy (0-100), Clarity & Depth (0-100), Relevance to Role (0-100).\n"
        "Return a JSON object with exact keys:\n"
        '"score" (number 0-100), '
        '"criteria_scores" (object with keys "Technical Accuracy", "Clarity & Depth", "Relevance to Role"), '
        '"feedback" (2-sentence constructive feedback), '
        '"strengths" (array of 1-3 short strings), '
        '"improvements" (array of 1-3 short strings).'
    )
    try:
        parsed = _call_gemini_json(prompt)
        if isinstance(parsed, dict) and "score" in parsed:
            parsed["score"] = round(float(parsed["score"]), 2)
            parsed["evaluation_mode"] = "gemini"
            return parsed
    except Exception:
        pass

    return _fallback_evaluate_answer(question, expected_points, candidate_answer)
