-- Seed data for MODULE 2: AI-Powered Candidate Assessment & Interview Management
USE candidate_assessment_db;

INSERT INTO candidates (id, external_candidate_id, full_name, email, phone, skills, experience_years, resume_url, portfolio_url, bio, identity_verified, verification_code)
VALUES
  (1, 'MOD1-CAND-101', 'Aarav Sharma', 'aarav.sharma@example.com', '+91-9876543210',
   JSON_ARRAY('Java', 'Spring Boot', 'MySQL', 'REST APIs', 'Microservices'), 2.5,
   'https://example.com/resumes/aarav-sharma.pdf', 'https://github.com/aaravsharma',
   'Backend Java engineer experienced in Spring Boot microservices and SQL performance tuning.',
   1, 'JAVA2026'),
  (2, 'MOD1-CAND-102', 'Priya Nair', 'priya.nair@example.com', '+91-9876501234',
   JSON_ARRAY('Python', 'Flask', 'SQL', 'Docker', 'REST APIs'), 3.0,
   'https://example.com/resumes/priya-nair.pdf', 'https://github.com/priyanair',
   'Python backend developer focused on scalable APIs and automated data pipelines.',
   1, 'PY2026'),
  (3, 'MOD1-CAND-103', 'Rohan Verma', 'rohan.verma@example.com', '+91-9811122233',
   JSON_ARRAY('Java', 'OOP', 'Collections', 'SQL', 'Algorithms'), 2.0,
   'https://example.com/resumes/rohan-verma.pdf', 'https://github.com/rohanverma',
   'Full-stack Java & SQL developer passionate about clean architecture.',
   1, 'DONE2026')
ON DUPLICATE KEY UPDATE full_name = VALUES(full_name);

INSERT INTO invitations (id, candidate_id, invitation_token, company_name, job_title, job_description, required_skills, assessment_instructions, available_from, deadline_at, application_status, recruiter_decision, recruiter_notes)
VALUES
  (1, 1, 'INV-JAVA-2026-001', 'ApexCloud Technologies', 'Java Developer',
   'We are hiring a Java Developer to build enterprise REST services using Core Java, OOP principles, Collections Framework (ArrayList, LinkedList, HashMap), JVM tuning, and MySQL.',
   JSON_ARRAY('Java', 'JDK/JRE/JVM', 'OOP', 'Collections Framework', 'MySQL', 'Algorithms'),
   'Complete the 20-minute Online MCQ Test, solve 2 Technical Coding Challenges in Java/Python/C/C++, complete the AI Preliminary Interview, and attend your scheduled Video Interview before the deadline.',
   DATE_SUB(NOW(), INTERVAL 2 DAY), DATE_ADD(NOW(), INTERVAL 10 DAY),
   'Invited', 'Pending Review', 'Shortlisted from Module 1 resume screening.'),
  (2, 2, 'INV-PY-2026-002', 'NexaData Systems', 'Python Backend Engineer',
   'Seeking a Python Backend Engineer proficient in Flask, REST APIs, relational database queries, data structures, and problem solving.',
   JSON_ARRAY('Python', 'Flask', 'MySQL', 'Data Structures', 'SQL'),
   'Ensure a stable internet connection and microphone access for the AI preliminary interview and WebRTC video session.',
   DATE_SUB(NOW(), INTERVAL 1 DAY), DATE_ADD(NOW(), INTERVAL 12 DAY),
   'Assessment In Progress', 'Pending Review', 'Strong Python & SQL profile from Module 1.'),
  (3, 3, 'INV-JAVA-2026-003', 'ApexCloud Technologies', 'Java Developer',
   'We are hiring a Java Developer to build enterprise REST services using Core Java, OOP principles, Collections Framework, and MySQL.',
   JSON_ARRAY('Java', 'OOP', 'MySQL', 'Data Structures'),
   'Complete all assessment rounds prior to the final technical interview.',
   DATE_SUB(NOW(), INTERVAL 5 DAY), DATE_ADD(NOW(), INTERVAL 5 DAY),
   'Completed', 'Shortlisted', 'Strong fundamentals across MCQ, Coding, and AI Interview.')
ON DUPLICATE KEY UPDATE job_title = VALUES(job_title);

