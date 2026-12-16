import { useEffect, useState } from 'react';
import { Save, UserCheck } from 'lucide-react';
import { candidateApi } from '../services/api';
import { StatusBadge } from '../components/StatusBadge';

export function ProfilePage() {
  const [form, setForm] = useState({
    full_name: '',
    email: '',
    phone: '',
    skills: '',
    experience_years: 0,
    resume_url: '',
    portfolio_url: '',
    bio: '',
    identity_verified: false,
  });
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    candidateApi
      .getProfile()
      .then((p) => {
        setForm({
          ...p,
          skills: (p.skills || []).join(', '),
        });
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    setMessage('');
    setError('');
    try {
      const updated = await candidateApi.updateProfile({
        full_name: form.full_name,
        phone: form.phone,
        skills: form.skills,
        experience_years: Number(form.experience_years),
        resume_url: form.resume_url,
        portfolio_url: form.portfolio_url,
        bio: form.bio,
      });
      setForm({ ...updated, skills: (updated.skills || []).join(', ') });
      setMessage('Profile updated successfully.');
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <div className="card">Loading profile...</div>;

  return (
    <div className="card" style={{ maxWidth: 820, margin: '0 auto' }}>
      <div className="card-header">
        <div>
          <h1 className="card-title" style={{ fontSize: '1.3rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <UserCheck size={22} color="#4f46e5" /> Candidate Profile Management
          </h1>
          <p className="card-subtitle">Keep your contact details, technical skills, and portfolio links updated.</p>
        </div>
        <StatusBadge status={form.identity_verified ? 'Verified' : 'Unverified'} />
      </div>

      {message && <div className="alert alert-success" style={{ marginBottom: '1rem' }}>{message}</div>}
      {error && <div className="alert alert-error" style={{ marginBottom: '1rem' }}>{error}</div>}

      <form onSubmit={handleSave} style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
        <div className="grid-2">
          <div>
            <label className="label">Full Name</label>
            <input
              className="input"
              value={form.full_name}
              onChange={(e) => setForm({ ...form, full_name: e.target.value })}
              required
            />
          </div>
          <div>
            <label className="label">Email (Verified from Module 1)</label>
            <input className="input" value={form.email} disabled />
          </div>
        </div>

        <div className="grid-2">
          <div>
            <label className="label">Phone Number</label>
            <input
              className="input"
              value={form.phone}
              onChange={(e) => setForm({ ...form, phone: e.target.value })}
              placeholder="+91-9876543210"
            />
          </div>
          <div>
            <label className="label">Years of Experience</label>
            <input
              className="input"
              type="number"
              step="0.5"
              min="0"
              value={form.experience_years}
              onChange={(e) => setForm({ ...form, experience_years: e.target.value })}
            />
          </div>
        </div>

        <div>
          <label className="label">Skills (comma-separated)</label>
          <input
            className="input"
            value={form.skills}
            onChange={(e) => setForm({ ...form, skills: e.target.value })}
            placeholder="Java, Spring Boot, MySQL, REST APIs"
          />
        </div>

        <div className="grid-2">
          <div>
            <label className="label">Resume URL</label>
            <input
              className="input"
              value={form.resume_url}
              onChange={(e) => setForm({ ...form, resume_url: e.target.value })}
              placeholder="https://..."
            />
          </div>
          <div>
            <label className="label">Portfolio / GitHub URL</label>
            <input
              className="input"
              value={form.portfolio_url}
              onChange={(e) => setForm({ ...form, portfolio_url: e.target.value })}
              placeholder="https://github.com/..."
            />
          </div>
        </div>

        <div>
          <label className="label">Professional Summary</label>
          <textarea
            className="textarea"
            rows={4}
            value={form.bio}
            onChange={(e) => setForm({ ...form, bio: e.target.value })}
          />
        </div>

        <div style={{ display: 'flex', justifyContent: 'flex-end' }}>
          <button type="submit" className="btn btn-primary" disabled={saving}>
            <Save size={16} /> {saving ? 'Saving...' : 'Save Profile'}
          </button>
        </div>
      </form>
    </div>
  );
}
