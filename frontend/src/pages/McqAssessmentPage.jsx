import { useEffect, useState } from 'react';
import { CheckCircle2, Clock, Flag, PlayCircle, Send } from 'lucide-react';
import { mcqApi } from '../services/api';
import { StatusBadge } from '../components/StatusBadge';

export function McqAssessmentPage() {
  const [data, setData] = useState(null);
  const [answers, setAnswers] = useState({});
  const [flagged, setFlagged] = useState({});
  const [currentIndex, setCurrentIndex] = useState(0);
  const [secondsLeft, setSecondsLeft] = useState(0);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  const loadMcq = async () => {
    setLoading(true);
    try {
      const res = await mcqApi.getAssessment();
      setData(res);
      setAnswers(res.answers || {});
      setSecondsLeft(res.remaining_seconds || 0);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadMcq();
  }, []);

  useEffect(() => {
    if (!data || data.status !== 'In Progress') return;
    if (secondsLeft <= 0) {
      handleSubmit(true);
      return;
    }
    const timer = setInterval(() => {
      setSecondsLeft((prev) => (prev <= 1 ? 0 : prev - 1));
    }, 1000);
    return () => clearInterval(timer);
  }, [data?.status, secondsLeft]);

  const handleStart = async () => {
    setError('');
    try {
      const res = await mcqApi.startAssessment();
      setData(res);
      setAnswers(res.answers || {});
      setSecondsLeft(res.remaining_seconds || 1200);
    } catch (err) {
      setError(err.message);
    }
  };

  const handleSelectOption = async (questionId, optIdx) => {
    const updated = { ...answers, [String(questionId)]: optIdx };
    setAnswers(updated);
    try {
      await mcqApi.saveProgress(updated);
    } catch {
      // silent autosave
    }
  };

  const handleSubmit = async (auto = false) => {
    if (submitting) return;
    setSubmitting(true);
    setError('');
    try {
      const res = await mcqApi.submitAssessment(answers);
      setData(res);
      setSecondsLeft(0);
    } catch (err) {
      setError(auto ? 'Time expired; failed to auto-submit: ' + err.message : err.message);
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) return <div className="card">Loading Online Assessment...</div>;
  if (error) return <div className="alert alert-error">{error}</div>;
  if (!data) return null;

  const questions = data.questions || [];
  const currentQ = questions[currentIndex];
  const mins = String(Math.floor(secondsLeft / 60)).padStart(2, '0');
  const secs = String(secondsLeft % 60).padStart(2, '0');

  if (data.status === 'Not Started') {
    const categories = [...new Set(questions.map((q) => q.category))];
    return (
      <div className="card" style={{ maxWidth: 760, margin: '0 auto' }}>
        <h1 className="card-title" style={{ fontSize: '1.4rem' }}>Online MCQ Assessment</h1>
        <p className="card-subtitle" style={{ marginTop: '0.4rem' }}>
          Timed objective examination evaluating technical concepts, aptitude, programming fundamentals, and SQL.
        </p>

        <div className="grid-3" style={{ marginTop: '1.25rem' }}>
          <div style={{ padding: '0.9rem', background: 'var(--surface-muted)', borderRadius: 10 }}>
            <div className="label">Total Questions</div>
            <div style={{ fontSize: '1.3rem', fontWeight: 800 }}>{questions.length}</div>
          </div>
          <div style={{ padding: '0.9rem', background: 'var(--surface-muted)', borderRadius: 10 }}>
            <div className="label">Time Limit</div>
            <div style={{ fontSize: '1.3rem', fontWeight: 800 }}>{data.duration_minutes} mins</div>
          </div>
          <div style={{ padding: '0.9rem', background: 'var(--surface-muted)', borderRadius: 10 }}>
            <div className="label">Status</div>
            <StatusBadge status={data.status} />
          </div>
        </div>

        <div style={{ marginTop: '1.25rem' }}>
          <div className="label">Sections Covered</div>
          <div className="pill-list">
            {categories.map((c) => (
              <span key={c} className="badge badge-primary">{c}</span>
            ))}
          </div>
        </div>

        <div style={{ marginTop: '1.5rem' }}>
          <button className="btn btn-primary" onClick={handleStart}>
            <PlayCircle size={18} /> Start Timed Examination
          </button>
        </div>
      </div>
    );
  }

  if (data.status === 'Submitted' && data.result) {
    const { result } = data;
    return (
      <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
        <div className="card">
          <div className="card-header">
            <div>
              <h1 className="card-title" style={{ fontSize: '1.35rem' }}>MCQ Assessment Results</h1>
              <p className="card-subtitle">Submitted at: {data.submitted_at}</p>
            </div>
            <StatusBadge status="Submitted" />
          </div>

          <div className="grid-3" style={{ marginBottom: '1.25rem' }}>
            <div style={{ padding: '1rem', background: 'var(--primary-soft)', borderRadius: 10 }}>
              <div className="label">Overall MCQ Score</div>
              <div style={{ fontSize: '1.8rem', fontWeight: 800, color: 'var(--primary)' }}>
                {result.score_percent}%
              </div>
            </div>
            <div style={{ padding: '1rem', background: 'var(--success-soft)', borderRadius: 10 }}>
              <div className="label">Correct Answers</div>
              <div style={{ fontSize: '1.8rem', fontWeight: 800, color: 'var(--success)' }}>
                {result.correct_answers} / {result.total_questions}
              </div>
            </div>
            <div style={{ padding: '1rem', background: 'var(--surface-muted)', borderRadius: 10 }}>
              <div className="label">Sections Evaluated</div>
              <div style={{ fontSize: '1.8rem', fontWeight: 800 }}>
                {Object.keys(result.category_breakdown || {}).length}
              </div>
            </div>
          </div>

          <h3 style={{ margin: '0 0 0.75rem', fontSize: '1rem' }}>Section-Wise Breakdown</h3>
          <div className="grid-2">
            {Object.entries(result.category_breakdown || {}).map(([cat, stats]) => (
              <div key={cat} style={{ border: '1px solid var(--border)', borderRadius: 10, padding: '0.85rem' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontWeight: 600, marginBottom: '0.45rem' }}>
                  <span>{cat}</span>
                  <span>{stats.correct}/{stats.total} ({stats.percent}%)</span>
                </div>
                <div className="progress-track">
                  <div className="progress-fill" style={{ width: `${stats.percent}%` }} />
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="card">
          <h3 className="card-title" style={{ marginBottom: '1rem' }}>Answer Key Review</h3>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.9rem' }}>
            {questions.map((q, idx) => {
              const chosen = answers[String(q.id)];
              const isCorrect = Number(chosen) === Number(q.correct_option_index);
              return (
                <div key={q.id} style={{ border: '1px solid var(--border)', borderRadius: 10, padding: '0.9rem' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', gap: '0.5rem', marginBottom: '0.4rem' }}>
                    <span className="badge badge-neutral">Q{idx + 1} • {q.category}</span>
                    <StatusBadge status={isCorrect ? 'Passed' : 'Failed'} />
                  </div>
                  <div style={{ fontWeight: 600, marginBottom: '0.45rem' }}>{q.question_text}</div>
                  <div style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>
                    Your answer: <strong>{chosen !== undefined ? q.options[chosen] : 'Not answered'}</strong> • Correct:{' '}
                    <strong style={{ color: 'var(--success)' }}>{q.options[q.correct_option_index]}</strong>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </div>
    );
  }

  return (
    <div style={{ display: 'grid', gridTemplateColumns: '1fr 290px', gap: '1.25rem', alignItems: 'start' }}>
      <div className="card">
        <div className="card-header">
          <div>
            <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center' }}>
              <span className="badge badge-primary">{currentQ?.category}</span>
              <span className="badge badge-neutral">{currentQ?.difficulty}</span>
            </div>
            <h2 style={{ margin: '0.6rem 0 0', fontSize: '1.1rem' }}>
              Question {currentIndex + 1} of {questions.length}
            </h2>
          </div>

          <div className="badge badge-warning" style={{ fontSize: '0.95rem', padding: '0.4rem 0.85rem' }}>
            <Clock size={16} /> {mins}:{secs}
          </div>
        </div>

        {currentQ && (
          <div>
            <p style={{ fontSize: '1.05rem', fontWeight: 600, lineHeight: 1.5, marginBottom: '1rem' }}>
              {currentQ.question_text}
            </p>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.65rem' }}>
              {currentQ.options.map((opt, idx) => {
                const selected = answers[String(currentQ.id)] === idx;
                return (
                  <button
                    key={idx}
                    type="button"
                    onClick={() => handleSelectOption(currentQ.id, idx)}
                    style={{
                      textAlign: 'left',
                      padding: '0.85rem 1rem',
                      borderRadius: 10,
                      border: selected ? '2px solid var(--primary)' : '1px solid var(--border)',
                      background: selected ? 'var(--primary-soft)' : '#fff',
                      cursor: 'pointer',
                      display: 'flex',
                      alignItems: 'center',
                      gap: '0.75rem',
                      fontFamily: 'inherit',
                      fontSize: '0.93rem',
                      fontWeight: selected ? 600 : 500,
                    }}
                  >
                    <span
                      style={{
                        width: 24,
                        height: 24,
                        borderRadius: '50%',
                        border: '1px solid var(--border)',
                        display: 'inline-flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        background: selected ? 'var(--primary)' : 'var(--surface-muted)',
                        color: selected ? '#fff' : 'var(--text)',
                        fontSize: '0.78rem',
                        fontWeight: 700,
                      }}
                    >
                      {String.fromCharCode(65 + idx)}
                    </span>
                    {opt}
                  </button>
                );
              })}
            </div>

            <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: '1.5rem', flexWrap: 'wrap', gap: '0.75rem' }}>
              <div style={{ display: 'flex', gap: '0.5rem' }}>
                <button
                  type="button"
                  className="btn btn-secondary"
                  disabled={currentIndex === 0}
                  onClick={() => setCurrentIndex((i) => Math.max(0, i - 1))}
                >
                  Previous
                </button>
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={() => setFlagged((f) => ({ ...f, [currentQ.id]: !f[currentQ.id] }))}
                >
                  <Flag size={15} /> {flagged[currentQ.id] ? 'Unflag' : 'Flag for Review'}
                </button>
              </div>

              <div style={{ display: 'flex', gap: '0.5rem' }}>
                {currentIndex < questions.length - 1 ? (
                  <button
                    type="button"
                    className="btn btn-primary"
                    onClick={() => setCurrentIndex((i) => Math.min(questions.length - 1, i + 1))}
                  >
                    Next Question
                  </button>
                ) : (
                  <button
                    type="button"
                    className="btn btn-success"
                    onClick={() => handleSubmit(false)}
                    disabled={submitting}
                  >
                    <Send size={15} /> {submitting ? 'Submitting...' : 'Submit Assessment'}
                  </button>
                )}
              </div>
            </div>
          </div>
        )}
      </div>

      <div className="card">
        <h3 className="card-title" style={{ marginBottom: '0.75rem' }}>Question Navigator</h3>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '0.5rem', marginBottom: '1rem' }}>
          {questions.map((q, idx) => {
            const isAns = answers[String(q.id)] !== undefined;
            const isFlag = Boolean(flagged[q.id]);
            const isCurr = idx === currentIndex;
            return (
              <button
                key={q.id}
                type="button"
                onClick={() => setCurrentIndex(idx)}
                style={{
                  padding: '0.55rem 0',
                  borderRadius: 8,
                  border: isCurr ? '2px solid #0f172a' : '1px solid var(--border)',
                  background: isFlag ? '#fef3c7' : isAns ? '#dcfce7' : '#fff',
                  fontWeight: 700,
                  cursor: 'pointer',
                }}
              >
                {idx + 1}
              </button>
            );
          })}
        </div>

        <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)', marginBottom: '1rem' }}>
          Answered: <strong>{Object.keys(answers).length} / {questions.length}</strong>
        </div>

        <button
          type="button"
          className="btn btn-success"
          style={{ width: '100%' }}
          onClick={() => handleSubmit(false)}
          disabled={submitting}
        >
          <CheckCircle2 size={16} /> Finish &amp; Submit Test
        </button>
      </div>
    </div>
  );
}