INSERT INTO mcq_questions (id, job_role_tag, category, question_text, options_json, correct_option_index, difficulty, marks)
VALUES
  (1, 'General', 'Technical', 'Which JVM component is responsible for converting bytecode into native machine code at runtime for better performance?',
   JSON_ARRAY('ClassLoader', 'JIT Compiler', 'Garbage Collector', 'Bytecode Verifier'), 1, 'Medium', 1),
  (2, 'General', 'Technical', 'Which Java collection provides O(1) average time complexity for get() and put() operations?',
   JSON_ARRAY('TreeMap', 'LinkedList', 'HashMap', 'Vector'), 2, 'Easy', 1),
  (3, 'General', 'Technical', 'In HTTP REST APIs, which status code indicates that a new resource was successfully created?',
   JSON_ARRAY('200 OK', '201 Created', '204 No Content', '409 Conflict'), 1, 'Easy', 1),
  (4, 'General', 'Programming Fundamentals', 'What is the worst-case time complexity of Binary Search on a sorted array of size n?',
   JSON_ARRAY('O(1)', 'O(log n)', 'O(n)', 'O(n log n)'), 1, 'Easy', 1),
  (5, 'General', 'Programming Fundamentals', 'Which data structure follows the Last-In-First-Out (LIFO) principle?',
   JSON_ARRAY('Queue', 'Stack', 'Heap', 'Binary Search Tree'), 1, 'Easy', 1),
  (6, 'General', 'Programming Fundamentals', 'What does polymorphism in Object-Oriented Programming primarily allow?',
   JSON_ARRAY('Hiding database credentials', 'One interface with multiple implementations', 'Preventing class inheritance', 'Allocating static memory only'), 1, 'Medium', 1),
  (7, 'General', 'Database and SQL', 'Which SQL clause is used to filter groups created by GROUP BY?',
   JSON_ARRAY('WHERE', 'ORDER BY', 'HAVING', 'DISTINCT'), 2, 'Medium', 1),
  (8, 'General', 'Database and SQL', 'Which type of SQL JOIN returns all rows from the left table and matching rows from the right table?',
   JSON_ARRAY('INNER JOIN', 'LEFT JOIN', 'CROSS JOIN', 'SELF JOIN'), 1, 'Easy', 1),
  (9, 'General', 'Database and SQL', 'What does ACID stand for in database transactions?',
   JSON_ARRAY('Atomicity, Consistency, Isolation, Durability', 'Availability, Consistency, Integrity, Durability', 'Atomicity, Concurrency, Isolation, Distribution', 'Accuracy, Consistency, Indexing, Durability'), 0, 'Medium', 1),
  (10, 'General', 'Aptitude', 'A server processes 120 requests in 15 seconds. At this rate, how many requests will it process in 2 minutes?',
   JSON_ARRAY('720', '840', '960', '1080'), 2, 'Easy', 1),
  (11, 'General', 'Aptitude', 'If 4 developers complete a sprint module in 12 days, how many days will 6 developers take at the same pace?',
   JSON_ARRAY('6 days', '8 days', '9 days', '10 days'), 1, 'Easy', 1),
  (12, 'General', 'Aptitude', 'Find the next number in the sequence: 2, 6, 12, 20, 30, ?',
   JSON_ARRAY('38', '40', '42', '44'), 2, 'Medium', 1)
ON DUPLICATE KEY UPDATE question_text = VALUES(question_text);

