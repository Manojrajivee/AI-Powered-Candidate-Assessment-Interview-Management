import { useEffect, useRef, useState } from 'react';
import { Bot, CheckCircle2, Mic, MicOff, Send, Sparkles } from 'lucide-react';
import { aiInterviewApi } from '../services/api';
import { StatusBadge } from '../components/StatusBadge';

export function AiInterviewPage() {
  const [session, setSession] = useState(null);
  const [activeQIndex, setActiveQIndex] = useState(0);
  const [answerText, setAnswerText] = useState('');
  const [inputMode, setInputMode] = useState('text');
  const [listening, setListening] = useState(false);
  const [speechSupported, setSpeechSupported] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [completing, setCompleting] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const recognitionRef = useRef(null);

  useEffect(() => {
    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
    setSpeechSupported(Boolean(SpeechRec));

    aiInterviewApi
      .getSession()
      .then((res) => {
        setSession(res);
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));

    return () => {
      if (recognitionRef.current) {
        recognitionRef.current.stop();
      }
    };
  }, []);

  const questions = session?.questions || [];
  const responses = session?.responses || [];
  const currentQ = questions[activeQIndex];
  const currentResponse = currentQ
    ? responses.find((r) => Number(r.question_id) === Number(currentQ.id))
    : null;

  useEffect(() => {
    if (currentResponse) {
      setAnswerText(currentResponse.answer_text || '');
      setInputMode(currentResponse.input_mode || 'text');
    } else {
      setAnswerText('');
      setInputMode('text');
    }
  }, [activeQIndex, session?.id]);

  const toggleVoiceCapture = () => {
    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRec) return;

    if (listening && recognitionRef.current) {
      recognitionRef.current.stop();
      setListening(false);
      return;
    }

    const recognition = new SpeechRec();
    recognition.lang = 'en-US';
    recognition.continuous = true;
    recognition.interimResults = true;

    recognition.onresult = (event) => {
      let transcript = '';
      for (let i = 0; i < event.results.length; i += 1) {
        transcript += event.results[i][0].transcript + ' ';
      }
      setAnswerText(transcript.trim());
      setInputMode('voice');
    };

    recognition.onerror = () => {
      setListening(false);
    };
    recognition.onend = () => {
      setListening(false);
    };

    recognitionRef.current = recognition;
    recognition.start();
    setListening(true);
    setInputMode('voice');
  };

  const handleSubmitAnswer = async () => {
    if (!currentQ || !answerText.trim()) return;
    if (listening && recognitionRef.current) {
      recognitionRef.current.stop();
      setListening(false);
    }
    setSubmitting(true);
    setError('');
    try {
      const res = await aiInterviewApi.submitAnswer({
        question_id: currentQ.id,
        answer_text: answerText,
        input_mode: inputMode,
      });
      setSession(res.session);
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const handleComplete = async () => {
    setCompleting(true);
    setError('');
    try {
      const res = await aiInterviewApi.completeInterview();
      setSession(res.session);
    } catch (err) {
      setError(err.message);
    } finally {
      setCompleting(false);
    }
  };

  if (loading) return <div className="card">Generating JD-specific AI Interview questions...</div>;
  if (!session) return <div className="alert alert-error">{error || 'Unable to load AI interview.'}</div>;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
      <div className="card">
        <div className="card-header">
          <div>
            <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center' }}>
              <span className="badge badge-primary">
                <Sparkles size={13} /> Gemini AI Preliminary Interview
              </span>
              <StatusBadge status={session.status} />
            </div>
            <h1 className="card-title" style={{ fontSize: '1.35rem', marginTop: '0.5rem' }}>
              Role: {session.job_role}
            </h1>
            <p className="card-subtitle">{session.disclaimer}</p>
          </div>
          <div style={{ textAlign: 'right' }}>
            <div className="label">Preliminary Score</div>
            <div style={{ fontSize: '1.6rem', fontWeight: 800, color: 'var(--primary)' }}>
              {session.overall_score_percent}%
            </div>
          </div>
        </div>

        <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
          {questions.map((q, idx) => {
            const answered = responses.some((r) => Number(r.question_id) === Number(q.id));
            return (
              <button
                key={q.id}
                type="button"
                className={`btn ${idx === activeQIndex ? 'btn-primary' : 'btn-secondary'}`}
                onClick={() => setActiveQIndex(idx)}
              >
                {answered && <CheckCircle2 size={14} />} Q{idx + 1}: {q.topic}
              </button>
            );
          })}
        </div>
      </div>

      {error && <div className="alert alert-error">{error}</div>}

      {currentQ && (
        <div className="grid-2" style={{ alignItems: 'start' }}>
          <div className="card" style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
            <div>
              <span className="badge badge-neutral">Question {activeQIndex + 1} of {questions.length} • {currentQ.topic}</span>
              <h2 style={{ margin: '0.75rem 0 0', fontSize: '1.18rem', lineHeight: 1.45 }}>
                <Bot size={18} style={{ verticalAlign: 'text-bottom', marginRight: 6, color: 'var(--primary)' }} />
                {currentQ.question}
              </h2>
            </div>

            <div>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.45rem', flexWrap: 'wrap', gap: '0.5rem' }}>
                <label className="label" style={{ margin: 0 }}>
                  Your Response ({inputMode === 'voice' ? 'Voice Transcript' : 'Text'})
                </label>
                {speechSupported ? (
                  <button
                    type="button"
                    className={`btn ${listening ? 'btn-danger' : 'btn-secondary'}`}
                    onClick={toggleVoiceCapture}
                  >
                    {listening ? <MicOff size={15} /> : <Mic size={15} />}
                    {listening ? 'Stop Voice Recording' : 'Answer by Voice (Mic)'}
                  </button>
                ) : (
                  <span style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>
                    Voice input uses browser SpeechRecognition (Chrome/Edge); text mode active.
                  </span>
                )}
              </div>

              <textarea
                className="textarea"
                rows={7}
                value={answerText}
                onChange={(e) => setAnswerText(e.target.value)}
                placeholder="Type your detailed technical explanation here or click 'Answer by Voice' to dictate..."
                disabled={session.status === 'Completed'}
              />
            </div>

            {session.status !== 'Completed' && (
              <div style={{ display: 'flex', justifyContent: 'space-between', gap: '0.5rem', flexWrap: 'wrap' }}>
                <button
                  type="button"
                  className="btn btn-primary"
                  onClick={handleSubmitAnswer}
                  disabled={submitting || !answerText.trim()}
                >
                  <Send size={15} /> {submitting ? 'Analyzing with AI...' : 'Submit Answer for AI Evaluation'}
                </button>

                <button
                  type="button"
                  className="btn btn-success"
                  onClick={handleComplete}
                  disabled={completing || responses.length === 0}
                >
                  <CheckCircle2 size={15} /> {completing ? 'Finalizing...' : 'Complete AI Interview'}
                </button>
              </div>
            )}
          </div>

          <div className="card" style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
            <h3 className="card-title">AI Evaluation &amp; Criteria Feedback</h3>
            {currentResponse ? (
              <>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', background: 'var(--primary-soft)', padding: '0.9rem', borderRadius: 10 }}>
                  <div>
                    <div className="label">Question Score</div>
                    <div style={{ fontSize: '1.5rem', fontWeight: 800, color: 'var(--primary)' }}>
                      {currentResponse.score}%
                    </div>
                  </div>
                  <span className="badge badge-info">Mode: {currentResponse.input_mode}</span>
                </div>

                <div style={{ display: 'flex', flexDirection: 'column', gap: '0.6rem' }}>
                  {Object.entries(currentResponse.criteria_scores || {}).map(([crit, val]) => (
                    <div key={crit}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.84rem', fontWeight: 600, marginBottom: '0.25rem' }}>
                        <span>{crit}</span>
                        <span>{val}%</span>
                      </div>
                      <div className="progress-track">
                        <div className="progress-fill" style={{ width: `${val}%` }} />
                      </div>
                    </div>
                  ))}
                </div>

                <div className="alert alert-info">{currentResponse.feedback}</div>

                <div className="grid-2">
                  <div>
                    <div className="label" style={{ color: 'var(--success)' }}>Strengths</div>
                    <ul style={{ margin: 0, paddingLeft: '1.1rem', fontSize: '0.84rem' }}>
                      {(currentResponse.strengths || []).map((s, i) => <li key={i}>{s}</li>)}
                    </ul>
                  </div>
                  <div>
                    <div className="label" style={{ color: 'var(--warning)' }}>Improvements</div>
                    <ul style={{ margin: 0, paddingLeft: '1.1rem', fontSize: '0.84rem' }}>
                      {(currentResponse.improvements || []).map((s, i) => <li key={i}>{s}</li>)}
                    </ul>
                  </div>
                </div>
              </>
            ) : (
              <div style={{ color: 'var(--text-muted)', fontSize: '0.9rem' }}>
                Submit your text or voice response for this question to receive instant Gemini LLM feedback across Technical Accuracy, Clarity &amp; Depth, and Relevance to Role.
              </div>
            )}

            {session.status === 'Completed' && session.summary_feedback && (
              <div className="alert alert-success">
                <div>
                  <strong>Preliminary Report Summary:</strong> {session.summary_feedback}
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
