import { useEffect, useState } from 'react';
import { Award, CheckCircle2, Download, Printer, RefreshCw } from 'lucide-react';
import { reportApi } from '../services/api';
import { StatusBadge } from '../components/StatusBadge';

export function PerformanceReportPage() {
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState('');

  const loadReport = async () => {
    setLoading(true);
    try {
      const res = await reportApi.getPerformanceReport();
      setReport(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadReport();
  }, []);

  const handleRecalculate = async () => {
    setRefreshing(true);
    try {
      const res = await reportApi.recalculate();
      setReport(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setRefreshing(false);
    }
  };

  const handleExportJson = () => {
    if (!report) return;
    const blob = new Blob([JSON.stringify(report, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `performance-report-${report.candidate.full_name.replace(/\s+/g, '-').toLowerCase()}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  if (loading) return <div className="card">Generating Candidate Performance Report...</div>;
  if (error) return <div className="alert alert-error">{error}</div>;
  if (!report) return null;

  const { candidate, scores, summary } = report;
  const rows = [
    { label: 'MCQ Test', value: scores.mcq_test },
    { label: 'Coding Test', value: scores.coding_test },
    { label: 'AI Interview', value: scores.ai_interview },
    { label: 'Overall Score', value: scores.overall_score, highlight: true },
  ];

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
      <div className="card">
        <div className="card-header">
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', flexWrap: 'wrap' }}>
              <span className="badge badge-primary">Consolidated Performance Report</span>
              <StatusBadge status={candidate.application_status} />
              <StatusBadge status={candidate.recruiter_decision} />
            </div>
            <h1 className="card-title" style={{ fontSize: '1.45rem', marginTop: '0.55rem' }}>
              {candidate.full_name} — {candidate.job_title}
            </h1>
            <p className="card-subtitle">
              {candidate.company_name} • {candidate.email} • Generated: {report.generated_at}
            </p>
          </div>

          <div className="no-print" style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
            <button type="button" className="btn btn-secondary" onClick={handleRecalculate} disabled={refreshing}>
              <RefreshCw size={15} /> {refreshing ? 'Evaluating...' : 'Recalculate'}
            </button>
            <button type="button" className="btn btn-secondary" onClick={handleExportJson}>
              <Download size={15} /> Export JSON
            </button>
            <button type="button" className="btn btn-primary" onClick={() => window.print()}>
              <Printer size={15} /> Print Report
            </button>
          </div>
        </div>

        <div className="grid-4" style={{ marginBottom: '1.25rem' }}>
          {rows.map((r) => (
            <div
              key={r.label}
              style={{
                padding: '1rem',
                borderRadius: 10,
                border: r.highlight ? '2px solid var(--primary)' : '1px solid var(--border)',
                background: r.highlight ? 'var(--primary-soft)' : 'var(--surface-muted)',
              }}
            >
              <div className="label">{r.label}</div>
              <div style={{ fontSize: '1.75rem', fontWeight: 800, color: r.highlight ? 'var(--primary)' : 'var(--text)' }}>
                {r.value}%
              </div>
              <div className="progress-track" style={{ marginTop: '0.5rem' }}>
                <div className="progress-fill" style={{ width: `${r.value}%` }} />
              </div>
            </div>
          ))}
        </div>

        <div className="table-wrap">
          <table className="table">
            <thead>
              <tr>
                <th>Assessment</th>
                <th>Result</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td><strong>MCQ Test</strong></td>
                <td><strong>{scores.mcq_test}%</strong></td>
                <td><StatusBadge status={summary?.completion?.mcq_completed ? 'Completed' : 'Pending'} /></td>
              </tr>
              <tr>
                <td><strong>Coding Test</strong></td>
                <td><strong>{scores.coding_test}%</strong></td>
                <td><StatusBadge status={summary?.completion?.coding_completed ? 'Completed' : 'Pending'} /></td>
              </tr>
              <tr>
                <td><strong>AI Interview</strong></td>
                <td><strong>{scores.ai_interview}%</strong></td>
                <td><StatusBadge status={summary?.completion?.ai_interview_completed ? 'Completed' : 'Pending'} /></td>
              </tr>
              <tr style={{ background: '#eef2ff' }}>
                <td><strong>Overall Score</strong></td>
                <td><strong style={{ color: 'var(--primary)', fontSize: '1.05rem' }}>{scores.overall_score}%</strong></td>
                <td>
                  <span className="badge badge-info">
                    <CheckCircle2 size={13} /> Technical Knowledge: {scores.technical_knowledge}%
                  </span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <div className="grid-2">
        <div className="card">
          <h3 className="card-title" style={{ display: 'flex', alignItems: 'center', gap: '0.45rem', marginBottom: '0.75rem' }}>
            <Award size={18} color="#4f46e5" /> Automated Evaluation Insights
          </h3>
          <div className="alert alert-info" style={{ marginBottom: '0.9rem' }}>
            <strong>Recommendation:</strong> {summary?.recommendation}
          </div>
          <div style={{ marginBottom: '0.8rem' }}>
            <div className="label" style={{ color: 'var(--success)' }}>Key Strengths</div>
            <ul style={{ margin: 0, paddingLeft: '1.15rem', fontSize: '0.88rem' }}>
              {(summary?.strengths || []).map((s, idx) => <li key={idx}>{s}</li>)}
            </ul>
          </div>
          <div>
            <div className="label" style={{ color: 'var(--warning)' }}>Areas for Improvement</div>
            <ul style={{ margin: 0, paddingLeft: '1.15rem', fontSize: '0.88rem' }}>
              {(summary?.improvements || []).map((s, idx) => <li key={idx}>{s}</li>)}
            </ul>
          </div>
        </div>

        <div className="card">
          <h3 className="card-title" style={{ marginBottom: '0.75rem' }}>Coding &amp; Interview Summary</h3>
          {report.coding_submissions?.length > 0 ? (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem', marginBottom: '0.9rem' }}>
              {report.coding_submissions.map((sub, i) => (
                <div key={i} style={{ display: 'flex', justifyContent: 'space-between', padding: '0.55rem 0.75rem', border: '1px solid var(--border)', borderRadius: 8, fontSize: '0.85rem' }}>
                  <span><strong>{sub.title}</strong> ({sub.language.toUpperCase()})</span>
                  <span>{sub.passed_test_cases}/{sub.total_test_cases} passed ({sub.score_percent}%)</span>
                </div>
              ))}
            </div>
          ) : (
            <p style={{ fontSize: '0.86rem', color: 'var(--text-muted)' }}>No coding submissions recorded yet.</p>
          )}

          {report.ai_interview && (
            <div className="alert alert-success" style={{ marginBottom: '0.75rem' }}>
              <div>
                <strong>AI Preliminary Feedback:</strong> {report.ai_interview.summary_feedback || 'In progress'}
              </div>
            </div>
          )}

          {candidate.recruiter_notes && (
            <div style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>
              <strong>Recruiter Notes:</strong> {candidate.recruiter_notes}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
