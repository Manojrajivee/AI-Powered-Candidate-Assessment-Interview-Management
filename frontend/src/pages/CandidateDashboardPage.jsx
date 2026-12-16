import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Award,
  Bot,
  Briefcase,
  Building2,
  Calendar,
  Clock,
  Code2,
  ExternalLink,
  FileCheck2,
  Info,
  Video,
} from 'lucide-react';
import { candidateApi } from '../services/api';
import { StatusBadge } from '../components/StatusBadge';

export function CandidateDashboardPage() {
  const [data, setData] = useState(null);
  const [showJd, setShowJd] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    candidateApi
      .getDashboard()
      .then(setData)
      .catch((err) => setError(err.message));
  }, []);

  if (error) return <div className="alert alert-error">{error}</div>;
  if (!data) return <div className="card">Loading Candidate Dashboard...</div>;

  const { candidate, dashboard } = data;
  const { progress, interview_schedule: schedule } = dashboard;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
      <div className="card" style={{ background: 'linear-gradient(120deg, #eef2ff 0%, #ffffff 55%, #ecfdf5 100%)' }}>
        <div className="card-header" style={{ marginBottom: '0.75rem' }}>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', flexWrap: 'wrap' }}>
              <span className="badge badge-primary">
                <Building2 size={13} /> {dashboard.company_name}
              </span>
              <StatusBadge status={dashboard.application_status} />
              <StatusBadge status={dashboard.test_availability} />
            </div>
            <h1 style={{ margin: '0.6rem 0 0.2rem', fontSize: '1.65rem', fontWeight: 800 }}>
              Welcome, {candidate.full_name}
            </h1>
            <p className="card-subtitle" style={{ fontSize: '0.95rem' }}>
              Assigned Position: <strong>{dashboard.job_title}</strong> • Recruiter Status:{' '}
              <strong>{dashboard.recruiter_decision}</strong>
            </p>
          </div>
          <button className="btn btn-secondary" onClick={() => setShowJd((v) => !v)}>
            <Briefcase size={16} /> {showJd ? 'Hide Job Details' : 'View Assigned Job Details'}
          </button>
        </div>

        <div className="grid-3" style={{ marginTop: '1rem' }}>
          <div style={{ background: '#fff', border: '1px solid var(--border)', borderRadius: 10, padding: '0.85rem' }}>
            <div className="label" style={{ display: 'flex', alignItems: 'center', gap: '0.35rem' }}>
              <Clock size={14} /> Assessment Availability
            </div>
            <div style={{ fontWeight: 700, fontSize: '0.92rem' }}>{dashboard.test_availability}</div>
            <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)', marginTop: '0.2rem' }}>
              From: {dashboard.available_from}
            </div>
          </div>

          <div style={{ background: '#fff', border: '1px solid var(--border)', borderRadius: 10, padding: '0.85rem' }}>
            <div className="label" style={{ display: 'flex', alignItems: 'center', gap: '0.35rem' }}>
              <Calendar size={14} /> Assessment Deadline
            </div>
            <div style={{ fontWeight: 700, fontSize: '0.92rem', color: '#b45309' }}>{dashboard.deadline_at}</div>
            <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)', marginTop: '0.2rem' }}>
              Submit all modules before deadline
            </div>
          </div>

          <div style={{ background: '#fff', border: '1px solid var(--border)', borderRadius: 10, padding: '0.85rem' }}>
            <div className="label" style={{ display: 'flex', alignItems: 'center', gap: '0.35rem' }}>
              <Video size={14} /> Scheduled Video Interview
            </div>
            {schedule ? (
              <>
                <div style={{ fontWeight: 700, fontSize: '0.9rem' }}>{schedule.scheduled_at}</div>
                <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)', marginTop: '0.2rem', display: 'flex', gap: '0.4rem', alignItems: 'center' }}>
                  <span>{schedule.interviewer_name}</span>
                  <StatusBadge status={schedule.status} />
                </div>
              </>
            ) : (
              <div style={{ fontSize: '0.86rem', color: 'var(--text-muted)' }}>
                Not scheduled yet. <Link to="/video-interview" style={{ color: 'var(--primary)', fontWeight: 600 }}>Schedule now</Link>
              </div>
            )}
          </div>
        </div>

        {showJd && (
          <div style={{ marginTop: '1rem', padding: '1rem', background: '#fff', borderRadius: 10, border: '1px solid var(--border)' }}>
            <h3 style={{ margin: '0 0 0.45rem', fontSize: '1rem' }}>Job Description — {dashboard.job_title}</h3>
            <p style={{ margin: '0 0 0.75rem', fontSize: '0.9rem', color: 'var(--text-muted)', lineHeight: 1.55 }}>
              {dashboard.job_description}
            </p>
            <div className="pill-list">
              {(dashboard.required_skills || []).map((skill) => (
                <span key={skill} className="skill-pill">{skill}</span>
              ))}
            </div>
          </div>
        )}
      </div>

      <div className="alert alert-info">
        <Info size={18} style={{ flexShrink: 0, marginTop: 2 }} />
        <div>
          <strong>Assessment Instructions:</strong> {dashboard.assessment_instructions}
        </div>
      </div>

      <div className="grid-3">
        <div className="card" style={{ display: 'flex', flexDirection: 'column', justifyContent: 'space-between', gap: '1rem' }}>
          <div>
            <div className="card-header">
              <FileCheck2 size={24} color="#4f46e5" />
              <StatusBadge status={progress.mcq.status} />
            </div>
            <h3 className="card-title">1. Online MCQ Assessment</h3>
            <p className="card-subtitle">
              Time-limited test covering Technical, Aptitude, Programming Fundamentals, and Database &amp; SQL.
            </p>
            {progress.mcq.score_percent !== null && (
              <div style={{ marginTop: '0.75rem', fontWeight: 700, color: 'var(--success)' }}>
                Score: {progress.mcq.score_percent}%
              </div>
            )}
          </div>
          <Link to="/assessment/mcq" className="btn btn-primary">
            {progress.mcq.status === 'Submitted' ? 'Review MCQ Result' : 'Start / Resume MCQ Test'}
          </Link>
        </div>

        <div className="card" style={{ display: 'flex', flexDirection: 'column', justifyContent: 'space-between', gap: '1rem' }}>
          <div>
            <div className="card-header">
              <Code2 size={24} color="#0284c7" />
              <StatusBadge status={progress.coding.status} />
            </div>
            <h3 className="card-title">2. Technical Coding Assessment</h3>
            <p className="card-subtitle">
              Solve algorithmic coding challenges in Java, Python, C, or C++ with Judge0 test-case evaluation.
            </p>
            <div style={{ marginTop: '0.75rem', fontSize: '0.85rem', color: 'var(--text-muted)' }}>
              Attempted: <strong>{progress.coding.solved_or_attempted} / {progress.coding.total_problems}</strong> problems
            </div>
          </div>
          <Link to="/assessment/coding" className="btn btn-primary">
            Open Coding IDE
          </Link>
        </div>

        <div className="card" style={{ display: 'flex', flexDirection: 'column', justifyContent: 'space-between', gap: '1rem' }}>
          <div>
            <div className="card-header">
              <Bot size={24} color="#059669" />
              <StatusBadge status={progress.ai_interview.status} />
            </div>
            <h3 className="card-title">3. AI Preliminary Interview</h3>
            <p className="card-subtitle">
              Role-specific technical Q&amp;A powered by Gemini AI with text or voice responses and instant feedback.
            </p>
            {progress.ai_interview.score_percent !== null && (
              <div style={{ marginTop: '0.75rem', fontWeight: 700, color: 'var(--success)' }}>
                AI Score: {progress.ai_interview.score_percent}%
              </div>
            )}
          </div>
          <Link to="/assessment/ai-interview" className="btn btn-primary">
            {progress.ai_interview.status === 'Completed' ? 'View AI Evaluation' : 'Launch AI Interview'}
          </Link>
        </div>
      </div>

      <div className="grid-2">
        <div className="card" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '1rem', flexWrap: 'wrap' }}>
          <div>
            <h3 className="card-title" style={{ display: 'flex', alignItems: 'center', gap: '0.45rem' }}>
              <Video size={20} color="#4f46e5" /> 4. Online Video Interview (WebRTC)
            </h3>
            <p className="card-subtitle">
              Schedule your session, view meeting links, and join live peer-to-peer video interviews.
            </p>
          </div>
          <div style={{ display: 'flex', gap: '0.5rem' }}>
            {schedule?.room_id && (
              <Link to={`/video-interview/${schedule.room_id}`} className="btn btn-success">
                Join Room <ExternalLink size={14} />
              </Link>
            )}
            <Link to="/video-interview" className="btn btn-secondary">
              Manage Schedule
            </Link>
          </div>
        </div>

        <div className="card" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '1rem', flexWrap: 'wrap' }}>
          <div>
            <h3 className="card-title" style={{ display: 'flex', alignItems: 'center', gap: '0.45rem' }}>
              <Award size={20} color="#d97706" /> 5. Consolidated Performance Report
            </h3>
            <p className="card-subtitle">
              View your automated MCQ, Coding, AI Interview, and Overall Score report synced to recruiters.
            </p>
          </div>
          <Link to="/report" className="btn btn-primary">
            View Report {progress.performance_report.overall_score_percent !== null ? `(${progress.performance_report.overall_score_percent}%)` : ''}
          </Link>
        </div>
      </div>
    </div>
  );
}