INSERT INTO coding_problems (id, job_role_tag, title, difficulty, description, constraints_text, input_format, output_format, starter_code_json, sample_test_cases_json, hidden_test_cases_json, marks)
VALUES
  (1, 'General', 'Two Sum Target Indices', 'Easy',
   'Given an array of integers and a target integer, find the 0-based indices of the two distinct elements whose sum equals target. Print the two indices separated by a space (smaller index first).',
   '2 <= n <= 10^4; -10^6 <= nums[i] <= 10^6; Exactly one valid pair exists.',
   'Line 1: n (integer)\nLine 2: n space-separated integers\nLine 3: target (integer)',
   'Two space-separated 0-based indices i and j (i < j).',
   JSON_OBJECT(
     'python', 'n = int(input())\nnums = list(map(int, input().split()))\ntarget = int(input())\n\n# Write your solution here and print two space-separated indices\n',
     'java', 'import java.util.*;\n\npublic class Main {\n    public static void main(String[] args) {\n        Scanner sc = new Scanner(System.in);\n        int n = sc.nextInt();\n        int[] nums = new int[n];\n        for (int i = 0; i < n; i++) nums[i] = sc.nextInt();\n        int target = sc.nextInt();\n        // Write your solution here\n    }\n}\n',
     'c', '#include <stdio.h>\n\nint main() {\n    int n, target;\n    if (scanf("%d", &n) != 1) return 0;\n    int nums[10005];\n    for (int i = 0; i < n; i++) scanf("%d", &nums[i]);\n    scanf("%d", &target);\n    // Write your solution here\n    return 0;\n}\n',
     'cpp', '#include <iostream>\n#include <vector>\nusing namespace std;\n\nint main() {\n    int n, target;\n    cin >> n;\n    vector<int> nums(n);\n    for (int i = 0; i < n; i++) cin >> nums[i];\n    cin >> target;\n    // Write your solution here\n    return 0;\n}\n'
   ),
   JSON_ARRAY(
     JSON_OBJECT('input', '4\n2 7 11 15\n9', 'expected_output', '0 1', 'explanation', 'nums[0] + nums[1] = 2 + 7 = 9'),
     JSON_OBJECT('input', '3\n3 2 4\n6', 'expected_output', '1 2', 'explanation', 'nums[1] + nums[2] = 2 + 4 = 6')
   ),
   JSON_ARRAY(
     JSON_OBJECT('input', '5\n1 4 3 7 11\n10', 'expected_output', '2 3'),
     JSON_OBJECT('input', '4\n-3 4 3 90\n0', 'expected_output', '0 2'),
     JSON_OBJECT('input', '2\n3 3\n6', 'expected_output', '0 1')
   ),
   50),
  (2, 'General', 'Balanced Brackets Validator', 'Medium',
   'Given a string consisting solely of brackets (, ), {, }, [, ], determine if the input string is valid. Print true if valid, otherwise false.',
   '1 <= len(s) <= 10^4',
   'Single line containing bracket string s.',
   'Print true or false.',
   JSON_OBJECT(
     'python', 's = input().strip()\n# Print "true" if brackets are balanced, otherwise "false"\n',
     'java', 'import java.util.*;\n\npublic class Main {\n    public static void main(String[] args) {\n        Scanner sc = new Scanner(System.in);\n        String s = sc.hasNextLine() ? sc.nextLine().trim() : "";\n        // Write your solution here\n    }\n}\n',
     'c', '#include <stdio.h>\n#include <string.h>\n\nint main() {\n    char s[10005];\n    if (scanf("%10004s", s) != 1) return 0;\n    // Write your solution here\n    return 0;\n}\n',
     'cpp', '#include <iostream>\n#include <string>\nusing namespace std;\n\nint main() {\n    string s;\n    cin >> s;\n    // Write your solution here\n    return 0;\n}\n'
   ),
   JSON_ARRAY(
     JSON_OBJECT('input', '({[]})', 'expected_output', 'true', 'explanation', 'All brackets close in proper nested order.'),
     JSON_OBJECT('input', '([)]', 'expected_output', 'false', 'explanation', 'Mismatched closing order.')
   ),
   JSON_ARRAY(
     JSON_OBJECT('input', '()[]{}', 'expected_output', 'true'),
     JSON_OBJECT('input', '(((', 'expected_output', 'false'),
     JSON_OBJECT('input', '{[()()]}', 'expected_output', 'true')
   ),
   50)
ON DUPLICATE KEY UPDATE title = VALUES(title);

INSERT INTO video_interviews (id, invitation_id, room_id, interviewer_name, interviewer_email, scheduled_at, duration_minutes, meeting_link, status, notes)
VALUES
  (1, 1, 'room-java-2026-001', 'Siddharth Menon (Tech Lead)', 'siddharth.menon@apexcloud.example',
   DATE_ADD(NOW(), INTERVAL 2 DAY), 45, 'http://localhost:5173/video-interview/room-java-2026-001', 'Scheduled',
   'Final technical panel discussion after online assessments.'),
  (2, 3, 'room-java-2026-003', 'Ananya Rao (Engineering Manager)', 'ananya.rao@apexcloud.example',
   DATE_SUB(NOW(), INTERVAL 1 DAY), 45, 'http://localhost:5173/video-interview/room-java-2026-003', 'Completed',
   'Candidate communicated architecture choices clearly.')
ON DUPLICATE KEY UPDATE status = VALUES(status);

INSERT INTO performance_reports (id, invitation_id, mcq_score_percent, coding_score_percent, ai_interview_score_percent, overall_score_percent, technical_knowledge_score, report_summary_json, synced_to_module1)
VALUES
  (1, 3, 85.00, 90.00, 80.00, 85.00, 86.50,
   JSON_OBJECT(
     'strengths', JSON_ARRAY('Strong Core Java & OOP concepts', 'Clean time-optimal coding solution', 'Accurate SQL query reasoning'),
     'improvements', JSON_ARRAY('Elaborate further on JVM GC tuning trade-offs'),
     'recommendation', 'Recommended for Final Panel Review'
   ), 1)
ON DUPLICATE KEY UPDATE overall_score_percent = VALUES(overall_score_percent);
