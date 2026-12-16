import { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { ArrowRight, CheckCircle2, KeyRound, Mail, ShieldCheck, Users } from 'lucide-react';
import { authApi } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { StatusBadge } from '../components/StatusBadge';

export function PortalLoginPage() {
  const { token: urlToken } = useParams();
  const navigate = useNavigate();
  const { isAuthenticated, isRecruiter, loginSession } = useAuth();

  const [mode, setMode] = useState(urlToken ? 'verify' : 'verify'); // 'verify' | 'login' | 'recruiter'
  const [invitePreview, setInvitePreview] = useState(null);
  const [demoInvites, setDemoInvites] = useState([]);

  const [invitationToken, setInvitationToken] = useState(urlToken || 'INV-JAVA-2026-001');
  const [email, setEmail] = useState('');
  const [verificationCode, setVerificationCode] = useState('');
  const [password, setPassword] = useState('');
  const [recruiterEmail, setRecruiterEmail] = useState('recruiter@apexcloud.example');
  const [recruiterName, setRecruiterName] = useState('Tech Recruiter (Module 1 Sync)');

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    if (isAuthenticated) {
      navigate(isRecruiter ? '/recruiter' : '/dashboard', { replace: true });
    }
  }, [isAuthenticated, isRecruiter, navigate]);

  useEffect(() => {
    authApi.getDemoInvitations().then((res) => setDemoInvites(res.invitations || [])).catch(() => {});
  }, []);

  useEffect(() => {
    if (urlToken) {
      setInvitationToken(urlToken);
      handleInspectToken(urlToken);
    }
  }, [urlToken]);

  const handleInspectToken = async (tok) => {
    const clean = (tok || invitationToken).trim();
    if (!clean) return;
    setError('');
    try {
      const info = await authApi.inspectInvite(clean);
      setInvitePreview(info);
    } catch (err) {
      setInvitePreview(null);
      setError(err.message);
    }
  };

  const handleVerifySubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');
    try {
      const session = await authApi.verifyIdentity({
        invitation_token: invitationToken,
        email,
        verification_code: verificationCode,
        password,
      });
      loginSession(session);
      navigate('/dashboard');
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleCandidateLogin = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');
    try {
      const session = await authApi.loginCandidate({
        email,
        password,
        verification_code: verificationCode,
        invitation_token: invitationToken,
      });
      loginSession(session);
      navigate('/dashboard');
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleRecruiterLogin = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');
    try {
      const session = await authApi.loginRecruiter({
        email: recruiterEmail,
        name: recruiterName,
      });
      loginSession(session);
      navigate('/recruiter');
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const applyDemo = (inv) => {
    setMode('verify');
    setInvitationToken(inv.invitation_token);
    setEmail(inv.email);
    setVerificationCode(inv.verification_code);
    handleInspectToken(inv.invitation_token);
  };

  return (
    <div style={{ minHeight: '100vh', background: 'linear-gradient(135deg, #0f172a 0%, #1e1b4b 55%, #0f172a 100%)', padding: '2rem 1rem' }}>
      <div style={{ maxWidth: 1080, margin: '0 auto' }}>
        <div style={{ textAlign: 'center', color: '#f8fafc', marginBottom: '2rem' }}>
          <span className="brand-badge" style={{ display: 'inline-block', marginBottom: '0.75rem' }}>
            MODULE 2 • AI-POWERED CANDIDATE ASSESSMENT &amp; INTERVIEW MANAGEMENT
          </span>
          <h1 style={{ margin: 0, fontSize: '2rem', fontWeight: 800 }}>Candidate Assessment Portal</h1>
          <p style={{ color: '#cbd5e1', marginTop: '0.5rem', fontSize: '0.98rem' }}>
            Verify your Module 1 recruitment invitation link to access online MCQs, Judge0 coding challenges, Gemini AI interviews, and WebRTC video interviews.
          </p>
        </div>

        <div className="grid-2" style={{ alignItems: 'start' }}>
          <div className="card" style={{ padding: '1.75rem' }}>
            <div style={{ display: 'flex', gap: '0.5rem', marginBottom: '1.25rem', flexWrap: 'wrap' }}>
              <button
                type="button"
                className={`btn ${mode === 'verify' ? 'btn-primary' : 'btn-secondary'}`}
                onClick={() => { setMode('verify'); setError(''); }}
              >
                <ShieldCheck size={16} /> Invitation Access
              </button>
              <button
                type="button"
                className={`btn ${mode === 'login' ? 'btn-primary' : 'btn-secondary'}`}
                onClick={() => { setMode('login'); setError(''); }}
              >
                <KeyRound size={16} /> Secure Login
              </button>
              <button
                type="button"
                className={`btn ${mode === 'recruiter' ? 'btn-primary' : 'btn-secondary'}`}
                onClick={() => { setMode('recruiter'); setError(''); }}
              >
                <Users size={16} /> Recruiter Integration
              </button>
            </div>

            {error && (
              <div className="alert alert-error" style={{ marginBottom: '1rem' }}>
                {error}
              </div>
            )}

            {mode === 'verify' && (
              <form onSubmit={handleVerifySubmit} style={{ display: 'flex', flexDirection: 'column', gap: '0.95rem' }}>
                <div>
                  <label className="label">Unique Invitation Token (from email link)</label>
                  <div style={{ display: 'flex', gap: '0.5rem' }}>
                    <input
                      className="input"
                      value={invitationToken}
                      onChange={(e) => setInvitationToken(e.target.value)}
                      placeholder="e.g. INV-JAVA-2026-001"
                      required
                    />
                    <button
                      type="button"
                      className="btn btn-secondary"
                      onClick={() => handleInspectToken(invitationToken)}
                    >
                      Check
                    </button>
                  </div>
                </div>

                {invitePreview && (
                  <div className="alert alert-info" style={{ flexDirection: 'column', gap: '0.3rem' }}>
                    <div style={{ fontWeight: 700, display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
                      <CheckCircle2 size={16} /> {invitePreview.company_name} — {invitePreview.job_title}
                    </div>
                    <div style={{ fontSize: '0.82rem' }}>
                      Candidate: <strong>{invitePreview.candidate_name}</strong> ({invitePreview.masked_email})
                    </div>
                  </div>
                )}

                <div>
                  <label className="label">Registered Email Address</label>
                  <input
                    className="input"
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="candidate@example.com"
                    required
                  />
                </div>

                <div>
                  <label className="label">Identity Verification Code</label>
                  <input
                    className="input"
                    value={verificationCode}
                    onChange={(e) => setVerificationCode(e.target.value)}
                    placeholder="e.g. JAVA2026"
                    required
                  />
                </div>

                <div>
                  <label className="label">Set Portal Password (optional, for future logins)</label>
                  <input
                    className="input"
                    type="password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Optional secure password"
                  />
                </div>

                <button type="submit" className="btn btn-primary" disabled={loading}>
                  {loading ? 'Verifying Identity...' : 'Verify Identity & Enter Portal'} <ArrowRight size={16} />
                </button>
              </form>
            )}

            {mode === 'login' && (
              <form onSubmit={handleCandidateLogin} style={{ display: 'flex', flexDirection: 'column', gap: '0.95rem' }}>
                <div>
                  <label className="label">Candidate Email</label>
                  <input
                    className="input"
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="candidate@example.com"
                    required
                  />
                </div>
                <div>
                  <label className="label">Password (or leave blank &amp; use Verification Code)</label>
                  <input
                    className="input"
                    type="password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Enter your password"
                  />
                </div>
                <div>
                  <label className="label">Verification Code (if password not set)</label>
                  <input
                    className="input"
                    value={verificationCode}
                    onChange={(e) => setVerificationCode(e.target.value)}
                    placeholder="e.g. JAVA2026"
                  />
                </div>
                <button type="submit" className="btn btn-primary" disabled={loading}>
                  {loading ? 'Signing in...' : 'Secure Login'} <ArrowRight size={16} />
                </button>
              </form>
            )}

            {mode === 'recruiter' && (
              <form onSubmit={handleRecruiterLogin} style={{ display: 'flex', flexDirection: 'column', gap: '0.95rem' }}>
                <div className="alert alert-info">
                  Access the Module 2 Recruiter Integration Dashboard to review candidate results, compare scores, inspect code submissions, and update decisions synced with Module 1.
                </div>
                <div>
                  <label className="label">Recruiter Name</label>
                  <input
                    className="input"
                    value={recruiterName}
                    onChange={(e) => setRecruiterName(e.target.value)}
                    required
                  />
                </div>
                <div>
                  <label className="label">Recruiter Email</label>
                  <input
                    className="input"
                    type="email"
                    value={recruiterEmail}
                    onChange={(e) => setRecruiterEmail(e.target.value)}
                    required
                  />
                </div>
                <button type="submit" className="btn btn-primary" disabled={loading}>
                  {loading ? 'Opening Dashboard...' : 'Open Recruiter Integration Dashboard'} <ArrowRight size={16} />
                </button>
              </form>
            )}
          </div>

          <div className="card" style={{ padding: '1.75rem' }}>
            <div className="card-header">
              <div>
                <h2 className="card-title" style={{ display: 'flex', alignItems: 'center', gap: '0.45rem' }}>
                  <Mail size={18} color="#4f46e5" /> Sample Invitations from Module 1
                </h2>
                <p className="card-subtitle">
                  Click any invitation below to auto-fill its unique link token, email, and verification code for testing Module 2.
                </p>
              </div>
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
              {demoInvites.length === 0 ? (
                <div className="alert alert-warning">
                  Backend server not reachable yet. Start Flask on port 5000 to load invitations.
                </div>
              ) : (
                demoInvites.map((inv) => (
                  <div
                    key={inv.invitation_token}
                    style={{
                      border: '1px solid var(--border)',
                      borderRadius: 10,
                      padding: '0.9rem',
                      display: 'flex',
                      justifyContent: 'space-between',
                      alignItems: 'center',
                      gap: '0.75rem',
                      background: '#f8fafc',
                    }}
                  >
                    <div>
                      <div style={{ fontWeight: 700, fontSize: '0.95rem' }}>
                        {inv.full_name} — {inv.job_title}
                      </div>
                      <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)', marginTop: '0.2rem' }}>
                        {inv.company_name} • <code>{inv.invitation_token}</code> • Code: <code>{inv.verification_code}</code>
                      </div>
                      <div style={{ marginTop: '0.35rem' }}>
                        <StatusBadge status={inv.application_status} />
                      </div>
                    </div>
                    <button type="button" className="btn btn-secondary" onClick={() => applyDemo(inv)}>
                      Use Invite
                    </button>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
