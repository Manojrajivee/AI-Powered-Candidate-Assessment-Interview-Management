-- MySQL 8.0 Schema for MODULE 2: AI-Powered Candidate Assessment & Interview Management
-- Developed by: Manoj Rajivee B

CREATE DATABASE IF NOT EXISTS candidate_assessment_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE candidate_assessment_db;

CREATE TABLE IF NOT EXISTS candidates (
  id INT AUTO_INCREMENT PRIMARY KEY,
  external_candidate_id VARCHAR(100) NULL,
  full_name VARCHAR(150) NOT NULL,
  email VARCHAR(190) NOT NULL UNIQUE,
  phone VARCHAR(40) NULL,
  skills JSON NULL,
  experience_years DECIMAL(4,1) DEFAULT 0.0,
  resume_url VARCHAR(500) NULL,
  portfolio_url VARCHAR(500) NULL,
  bio TEXT NULL,
  password_hash VARCHAR(255) NULL,
  identity_verified TINYINT(1) NOT NULL DEFAULT 0,
  verification_code VARCHAR(20) NOT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS invitations (
  id INT AUTO_INCREMENT PRIMARY KEY,
  candidate_id INT NOT NULL,
  invitation_token VARCHAR(120) NOT NULL UNIQUE,
  company_name VARCHAR(180) NOT NULL,
  job_title VARCHAR(180) NOT NULL,
  job_description TEXT NOT NULL,
  required_skills JSON NULL,
  assessment_instructions TEXT NOT NULL,
  available_from DATETIME NOT NULL,
  deadline_at DATETIME NOT NULL,
  application_status VARCHAR(60) NOT NULL DEFAULT 'Invited',
  recruiter_decision VARCHAR(60) NOT NULL DEFAULT 'Pending Review',
  recruiter_notes TEXT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT fk_invitations_candidate FOREIGN KEY (candidate_id) REFERENCES candidates(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS mcq_questions (
  id INT AUTO_INCREMENT PRIMARY KEY,
  job_role_tag VARCHAR(100) NOT NULL DEFAULT 'General',
  category VARCHAR(80) NOT NULL,
  question_text TEXT NOT NULL,
  options_json JSON NOT NULL,
  correct_option_index INT NOT NULL,
  difficulty VARCHAR(30) NOT NULL DEFAULT 'Medium',
  marks INT NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS mcq_attempts (
  id INT AUTO_INCREMENT PRIMARY KEY,
  invitation_id INT NOT NULL UNIQUE,
  started_at DATETIME NULL,
  submitted_at DATETIME NULL,
  duration_minutes INT NOT NULL DEFAULT 20,
  status VARCHAR(40) NOT NULL DEFAULT 'Not Started',
  question_ids_json JSON NULL,
  answers_json JSON NULL,
  total_questions INT NOT NULL DEFAULT 0,
  correct_answers INT NOT NULL DEFAULT 0,
  score_percent DECIMAL(5,2) NOT NULL DEFAULT 0.00,
  category_breakdown_json JSON NULL,
  CONSTRAINT fk_mcq_attempt_invitation FOREIGN KEY (invitation_id) REFERENCES invitations(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS coding_problems (
  id INT AUTO_INCREMENT PRIMARY KEY,
  job_role_tag VARCHAR(100) NOT NULL DEFAULT 'General',
  title VARCHAR(180) NOT NULL,
  difficulty VARCHAR(30) NOT NULL DEFAULT 'Medium',
  description TEXT NOT NULL,
  constraints_text TEXT NULL,
  input_format TEXT NULL,
  output_format TEXT NULL,
  starter_code_json JSON NOT NULL,
  sample_test_cases_json JSON NOT NULL,
  hidden_test_cases_json JSON NOT NULL,
  marks INT NOT NULL DEFAULT 50
);

CREATE TABLE IF NOT EXISTS coding_submissions (
  id INT AUTO_INCREMENT PRIMARY KEY,
  invitation_id INT NOT NULL,
  problem_id INT NOT NULL,
  language VARCHAR(20) NOT NULL,
  source_code MEDIUMTEXT NOT NULL,
  status VARCHAR(40) NOT NULL DEFAULT 'Pending',
  passed_test_cases INT NOT NULL DEFAULT 0,
  total_test_cases INT NOT NULL DEFAULT 0,
  score_percent DECIMAL(5,2) NOT NULL DEFAULT 0.00,
  execution_results_json JSON NULL,
  execution_mode VARCHAR(30) NOT NULL DEFAULT 'judge0',
  submitted_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_coding_sub_invitation FOREIGN KEY (invitation_id) REFERENCES invitations(id) ON DELETE CASCADE,
  CONSTRAINT fk_coding_sub_problem FOREIGN KEY (problem_id) REFERENCES coding_problems(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS ai_interview_sessions (
  id INT AUTO_INCREMENT PRIMARY KEY,
  invitation_id INT NOT NULL UNIQUE,
  job_role VARCHAR(150) NOT NULL,
  questions_json JSON NOT NULL,
  responses_json JSON NULL,
  overall_score_percent DECIMAL(5,2) NOT NULL DEFAULT 0.00,
  summary_feedback TEXT NULL,
  evaluation_criteria_json JSON NULL,
  status VARCHAR(40) NOT NULL DEFAULT 'Not Started',
  started_at DATETIME NULL,
  completed_at DATETIME NULL,
  CONSTRAINT fk_ai_interview_invitation FOREIGN KEY (invitation_id) REFERENCES invitations(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS video_interviews (
  id INT AUTO_INCREMENT PRIMARY KEY,
  invitation_id INT NOT NULL,
  room_id VARCHAR(120) NOT NULL UNIQUE,
  interviewer_name VARCHAR(150) NOT NULL,
  interviewer_email VARCHAR(190) NULL,
  scheduled_at DATETIME NOT NULL,
  duration_minutes INT NOT NULL DEFAULT 45,
  meeting_link VARCHAR(500) NOT NULL,
  status VARCHAR(40) NOT NULL DEFAULT 'Scheduled',
  notes TEXT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT fk_video_invitation FOREIGN KEY (invitation_id) REFERENCES invitations(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS webrtc_signals (
  id INT AUTO_INCREMENT PRIMARY KEY,
  room_id VARCHAR(120) NOT NULL,
  sender_role VARCHAR(30) NOT NULL,
  sender_id VARCHAR(100) NOT NULL,
  signal_type VARCHAR(40) NOT NULL,
  payload_json JSON NOT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_webrtc_room_id (room_id, id)
);

CREATE TABLE IF NOT EXISTS performance_reports (
  id INT AUTO_INCREMENT PRIMARY KEY,
  invitation_id INT NOT NULL UNIQUE,
  mcq_score_percent DECIMAL(5,2) NOT NULL DEFAULT 0.00,
  coding_score_percent DECIMAL(5,2) NOT NULL DEFAULT 0.00,
  ai_interview_score_percent DECIMAL(5,2) NOT NULL DEFAULT 0.00,
  overall_score_percent DECIMAL(5,2) NOT NULL DEFAULT 0.00,
  technical_knowledge_score DECIMAL(5,2) NOT NULL DEFAULT 0.00,
  report_summary_json JSON NULL,
  synced_to_module1 TINYINT(1) NOT NULL DEFAULT 0,
  generated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT fk_report_invitation FOREIGN KEY (invitation_id) REFERENCES invitations(id) ON DELETE CASCADE
);
