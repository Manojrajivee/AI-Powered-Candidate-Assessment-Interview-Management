import { useEffect, useState } from 'react';
import { CheckCircle2, Code2, Play, RotateCcw, Send, XCircle } from 'lucide-react';
import { codingApi } from '../services/api';
import { StatusBadge } from '../components/StatusBadge';

const LANG_LABELS = {
  python: 'Python 3',
  java: 'Java (OpenJDK)',
  c: 'C (GCC)',
  cpp: 'C++ (G++)',
};

export function CodingAssessmentPage() {
  const [problems, setProblems] = useState([]);
  const [selectedIdx, setSelectedIdx] = useState(0);
  const [language, setLanguage] = useState('python');
  const [codeMap, setCodeMap] = useState({});
  const [execResult, setExecResult] = useState(null);
  const [running, setRunning] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadProblems = async () => {
    setLoading(true);
    try {
      const res = await codingApi.getProblems();
      const list = res.problems || [];
      setProblems(list);
      const initialCode = {};
      list.forEach((p) => {
        if (p.latest_submission) {
          initialCode[`${p.id}_${p.latest_submission.language}`] = p.latest_submission.source_code;
        }
        Object.entries(p.starter_code || {}).forEach(([lang, tmpl]) => {
          const key = `${p.id}_${lang}`;
          if (!initialCode[key]) initialCode[key] = tmpl;
        });
      });
      setCodeMap(initialCode);
      if (list[0]?.latest_submission?.language) {
        setLanguage(list[0].latest_submission.language);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadProblems();
  }, []);

  const currentProblem = problems[selectedIdx];
  const codeKey = currentProblem ? `${currentProblem.id}_${language}` : '';
  const currentCode = codeMap[codeKey] || currentProblem?.starter_code?.[language] || '';

  const handleCodeChange = (val) => {
    setCodeMap((prev) => ({ ...prev, [codeKey]: val }));
  };

  const handleResetTemplate = () => {
    if (!currentProblem) return;
    setCodeMap((prev) => ({
      ...prev,
      [codeKey]: currentProblem.starter_code?.[language] || '',
    }));
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Tab') {
      e.preventDefault();
      const start = e.target.selectionStart;
      const end = e.target.selectionEnd;
      const next = currentCode.substring(0, start) + '    ' + currentCode.substring(end);
      handleCodeChange(next);
      requestAnimationFrame(() => {
        e.target.selectionStart = e.target.selectionEnd = start + 4;
      });
    }
  };

  const handleRunSample = async () => {
    if (!currentProblem) return;
    setRunning(true);
    setError('');
    try {
      const res = await codingApi.runSampleTests({
        problem_id: currentProblem.id,
        language,
        source_code: currentCode,
      });
      setExecResult({ ...res, type: 'sample' });
    } catch (err) {
      setError(err.message);
    } finally {
      setRunning(false);
    }
  };

  const handleSubmit = async () => {
    if (!currentProblem) return;
    setSubmitting(true);
    setError('');
    try {
      const res = await codingApi.submitSolution({
        problem_id: currentProblem.id,
        language,
        source_code: currentCode,
      });
      setExecResult({ ...res, type: 'submit' });
      setProblems((prev) =>
        prev.map((p) =>
          p.id === currentProblem.id
            ? { ...p, best_score_percent: Math.max(p.best_score_percent || 0, res.score_percent) }
            : p
        )
      );
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) return <div className="card">Loading Technical Coding Assessment...</div>;
  if (!currentProblem) return <div className="alert alert-error">{error || 'No coding problems available.'}</div>;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.15rem' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.75rem' }}>
        <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
          {problems.map((p, idx) => (
            <button
              key={p.id}
              type="button"
              className={`btn ${idx === selectedIdx ? 'btn-primary' : 'btn-secondary'}`}
              onClick={() => {
                setSelectedIdx(idx);
                setExecResult(null);
              }}
            >
              <Code2 size={15} /> {p.title} ({p.best_score_percent || 0}%)
            </button>
          ))}
        </div>
        <span className="badge badge-info">Execution Engine: Judge0 API</span>
      </div>

      {error && <div className="alert alert-error">{error}</div>}

      <div className="grid-2" style={{ alignItems: 'start' }}>
        <div className="card" style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
          <div className="card-header" style={{ marginBottom: 0 }}>
            <div>
              <h2 className="card-title" style={{ fontSize: '1.25rem' }}>{currentProblem.title}</h2>
              <div style={{ display: 'flex', gap: '0.5rem', marginTop: '0.4rem' }}>
                <StatusBadge status={currentProblem.difficulty} />
                <span className="badge badge-neutral">Marks: {currentProblem.marks}</span>
              </div>
            </div>
          </div>

          <p style={{ margin: 0, lineHeight: 1.6, fontSize: '0.94rem' }}>{currentProblem.description}</p>

          <div style={{ background: 'var(--surface-muted)', borderRadius: 8, padding: '0.85rem' }}>
            <div className="label">Input Format</div>
            <pre style={{ margin: 0, fontSize: '0.82rem', whiteSpace: 'pre-wrap' }}>{currentProblem.input_format}</pre>
          </div>

          <div style={{ background: 'var(--surface-muted)', borderRadius: 8, padding: '0.85rem' }}>
            <div className="label">Output Format</div>
            <pre style={{ margin: 0, fontSize: '0.82rem', whiteSpace: 'pre-wrap' }}>{currentProblem.output_format}</pre>
          </div>

          <div>
            <div className="label">Constraints</div>
            <code style={{ fontSize: '0.84rem', color: '#334155' }}>{currentProblem.constraints_text}</code>
          </div>

          <div>
            <div className="label">Sample Test Cases</div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.65rem' }}>
              {(currentProblem.sample_test_cases || []).map((tc, i) => (
                <div key={i} style={{ border: '1px solid var(--border)', borderRadius: 8, padding: '0.75rem', fontSize: '0.84rem' }}>
                  <div><strong>Sample {i + 1} Input:</strong></div>
                  <pre style={{ margin: '0.25rem 0 0.45rem', background: '#f8fafc', padding: '0.4rem', borderRadius: 6 }}>{tc.input}</pre>
                  <div><strong>Expected Output:</strong> <code>{tc.expected_output}</code></div>
                  {tc.explanation && (
                    <div style={{ color: 'var(--text-muted)', marginTop: '0.25rem' }}>{tc.explanation}</div>
                  )}
                </div>
              ))}
            </div>
          </div>
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
          <div className="card">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.75rem', gap: '0.5rem', flexWrap: 'wrap' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                <label className="label" style={{ margin: 0 }}>Language:</label>
                <select
                  className="select"
                  style={{ width: 'auto', minWidth: 160 }}
                  value={language}
                  onChange={(e) => setLanguage(e.target.value)}
                >
                  {(currentProblem.supported_languages || ['python', 'java', 'c', 'cpp']).map((lang) => (
                    <option key={lang} value={lang}>
                      {LANG_LABELS[lang] || lang.toUpperCase()}
                    </option>
                  ))}
                </select>
              </div>
              <button type="button" className="btn btn-secondary" onClick={handleResetTemplate}>
                <RotateCcw size={14} /> Reset Starter Code
              </button>
            </div>

            <textarea
              className="code-editor"
              value={currentCode}
              onChange={(e) => handleCodeChange(e.target.value)}
              onKeyDown={handleKeyDown}
              spellCheck={false}
            />

            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '0.65rem', marginTop: '0.85rem' }}>
              <button type="button" className="btn btn-secondary" onClick={handleRunSample} disabled={running || submitting}>
                <Play size={15} /> {running ? 'Running...' : 'Run Sample Tests'}
              </button>
              <button type="button" className="btn btn-success" onClick={handleSubmit} disabled={running || submitting}>
                <Send size={15} /> {submitting ? 'Evaluating...' : 'Submit & Evaluate'}
              </button>
            </div>
          </div>

          {execResult && (
            <div className="card">
              <div className="card-header">
                <div>
                  <h3 className="card-title">
                    {execResult.type === 'submit' ? 'Submission Evaluation' : 'Sample Test Output'}
                  </h3>
                  <p className="card-subtitle">
                    Passed {execResult.passed_test_cases} / {execResult.total_test_cases} test cases • Score:{' '}
                    <strong>{execResult.score_percent}%</strong> • Mode: <code>{execResult.execution_mode}</code>
                  </p>
                </div>
                <StatusBadge status={execResult.status || (execResult.passed_test_cases === execResult.total_test_cases ? 'Accepted' : 'Partial')} />
              </div>

              <div style={{ display: 'flex', flexDirection: 'column', gap: '0.6rem' }}>
                {(execResult.results || []).map((r) => (
                  <div
                    key={r.test_case}
                    style={{
                      border: '1px solid var(--border)',
                      borderRadius: 8,
                      padding: '0.7rem',
                      background: r.passed ? '#f0fdf4' : '#fef2f2',
                      fontSize: '0.84rem',
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontWeight: 700 }}>
                      <span style={{ display: 'inline-flex', alignItems: 'center', gap: '0.35rem' }}>
                        {r.passed ? <CheckCircle2 size={15} color="#059669" /> : <XCircle size={15} color="#dc2626" />}
                        Test Case {r.test_case} {r.hidden ? '(Hidden)' : '(Sample)'}
                      </span>
                      <span>{r.status} {r.time ? `• ${r.time}s` : ''}</span>
                    </div>

                    {!r.hidden && (
                      <div style={{ marginTop: '0.4rem', display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.5rem' }}>
                        <div>
                          <strong>Expected:</strong> <code>{r.expected_output}</code>
                        </div>
                        <div>
                          <strong>Actual:</strong> <code>{r.actual_output || '(empty)'}</code>
                        </div>
                      </div>
                    )}

                    {r.stderr && (
                      <pre style={{ marginTop: '0.4rem', color: '#b91c1c', whiteSpace: 'pre-wrap', fontSize: '0.78rem' }}>
                        {r.stderr}
                      </pre>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
