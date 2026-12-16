# MODULE 2 – AI-Powered Candidate Assessment & Interview Management

**Developed by:** Manoj Rajivee B

A dedicated **Candidate Assessment & Interview Management Platform** built for Module 2, designed to integrate cleanly with Module 1 via shared REST APIs.

---

## Architecture & Tech Stack

| Component | Technology |
| --- | --- |
| **Frontend** | React.js (Vite, React Router, Lucide Icons) |
| **Backend** | Python Flask (Blueprints, JWT Auth) |
| **Database** | MySQL 8.0 (`schema.sql` & `seed.sql`) |
| **Coding Assessment** | Judge0 API (Java, Python, C, C++) |
| **AI Interview** | Google Gemini API (JD question generation & criteria evaluation) |
| **Video Interview** | WebRTC (PeerConnection + Flask signaling) |
| **Authentication** | JWT (`PyJWT`) + Invitation Token Verification |
| **Result Evaluation** | Python Automated Assessment Evaluation Engine |

---

## Features Implemented (Module 2 Only)

1. **Candidate Authentication & Portal Access**: Unique invitation link (`/invite/:token`), identity verification, JWT login, profile management, and assigned job details.
2. **Candidate Dashboard**: Company name, job position, instructions, availability window, deadline, interview schedule, and application status.
3. **Online Assessment Module (MCQ)**: Time-limited exam covering Technical, Aptitude, Programming Fundamentals, and Database & SQL with auto-submit and category breakdown.
4. **Technical Coding Assessment**: Online code editor supporting **Java, Python, C, C++**, sample test cases, hidden test cases, and Judge0 API evaluation (with a local Python fallback when no Judge0 key is configured).
5. **AI-Powered Preliminary Interview**: Generates JD-tailored questions (e.g., Java Developer: JDK/JRE/JVM, OOP, ArrayList vs LinkedList), accepts **text or voice responses** (Web Speech API), evaluates via Gemini LLM criteria, and generates preliminary feedback.
6. **Online Video Interview Management**: Interview scheduling, meeting links, status tracking, and live **WebRTC** video room with mic/camera toggles, screen share, and room chat.
7. **Automated Assessment Evaluation & Performance Report**: Consolidated scorecard (`MCQ Test`, `Coding Test`, `AI Interview`, `Overall Score`) with strengths, improvements, print, and JSON export.
8. **Recruiter Dashboard Integration (Module 1 ↔ Module 2 APIs)**:
   - `POST /api/integration/invitations` — Receive shortlisted candidate + job from Module 1 and generate unique invitation link.
   - `GET /api/integration/results` & `GET /api/integration/results/<id>` — Retrieve consolidated candidate scores, coding submissions, and AI interview feedback.
   - `GET /api/integration/compare` — Side-by-side candidate comparison.
   - `PATCH /api/integration/decisions/<id>` — Update recruitment decisions (`Shortlisted`, `Selected`, `On Hold`, `Rejected`, etc.) and sync with Module 1.

---

## Setup & Running Locally

### 1. MySQL Database Setup
Run the schema and seed SQL scripts in MySQL Workbench or CLI:
```bash
mysql -u root -p < database/schema.sql
mysql -u root -p < database/seed.sql
```

### 2. Python Flask Backend
```bash
cd backend
python -m venv .venv
# Windows:
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
# Edit .env with your MySQL credentials, JUDGE0_API_KEY, and GEMINI_API_KEY
python app.py
```
> **Note:** For quick local testing without a MySQL server, set `USE_SQLITE_FALLBACK=true` in `backend/.env`.

Run automated backend tests:
```bash
cd backend
pytest -v
```

### 3. React.js Frontend
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`. Use the seeded demo invitation cards on the login screen (e.g., `INV-JAVA-2026-001` / `aarav.sharma@example.com` / `JAVA2026`) or switch to the **Recruiter Integration** tab.
