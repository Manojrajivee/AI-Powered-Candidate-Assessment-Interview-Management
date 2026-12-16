"""Database connection and query helpers supporting MySQL (primary) and SQLite fallback."""

import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone

import pymysql
from pymysql.cursors import DictCursor

from config import Config


def _adapt_sql_for_sqlite(query: str) -> str:
    return query.replace("%s", "?")


def parse_json_field(value, default=None):
    if value is None:
        return default
    if isinstance(value, (dict, list)):
        return value
    if isinstance(value, (bytes, bytearray)):
        value = value.decode("utf-8")
    if isinstance(value, str):
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            return default
    return default


def serialize_json(value) -> str:
    return json.dumps(value, ensure_ascii=False)


def _init_sqlite_db(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS candidates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            external_candidate_id TEXT NULL,
            full_name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            phone TEXT NULL,
            skills TEXT NULL,
            experience_years REAL DEFAULT 0.0,
            resume_url TEXT NULL,
            portfolio_url TEXT NULL,
            bio TEXT NULL,
            password_hash TEXT NULL,
            identity_verified INTEGER NOT NULL DEFAULT 0,
            verification_code TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS invitations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            candidate_id INTEGER NOT NULL,
            invitation_token TEXT NOT NULL UNIQUE,
            company_name TEXT NOT NULL,
            job_title TEXT NOT NULL,
            job_description TEXT NOT NULL,
            required_skills TEXT NULL,
            assessment_instructions TEXT NOT NULL,
            available_from TEXT NOT NULL,
            deadline_at TEXT NOT NULL,
            application_status TEXT NOT NULL DEFAULT 'Invited',
            recruiter_decision TEXT NOT NULL DEFAULT 'Pending Review',
            recruiter_notes TEXT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (candidate_id) REFERENCES candidates(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS mcq_questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            job_role_tag TEXT NOT NULL DEFAULT 'General',
            category TEXT NOT NULL,
            question_text TEXT NOT NULL,
            options_json TEXT NOT NULL,
            correct_option_index INTEGER NOT NULL,
            difficulty TEXT NOT NULL DEFAULT 'Medium',
            marks INTEGER NOT NULL DEFAULT 1
        );

        CREATE TABLE IF NOT EXISTS mcq_attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            invitation_id INTEGER NOT NULL UNIQUE,
            started_at TEXT NULL,
            submitted_at TEXT NULL,
            duration_minutes INTEGER NOT NULL DEFAULT 20,
            status TEXT NOT NULL DEFAULT 'Not Started',
            question_ids_json TEXT NULL,
            answers_json TEXT NULL,
            total_questions INTEGER NOT NULL DEFAULT 0,
            correct_answers INTEGER NOT NULL DEFAULT 0,
            score_percent REAL NOT NULL DEFAULT 0.0,
            category_breakdown_json TEXT NULL,
            FOREIGN KEY (invitation_id) REFERENCES invitations(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS coding_problems (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            job_role_tag TEXT NOT NULL DEFAULT 'General',
            title TEXT NOT NULL,
            difficulty TEXT NOT NULL DEFAULT 'Medium',
            description TEXT NOT NULL,
            constraints_text TEXT NULL,
            input_format TEXT NULL,
            output_format TEXT NULL,
            starter_code_json TEXT NOT NULL,
            sample_test_cases_json TEXT NOT NULL,
            hidden_test_cases_json TEXT NOT NULL,
            marks INTEGER NOT NULL DEFAULT 50
        );

        CREATE TABLE IF NOT EXISTS coding_submissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            invitation_id INTEGER NOT NULL,
            problem_id INTEGER NOT NULL,
            language TEXT NOT NULL,
            source_code TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Pending',
            passed_test_cases INTEGER NOT NULL DEFAULT 0,
            total_test_cases INTEGER NOT NULL DEFAULT 0,
            score_percent REAL NOT NULL DEFAULT 0.0,
            execution_results_json TEXT NULL,
            execution_mode TEXT NOT NULL DEFAULT 'judge0',
            submitted_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (invitation_id) REFERENCES invitations(id) ON DELETE CASCADE,
            FOREIGN KEY (problem_id) REFERENCES coding_problems(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS ai_interview_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            invitation_id INTEGER NOT NULL UNIQUE,
            job_role TEXT NOT NULL,
            questions_json TEXT NOT NULL,
            responses_json TEXT NULL,
            overall_score_percent REAL NOT NULL DEFAULT 0.0,
            summary_feedback TEXT NULL,
            evaluation_criteria_json TEXT NULL,
            status TEXT NOT NULL DEFAULT 'Not Started',
            started_at TEXT NULL,
            completed_at TEXT NULL,
            FOREIGN KEY (invitation_id) REFERENCES invitations(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS video_interviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            invitation_id INTEGER NOT NULL,
            room_id TEXT NOT NULL UNIQUE,
            interviewer_name TEXT NOT NULL,
            interviewer_email TEXT NULL,
            scheduled_at TEXT NOT NULL,
            duration_minutes INTEGER NOT NULL DEFAULT 45,
            meeting_link TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Scheduled',
            notes TEXT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (invitation_id) REFERENCES invitations(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS webrtc_signals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            room_id TEXT NOT NULL,
            sender_role TEXT NOT NULL,
            sender_id TEXT NOT NULL,
            signal_type TEXT NOT NULL,
            payload_json TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS performance_reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            invitation_id INTEGER NOT NULL UNIQUE,
            mcq_score_percent REAL NOT NULL DEFAULT 0.0,
            coding_score_percent REAL NOT NULL DEFAULT 0.0,
            ai_interview_score_percent REAL NOT NULL DEFAULT 0.0,
            overall_score_percent REAL NOT NULL DEFAULT 0.0,
            technical_knowledge_score REAL NOT NULL DEFAULT 0.0,
            report_summary_json TEXT NULL,
            synced_to_module1 INTEGER NOT NULL DEFAULT 0,
            generated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (invitation_id) REFERENCES invitations(id) ON DELETE CASCADE
        );
        """
    )

    existing = conn.execute("SELECT COUNT(*) FROM candidates").fetchone()[0]
    if existing > 0:
        return

    now = datetime.now(timezone.utc).replace(tzinfo=None)
    fmt = "%Y-%m-%d %H:%M:%S"

    candidates = [
        (1, "MOD1-CAND-101", "Aarav Sharma", "aarav.sharma@example.com", "+91-9876543210",
         json.dumps(["Java", "Spring Boot", "MySQL", "REST APIs", "Microservices"]), 2.5,
         "https://example.com/resumes/aarav-sharma.pdf", "https://github.com/aaravsharma",
         "Backend Java engineer experienced in Spring Boot microservices and SQL performance tuning.", 1, "JAVA2026"),
        (2, "MOD1-CAND-102", "Priya Nair", "priya.nair@example.com", "+91-9876501234",
         json.dumps(["Python", "Flask", "SQL", "Docker", "REST APIs"]), 3.0,
         "https://example.com/resumes/priya-nair.pdf", "https://github.com/priyanair",
         "Python backend developer focused on scalable APIs and automated data pipelines.", 1, "PY2026"),
        (3, "MOD1-CAND-103", "Rohan Verma", "rohan.verma@example.com", "+91-9811122233",
         json.dumps(["Java", "OOP", "Collections", "SQL", "Algorithms"]), 2.0,
         "https://example.com/resumes/rohan-verma.pdf", "https://github.com/rohanverma",
         "Full-stack Java & SQL developer passionate about clean architecture.", 1, "DONE2026"),
    ]
    conn.executemany(
        """INSERT INTO candidates
        (id, external_candidate_id, full_name, email, phone, skills, experience_years,
         resume_url, portfolio_url, bio, identity_verified, verification_code)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        candidates,
    )

    invitations = [
        (1, 1, "INV-JAVA-2026-001", "ApexCloud Technologies", "Java Developer",
         "We are hiring a Java Developer to build enterprise REST services using Core Java, OOP principles, Collections Framework (ArrayList, LinkedList, HashMap), JVM tuning, and MySQL.",
         json.dumps(["Java", "JDK/JRE/JVM", "OOP", "Collections Framework", "MySQL", "Algorithms"]),
         "Complete the 20-minute Online MCQ Test, solve 2 Technical Coding Challenges in Java/Python/C/C++, complete the AI Preliminary Interview, and attend your scheduled Video Interview before the deadline.",
         (now - timedelta(days=2)).strftime(fmt), (now + timedelta(days=10)).strftime(fmt),
         "Invited", "Pending Review", "Shortlisted from Module 1 resume screening."),
        (2, 2, "INV-PY-2026-002", "NexaData Systems", "Python Backend Engineer",
         "Seeking a Python Backend Engineer proficient in Flask, REST APIs, relational database queries, data structures, and problem solving.",
         json.dumps(["Python", "Flask", "MySQL", "Data Structures", "SQL"]),
         "Ensure a stable internet connection and microphone access for the AI preliminary interview and WebRTC video session.",
         (now - timedelta(days=1)).strftime(fmt), (now + timedelta(days=12)).strftime(fmt),
         "Assessment In Progress", "Pending Review", "Strong Python & SQL profile from Module 1."),
        (3, 3, "INV-JAVA-2026-003", "ApexCloud Technologies", "Java Developer",
         "We are hiring a Java Developer to build enterprise REST services using Core Java, OOP principles, Collections Framework, and MySQL.",
         json.dumps(["Java", "OOP", "MySQL", "Data Structures"]),
         "Complete all assessment rounds prior to the final technical interview.",
         (now - timedelta(days=5)).strftime(fmt), (now + timedelta(days=5)).strftime(fmt),
         "Completed", "Shortlisted", "Strong fundamentals across MCQ, Coding, and AI Interview."),
    ]
    conn.executemany(
        """INSERT INTO invitations
        (id, candidate_id, invitation_token, company_name, job_title, job_description,
         required_skills, assessment_instructions, available_from, deadline_at,
         application_status, recruiter_decision, recruiter_notes)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        invitations,
    )

    mcqs = [
        (1, "General", "Technical", "Which JVM component is responsible for converting bytecode into native machine code at runtime for better performance?",
         json.dumps(["ClassLoader", "JIT Compiler", "Garbage Collector", "Bytecode Verifier"]), 1, "Medium", 1),
        (2, "General", "Technical", "Which Java collection provides O(1) average time complexity for get() and put() operations?",
         json.dumps(["TreeMap", "LinkedList", "HashMap", "Vector"]), 2, "Easy", 1),
        (3, "General", "Technical", "In HTTP REST APIs, which status code indicates that a new resource was successfully created?",
         json.dumps(["200 OK", "201 Created", "204 No Content", "409 Conflict"]), 1, "Easy", 1),
        (4, "General", "Programming Fundamentals", "What is the worst-case time complexity of Binary Search on a sorted array of size n?",
         json.dumps(["O(1)", "O(log n)", "O(n)", "O(n log n)"]), 1, "Easy", 1),
        (5, "General", "Programming Fundamentals", "Which data structure follows the Last-In-First-Out (LIFO) principle?",
         json.dumps(["Queue", "Stack", "Heap", "Binary Search Tree"]), 1, "Easy", 1),
        (6, "General", "Programming Fundamentals", "What does polymorphism in Object-Oriented Programming primarily allow?",
         json.dumps(["Hiding database credentials", "One interface with multiple implementations", "Preventing class inheritance", "Allocating static memory only"]), 1, "Medium", 1),
        (7, "General", "Database and SQL", "Which SQL clause is used to filter groups created by GROUP BY?",
         json.dumps(["WHERE", "ORDER BY", "HAVING", "DISTINCT"]), 2, "Medium", 1),
        (8, "General", "Database and SQL", "Which type of SQL JOIN returns all rows from the left table and matching rows from the right table?",
         json.dumps(["INNER JOIN", "LEFT JOIN", "CROSS JOIN", "SELF JOIN"]), 1, "Easy", 1),
        (9, "General", "Database and SQL", "What does ACID stand for in database transactions?",
         json.dumps(["Atomicity, Consistency, Isolation, Durability", "Availability, Consistency, Integrity, Durability", "Atomicity, Concurrency, Isolation, Distribution", "Accuracy, Consistency, Indexing, Durability"]), 0, "Medium", 1),
        (10, "General", "Aptitude", "A server processes 120 requests in 15 seconds. At this rate, how many requests will it process in 2 minutes?",
         json.dumps(["720", "840", "960", "1080"]), 2, "Easy", 1),
        (11, "General", "Aptitude", "If 4 developers complete a sprint module in 12 days, how many days will 6 developers take at the same pace?",
         json.dumps(["6 days", "8 days", "9 days", "10 days"]), 1, "Easy", 1),
        (12, "General", "Aptitude", "Find the next number in the sequence: 2, 6, 12, 20, 30, ?",
         json.dumps(["38", "40", "42", "44"]), 2, "Medium", 1),
    ]
    conn.executemany(
        """INSERT INTO mcq_questions
        (id, job_role_tag, category, question_text, options_json, correct_option_index, difficulty, marks)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        mcqs,
    )

    coding_problems = [
        (
            1, "General", "Two Sum Target Indices", "Easy",
            "Given an array of integers and a target integer, find the 0-based indices of the two distinct elements whose sum equals target. Print the two indices separated by a space (smaller index first).",
            "2 <= n <= 10^4; -10^6 <= nums[i] <= 10^6; Exactly one valid pair exists.",
            "Line 1: n (integer)\nLine 2: n space-separated integers\nLine 3: target (integer)",
            "Two space-separated 0-based indices i and j (i < j).",
            json.dumps({
                "python": "n = int(input())\nnums = list(map(int, input().split()))\ntarget = int(input())\n\n# Write your solution here and print two space-separated indices\n",
                "java": "import java.util.*;\n\npublic class Main {\n    public static void main(String[] args) {\n        Scanner sc = new Scanner(System.in);\n        int n = sc.nextInt();\n        int[] nums = new int[n];\n        for (int i = 0; i < n; i++) nums[i] = sc.nextInt();\n        int target = sc.nextInt();\n        // Write your solution here\n    }\n}\n",
                "c": "#include <stdio.h>\n\nint main() {\n    int n, target;\n    if (scanf(\"%d\", &n) != 1) return 0;\n    int nums[10005];\n    for (int i = 0; i < n; i++) scanf(\"%d\", &nums[i]);\n    scanf(\"%d\", &target);\n    // Write your solution here\n    return 0;\n}\n",
                "cpp": "#include <iostream>\n#include <vector>\nusing namespace std;\n\nint main() {\n    int n, target;\n    cin >> n;\n    vector<int> nums(n);\n    for (int i = 0; i < n; i++) cin >> nums[i];\n    cin >> target;\n    // Write your solution here\n    return 0;\n}\n",
            }),
            json.dumps([
                {"input": "4\n2 7 11 15\n9", "expected_output": "0 1", "explanation": "nums[0] + nums[1] = 2 + 7 = 9"},
                {"input": "3\n3 2 4\n6", "expected_output": "1 2", "explanation": "nums[1] + nums[2] = 2 + 4 = 6"},
            ]),
            json.dumps([
                {"input": "5\n1 4 3 7 11\n10", "expected_output": "2 3"},
                {"input": "4\n-3 4 3 90\n0", "expected_output": "0 2"},
                {"input": "2\n3 3\n6", "expected_output": "0 1"},
            ]),
            50,
        ),
        (
            2, "General", "Balanced Brackets Validator", "Medium",
            "Given a string consisting solely of brackets (, ), {, }, [, ], determine if the input string is valid. Print true if valid, otherwise false.",
            "1 <= len(s) <= 10^4",
            "Single line containing bracket string s.",
            "Print true or false.",
            json.dumps({
                "python": "s = input().strip()\n# Print \"true\" if brackets are balanced, otherwise \"false\"\n",
                "java": "import java.util.*;\n\npublic class Main {\n    public static void main(String[] args) {\n        Scanner sc = new Scanner(System.in);\n        String s = sc.hasNextLine() ? sc.nextLine().trim() : \"\";\n        // Write your solution here\n    }\n}\n",
                "c": "#include <stdio.h>\n#include <string.h>\n\nint main() {\n    char s[10005];\n    if (scanf(\"%10004s\", s) != 1) return 0;\n    // Write your solution here\n    return 0;\n}\n",
                "cpp": "#include <iostream>\n#include <string>\nusing namespace std;\n\nint main() {\n    string s;\n    cin >> s;\n    // Write your solution here\n    return 0;\n}\n",
            }),
            json.dumps([
                {"input": "({[]})", "expected_output": "true", "explanation": "All brackets close in proper nested order."},
                {"input": "([)]", "expected_output": "false", "explanation": "Mismatched closing order."},
            ]),
            json.dumps([
                {"input": "()[]{}", "expected_output": "true"},
                {"input": "(((", "expected_output": "false"},
                {"input": "{[()()]}", "expected_output": "true"},
            ]),
            50,
        ),
    ]
    conn.executemany(
        """INSERT INTO coding_problems
        (id, job_role_tag, title, difficulty, description, constraints_text, input_format,
         output_format, starter_code_json, sample_test_cases_json, hidden_test_cases_json, marks)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        coding_problems,
    )

    conn.executemany(
        """INSERT INTO video_interviews
        (id, invitation_id, room_id, interviewer_name, interviewer_email, scheduled_at,
         duration_minutes, meeting_link, status, notes)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        [
            (1, 1, "room-java-2026-001", "Siddharth Menon (Tech Lead)", "siddharth.menon@apexcloud.example",
             (now + timedelta(days=2)).strftime(fmt), 45,
             f"{Config.FRONTEND_BASE_URL}/video-interview/room-java-2026-001", "Scheduled",
             "Final technical panel discussion after online assessments."),
            (2, 3, "room-java-2026-003", "Ananya Rao (Engineering Manager)", "ananya.rao@apexcloud.example",
             (now - timedelta(days=1)).strftime(fmt), 45,
             f"{Config.FRONTEND_BASE_URL}/video-interview/room-java-2026-003", "Completed",
             "Candidate communicated architecture choices clearly."),
        ],
    )

    conn.execute(
        """INSERT INTO performance_reports
        (id, invitation_id, mcq_score_percent, coding_score_percent, ai_interview_score_percent,
         overall_score_percent, technical_knowledge_score, report_summary_json, synced_to_module1)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            1, 3, 85.0, 90.0, 80.0, 85.0, 86.5,
            json.dumps({
                "strengths": ["Strong Core Java & OOP concepts", "Clean time-optimal coding solution", "Accurate SQL query reasoning"],
                "improvements": ["Elaborate further on JVM GC tuning trade-offs"],
                "recommendation": "Recommended for Final Panel Review",
            }),
            1,
        ),
    )
    conn.commit()


@contextmanager
def get_db_connection():
    if Config.USE_SQLITE_FALLBACK:
        os.makedirs(os.path.dirname(Config.SQLITE_PATH), exist_ok=True)
        conn = sqlite3.connect(Config.SQLITE_PATH)
        conn.row_factory = sqlite3.Row
        _init_sqlite_db(conn)
        try:
            yield conn, "sqlite"
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
    else:
        conn = pymysql.connect(
            host=Config.DB_HOST,
            port=Config.DB_PORT,
            user=Config.DB_USER,
            password=Config.DB_PASSWORD,
            database=Config.DB_NAME,
            charset="utf8mb4",
            cursorclass=DictCursor,
            autocommit=False,
        )
        try:
            yield conn, "mysql"
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()


def fetch_one(query: str, params=()):
    with get_db_connection() as (conn, dialect):
        if dialect == "sqlite":
            cur = conn.execute(_adapt_sql_for_sqlite(query), params)
            row = cur.fetchone()
            return dict(row) if row else None
        with conn.cursor() as cur:
            cur.execute(query, params)
            return cur.fetchone()


def fetch_all(query: str, params=()):
    with get_db_connection() as (conn, dialect):
        if dialect == "sqlite":
            cur = conn.execute(_adapt_sql_for_sqlite(query), params)
            return [dict(r) for r in cur.fetchall()]
        with conn.cursor() as cur:
            cur.execute(query, params)
            return list(cur.fetchall())


def execute_query(query: str, params=()):
    with get_db_connection() as (conn, dialect):
        if dialect == "sqlite":
            cur = conn.execute(_adapt_sql_for_sqlite(query), params)
            return cur.lastrowid
        with conn.cursor() as cur:
            cur.execute(query, params)
            return cur.lastrowid
