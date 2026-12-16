import { useEffect, useState } from 'react';
import { BarChart3, CheckCircle2, Code2, Eye, Plus, RefreshCw, Send, Users } from 'lucide-react';
import { integrationApi } from '../services/api';
import { StatusBadge } from '../components/StatusBadge';

const DECISIONS = ['Pending Review', 'Shortlisted', 'Interview Scheduled', 'Selected', 'On Hold', 'Rejected'];

export function RecruiterIntegrationPage() {
  const [candidates, setCandidates] = useState([]);
  const [selectedDetail, setSelectedDetail] = useState(null);
  const [compareIds, setCompareIds] = useState([]);
  const [comparison, setComparison] = useState([]);
  const [decisionForm, setDecisionForm] = useState({ recruiter_decision: 'Shortlisted', recruiter_notes: '' });
  const [showInviteModal, setShowInviteModal] = useState(false);
  const [newInvite, setNewInvite] = useState({
    full_name: '',
    email: '',
    company_name: 'ApexCloud Technologies',
    job_title: 'Java Developer',
    job_description: 'Core Java, OOP, Collections Framework, REST APIs, and MySQL.',
    required_skills: 'Java, OOP, MySQL, REST APIs',
  });
  const [createdInviteResult, setCreatedInviteResult] = useState(null);
  const [loading, setLoading] = useState(true);
  const [savingDecision, setSavingDecision] = useState(false);
  const [error, setError] = useState('');

  const loadResults = async () => {
    setLoading(true);
    try {
      const res = await integrationApi.listResults();
      const list = res.candidates || [];
      setCandidates(list);
      if (list.length >= 2 && compareIds.length === 0) {
        const defaultIds = list.slice(0, 3).map((c) => c.invitation_id);
        setCompareIds(defaultIds);
        const cmp = await integrationApi.compareCandidates(defaultIds);
        setComparison(cmp.comparison || []);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadResults();
  }, []);

  const handleInspectCandidate = async (invitationId) => {
    setError('');
    try {
      const detail = await integrationApi.getCandidateDetail(invitationId);
      setSelectedDetail(detail);
      setDecisionForm({
        recruiter_decision: detail.job.recruiter_decision || 'Pending Review',
        recruiter_notes: detail.job.recruiter_notes || '',
      });
    } catch (err) {
      setError(err.message);
    }
  };

  const handleToggleCompare = async (invitationId) => {
    const next = compareIds.includes(invitationId)
      ? compareIds.filter((id) => id !== invitationId)
      : [...compareIds, invitationId];
    setCompareIds(next);
    if (next.length > 0) {
      const cmp = await integrationApi.compareCandidates(next);
      setComparison(cmp.comparison || []);
    } else {
      setComparison([]);
    }
  };

  const handleUpdateDecision = async (e) => {
    e.preventDefault();
    if (!selectedDetail) return;
    setSavingDecision(true);
    try {
      await integrationApi.updateDecision(selectedDetail.invitation_id, decisionForm);
      await loadResults();
      await handleInspectCandidate(selectedDetail.invitation_id);
    } catch (err) {
      setError(err.message);
    } finally {
      setSavingDecision(false);
    }
  };

  const handleSimulateModule1Invite = async (e) => {
    e.preventDefault();
    setError('');
    try {
      const res = await integrationApi.createInvitationFromModule1(newInvite);
      setCreatedInviteResult(res);
      await loadResults();
    } catch (err) {
      setError(err.message);
    }
  };

  if (loading) return <div className="card">Loading Recruiter Integration Dashboard...</div>;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
      <div className="card">
        <div className="card-header">
          <div>
            <span className="badge badge-primary">Module 1 ↔ Module 2 Shared API Integration</span>
            <h1 className="card-title" style={{ fontSize: '1.4rem', marginTop: '0.45rem', display: 'flex', alignItems: 'center', gap: '0.45rem' }}>
              <Users size={22} color="#4f46e5" /> Recruiter Assessment Integration Dashboard
            </h1>
            <p className="card-subtitle">
              View candidate performance, compare candidates, review coding results &amp; AI interviews, and update recruitment decisions synced to Module 1.
            </p>
          </div>
          <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
            <button type="button" className="btn btn-secondary" onClick={loadResults}>
              <RefreshCw size={15} /> Refresh Results
            </button>
            <button type="button" className="btn btn-primary" onClick={() => setShowInviteModal((v) => !v)}>
              <Plus size={15} /> {showInviteModal ? 'Close Module 1 Simulator' : 'Receive Invite from Module 1'}
            </button>
          </div>
        </div>

        {error && <div className="alert alert-error" style={{ marginBottom: '1rem' }}>{error}</div>}

        {showInviteModal && (
          <div style={{ border: '1px solid var(--border)', borderRadius: 10, padding: '1rem', marginBottom: '1.25rem', background: '#f8fafc' }}>
            <h3 style={{ margin: '0 0 0.65rem', fontSize: '1rem' }}>
              Simulate Module 1 Shortlisted Candidate Push (<code>POST /api/integration/invitations</code>)
            </h3>
            <form onSubmit={handleSimulateModule1Invite} className="grid-2">
              <div>
                <label className="label">Candidate Name</label>
                <input className="input" value={newInvite.full_name} onChange={(e) => setNewInvite({ ...newInvite, full_name: e.target.value })} required />
              </div>
              <div>
                <label className="label">Candidate Email</label>
                <input className="input" type="email" value={newInvite.email} onChange={(e) => setNewInvite({ ...newInvite, email: e.target.value })} required />
              </div>
              <div>
                <label className="label">Company Name</label>
                <input className="input" value={newInvite.company_name} onChange={(e) => setNewInvite({ ...newInvite, company_name: e.target.value })} required />
              </div>
              <div>
                <label className="label">Job Title</label>
                <input className="input" value={newInvite.job_title} onChange={(e) => setNewInvite({ ...newInvite, job_title: e.target.value })} required />
              </div>
              <div style={{ gridColumn: '1 / -1' }}>
                <label className="label">Job Description</label>
                <input className="input" value={newInvite.job_description} onChange={(e) => setNewInvite({ ...newInvite, job_description: e.target.value })} required />
              </div>
              <div style={{ gridColumn: '1 / -1', display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '1rem', flexWrap: 'wrap' }}>
                <button type="submit" className="btn btn-success">
                  <Send size={15} /> Generate Unique Invitation Link
                </button>
                {createdInviteResult && (
                  <div className="alert alert-success" style={{ flex: 1 }}>
                    Created token <code>{createdInviteResult.invitation_token}</code> • Verification Code:{' '}
                    <code>{createdInviteResult.verification_code}</code> • Link:{' '}
                    <code>{createdInviteResult.invitation_link}</code>
                  </div>
                )}
              </div>
            </form>
          </div>
        )}

        <div className="table-wrap">
          <table className="table">
            <thead>
              <tr>
                <th>Compare</th>
                <th>Candidate</th>
                <th>Role &amp; Company</th>
                <th>MCQ</th>
                <th>Coding</th>
                <th>AI Interview</th>
                <th>Overall</th>
                <th>Completion &amp; Video</th>
                <th>Decision</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {candidates.map((c) => (
                <tr key={c.invitation_id}>
                  <td>
                    <input
                      type="checkbox"
                      checked={compareIds.includes(c.invitation_id)}
                      onChange={() => handleToggleCompare(c.invitation_id)}
                    />
                  </td>
                  <td>
                    <div style={{ fontWeight: 700 }}>{c.full_name}</div>
                    <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>{c.email}</div>
                  </td>
                  <td>
                    <div style={{ fontWeight: 600 }}>{c.job_title}</div>
                    <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>{c.company_name}</div>
                  </td>
                  <td><strong>{c.scores.mcq_test}%</strong></td>
                  <td><strong>{c.scores.coding_test}%</strong></td>
                  <td><strong>{c.scores.ai_interview}%</strong></td>
                  <td>
                    <span className="badge badge-primary" style={{ fontSize: '0.84rem' }}>{c.scores.overall_score}%</span>
                  </td>
                  <td style={{ fontSize: '0.78rem' }}>
                    <div>MCQ: {c.completion.mcq_status}</div>
                    <div>Coding: {c.completion.coding_attempted}/{c.completion.coding_total}</div>
                    <div>Video: {c.completion.video_interview_status}</div>
                  </td>
                  <td><StatusBadge status={c.recruiter_decision} /></td>
                  <td>
                    <button type="button" className="btn btn-secondary" onClick={() => handleInspectCandidate(c.invitation_id)}>
                      <Eye size={14} /> Review
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {comparison.length > 0 && (
        <div className="card">
          <h2 className="card-title" style={{ display: 'flex', alignItems: 'center', gap: '0.45rem', marginBottom: '0.9rem' }}>
            <BarChart3 size={18} color="#4f46e5" /> Side-by-Side Candidate Comparison
          </h2>
          <div className="grid-3">
            {comparison.map((c) => (
              <div key={c.invitation_id} style={{ border: '1px solid var(--border)', borderRadius: 10, padding: '1rem' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.4rem' }}>
                  <strong>{c.full_name}</strong>
                  <StatusBadge status={c.recruiter_decision} />
                </div>
                <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)', marginBottom: '0.75rem' }}>
                  {c.job_title} • {c.experience_years} yrs exp
                </div>
                {[
                  ['MCQ Test', c.mcq_test],
                  ['Coding Test', c.coding_test],
                  ['AI Interview', c.ai_interview],
                  ['Overall Score', c.overall_score],
                ].map(([label, val]) => (
                  <div key={label} style={{ marginBottom: '0.45rem' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.8rem', fontWeight: 600 }}>
                      <span>{label}</span>
                      <span>{val}%</span>
                    </div>
                    <div className="progress-track">
                      <div className="progress-fill" style={{ width: `${val}%` }} />
                    </div>
                  </div>
                ))}
              </div>
            ))}
          </div>
        </div>
      )}

      {selectedDetail && (
        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title" style={{ fontSize: '1.25rem' }}>
                Detailed Review: {selectedDetail.candidate.full_name} ({selectedDetail.job.job_title})
              </h2>
              <p className="card-subtitle">
                External Module 1 ID: <code>{selectedDetail.external_candidate_id || 'N/A'}</code> • Overall Score:{' '}
                <strong>{selectedDetail.scores.overall_score}%</strong>
              </p>
            </div>
            <StatusBadge status={selectedDetail.job.recruiter_decision} />
          </div>

          <div className="grid-2" style={{ alignItems: 'start' }}>
            <div>
              <h3 style={{ margin: '0 0 0.65rem', fontSize: '1rem', display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
                <Code2 size={16} /> Coding Submissions
              </h3>
              {selectedDetail.coding_submissions.length === 0 ? (
                <div className="alert alert-info">No coding submissions yet.</div>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
                  {selectedDetail.coding_submissions.map((s) => (
                    <div key={s.id} style={{ border: '1px solid var(--border)', borderRadius: 10, padding: '0.85rem' }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.4rem' }}>
                        <strong>{s.problem_title} ({s.language.toUpperCase()})</strong>
                        <StatusBadge status={s.status} />
                      </div>
                      <div style={{ fontSize: '0.82rem', color: 'var(--text-muted)', marginBottom: '0.5rem' }}>
                        Test Cases: {s.passed_test_cases}/{s.total_test_cases} • Score: {s.score_percent}%
                      </div>
                      <pre style={{ background: '#0f172a', color: '#e2e8f0', padding: '0.75rem', borderRadius: 8, overflowX: 'auto', fontSize: '0.78rem', margin: 0 }}>
                        {s.source_code}
                      </pre>
                    </div>
                  ))}
                </div>
              )}

              {selectedDetail.ai_interview && (
                <div style={{ marginTop: '1rem' }}>
                  <h3 style={{ margin: '0 0 0.5rem', fontSize: '1rem' }}>
                    AI Preliminary Interview ({selectedDetail.ai_interview.overall_score_percent}%)
                  </h3>
                  <div className="alert alert-info">{selectedDetail.ai_interview.summary_feedback}</div>
                </div>
              )}
            </div>

            <div style={{ border: '1px solid var(--border)', borderRadius: 10, padding: '1rem', background: '#f8fafc' }}>
              <h3 style={{ margin: '0 0 0.75rem', fontSize: '1rem' }}>Update Recruitment Decision</h3>
              <form onSubmit={handleUpdateDecision} style={{ display: 'flex', flexDirection: 'column', gap: '0.85rem' }}>
                <div>
                  <label className="label">Decision</label>
                  <select
                    className="select"
                    value={decisionForm.recruiter_decision}
                    onChange={(e) => setDecisionForm({ ...decisionForm, recruiter_decision: e.target.value })}
                  >
                    {DECISIONS.map((d) => (
                      <option key={d} value={d}>{d}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="label">Recruiter Notes</label>
                  <textarea
                    className="textarea"
                    rows={4}
                    value={decisionForm.recruiter_notes}
                    onChange={(e) => setDecisionForm({ ...decisionForm, recruiter_notes: e.target.value })}
                    placeholder="Add final interview feedback or decision rationale..."
                  />
                </div>
                <button type="submit" className="btn btn-primary" disabled={savingDecision}>
                  <CheckCircle2 size={16} /> {savingDecision ? 'Syncing to Module 1...' : 'Save Decision & Sync to Module 1'}
                </button>
              </form>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
