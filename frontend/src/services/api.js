const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api';

export function getStoredToken() {
  return localStorage.getItem('mod2_token');
}

export function getStoredUser() {
  try {
    const raw = localStorage.getItem('mod2_user');
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export async function apiRequest(path, options = {}) {
  const token = getStoredToken();
  const headers = {
    'Content-Type': 'application/json',
    ...(options.headers || {}),
  };
  if (token && !headers.Authorization) {
    headers.Authorization = `Bearer ${token}`;
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const err = new Error(data.error || `Request failed (${res.status})`);
    err.status = res.status;
    err.data = data;
    throw err;
  }
  return data;
}

export const authApi = {
  getDemoInvitations: () => apiRequest('/auth/demo-invitations'),
  inspectInvite: (token) => apiRequest(`/auth/invite/${encodeURIComponent(token)}`),
  verifyIdentity: (payload) =>
    apiRequest('/auth/verify', { method: 'POST', body: JSON.stringify(payload) }),
  loginCandidate: (payload) =>
    apiRequest('/auth/login', { method: 'POST', body: JSON.stringify(payload) }),
  loginRecruiter: (payload) =>
    apiRequest('/auth/recruiter-login', { method: 'POST', body: JSON.stringify(payload) }),
};

export const candidateApi = {
  getDashboard: () => apiRequest('/candidate/dashboard'),
  getJobDetails: () => apiRequest('/candidate/job-details'),
  getProfile: () => apiRequest('/candidate/profile'),
  updateProfile: (payload) =>
    apiRequest('/candidate/profile', { method: 'PUT', body: JSON.stringify(payload) }),
};

export const mcqApi = {
  getAssessment: () => apiRequest('/assessments/mcq'),
  startAssessment: () => apiRequest('/assessments/mcq/start', { method: 'POST' }),
  saveProgress: (answers) =>
    apiRequest('/assessments/mcq/save', { method: 'POST', body: JSON.stringify({ answers }) }),
  submitAssessment: (answers) =>
    apiRequest('/assessments/mcq/submit', { method: 'POST', body: JSON.stringify({ answers }) }),
};

export const codingApi = {
  getProblems: () => apiRequest('/assessments/coding'),
  runSampleTests: (payload) =>
    apiRequest('/assessments/coding/run', { method: 'POST', body: JSON.stringify(payload) }),
  submitSolution: (payload) =>
    apiRequest('/assessments/coding/submit', { method: 'POST', body: JSON.stringify(payload) }),
};

export const aiInterviewApi = {
  getSession: () => apiRequest('/assessments/ai-interview'),
  submitAnswer: (payload) =>
    apiRequest('/assessments/ai-interview/answer', { method: 'POST', body: JSON.stringify(payload) }),
  completeInterview: () =>
    apiRequest('/assessments/ai-interview/complete', { method: 'POST' }),
};

export const videoInterviewApi = {
  listInterviews: () => apiRequest('/video-interviews'),
  scheduleInterview: (payload) =>
    apiRequest('/video-interviews/schedule', { method: 'POST', body: JSON.stringify(payload) }),
  updateStatus: (id, payload) =>
    apiRequest(`/video-interviews/${id}/status`, { method: 'PATCH', body: JSON.stringify(payload) }),
  getRoom: (roomId) => apiRequest(`/video-interviews/room/${encodeURIComponent(roomId)}`),
  sendSignal: (roomId, payload) =>
    apiRequest(`/video-interviews/room/${encodeURIComponent(roomId)}/signal`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  pollSignals: (roomId, afterId, senderId) =>
    apiRequest(
      `/video-interviews/room/${encodeURIComponent(roomId)}/signals?after_id=${afterId}&sender_id=${encodeURIComponent(senderId)}`
    ),
};

export const reportApi = {
  getPerformanceReport: () => apiRequest('/reports/performance'),
  recalculate: () => apiRequest('/reports/evaluate', { method: 'POST' }),
};

export const integrationApi = {
  listResults: () => apiRequest('/integration/results'),
  getCandidateDetail: (invitationId) => apiRequest(`/integration/results/${invitationId}`),
  compareCandidates: (ids) =>
    apiRequest(`/integration/compare${ids?.length ? `?ids=${ids.join(',')}` : ''}`),
  updateDecision: (invitationId, payload) =>
    apiRequest(`/integration/decisions/${invitationId}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    }),
  createInvitationFromModule1: (payload) =>
    apiRequest('/integration/invitations', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
};
