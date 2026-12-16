import { useEffect, useRef, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import {
  Calendar,
  Copy,
  Mic,
  MicOff,
  MonitorUp,
  PhoneOff,
  PlusCircle,
  Send,
  Video,
  VideoOff,
} from 'lucide-react';
import { videoInterviewApi } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { StatusBadge } from '../components/StatusBadge';

export function VideoInterviewPage() {
  const { roomId } = useParams();
  const navigate = useNavigate();
  const { user, isRecruiter } = useAuth();

  const [interviews, setInterviews] = useState([]);
  const [roomInfo, setRoomInfo] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  // Schedule form state
  const [interviewerName, setInterviewerName] = useState('Siddharth Menon (Tech Lead)');
  const [interviewerEmail, setInterviewerEmail] = useState('siddharth@apexcloud.example');
  const [scheduledAt, setScheduledAt] = useState('2026-12-20T15:00');
  const [durationMinutes, setDurationMinutes] = useState(45);
  const [notes, setNotes] = useState('');
  const [scheduling, setScheduling] = useState(false);

  // WebRTC room state
  const [inCall, setInCall] = useState(false);
  const [micOn, setMicOn] = useState(true);
  const [camOn, setCamOn] = useState(true);
  const [mediaNotice, setMediaNotice] = useState('');
  const [chatMessages, setChatMessages] = useState([]);
  const [chatInput, setChatInput] = useState('');
  const [copied, setCopied] = useState(false);

  const localVideoRef = useRef(null);
  const remoteVideoRef = useRef(null);
  const localStreamRef = useRef(null);
  const pcRef = useRef(null);
  const lastSignalIdRef = useRef(0);
  const pollTimerRef = useRef(null);
  const peerIdRef = useRef(`${isRecruiter ? 'recruiter' : 'candidate'}-${Math.random().toString(36).slice(2, 8)}`);

  const loadInterviews = async () => {
    try {
      const res = await videoInterviewApi.listInterviews();
      setInterviews(res.interviews || []);
    } catch (err) {
      setError(err.message);
    }
  };

  useEffect(() => {
    setLoading(true);
    Promise.all([
      loadInterviews(),
      roomId
        ? videoInterviewApi
            .getRoom(roomId)
            .then((r) => setRoomInfo(r.room))
            .catch((e) => setError(e.message))
        : Promise.resolve(),
    ]).finally(() => setLoading(false));

    return () => {
      cleanupCall();
    };
  }, [roomId]);

  const cleanupCall = () => {
    if (pollTimerRef.current) {
      clearInterval(pollTimerRef.current);
      pollTimerRef.current = null;
    }
    if (pcRef.current) {
      pcRef.current.close();
      pcRef.current = null;
    }
    if (localStreamRef.current) {
      localStreamRef.current.getTracks().forEach((t) => t.stop());
      localStreamRef.current = null;
    }
    setInCall(false);
  };

  const handleSchedule = async (e) => {
    e.preventDefault();
    setScheduling(true);
    setError('');
    try {
      await videoInterviewApi.scheduleInterview({
        interviewer_name: interviewerName,
        interviewer_email: interviewerEmail,
        scheduled_at: scheduledAt,
        duration_minutes: Number(durationMinutes),
        notes,
      });
      await loadInterviews();
    } catch (err) {
      setError(err.message);
    } finally {
      setScheduling(false);
    }
  };

  const handleStatusChange = async (id, status) => {
    try {
      await videoInterviewApi.updateStatus(id, { status });
      await loadInterviews();
      if (roomInfo && roomInfo.id === id) {
        setRoomInfo((prev) => ({ ...prev, status }));
      }
    } catch (err) {
      setError(err.message);
    }
  };

  const startWebRtcSession = async () => {
    if (!roomId) return;
    setMediaNotice('');
    setError('');

    const pc = new RTCPeerConnection({
      iceServers: [{ urls: 'stun:stun.l.google.com:19302' }],
    });
    pcRef.current = pc;

    pc.ontrack = (event) => {
      if (remoteVideoRef.current && event.streams[0]) {
        remoteVideoRef.current.srcObject = event.streams[0];
      }
    };

    pc.onicecandidate = (event) => {
      if (event.candidate) {
        videoInterviewApi
          .sendSignal(roomId, {
            sender_id: peerIdRef.current,
            signal_type: 'ice-candidate',
            payload: event.candidate.toJSON(),
          })
          .catch(() => {});
      }
    };

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: true, audio: true });
      localStreamRef.current = stream;
      if (localVideoRef.current) {
        localVideoRef.current.srcObject = stream;
      }
      stream.getTracks().forEach((track) => pc.addTrack(track, stream));
    } catch {
      setMediaNotice(
        'Camera/microphone unavailable or permission denied. Running WebRTC room in signaling/chat mode.'
      );
    }

    setInCall(true);
    await videoInterviewApi.sendSignal(roomId, {
      sender_id: peerIdRef.current,
      signal_type: 'join',
      payload: { name: user?.candidate?.full_name || user?.recruiter?.full_name || 'Participant' },
    });

    // Poll WebRTC signaling messages from backend
    pollTimerRef.current = setInterval(async () => {
      try {
        const res = await videoInterviewApi.pollSignals(roomId, lastSignalIdRef.current, peerIdRef.current);
        const signals = res.signals || [];
        for (const sig of signals) {
          lastSignalIdRef.current = Math.max(lastSignalIdRef.current, sig.id);
          if (sig.signal_type === 'join' && pcRef.current) {
            const offer = await pcRef.current.createOffer();
            await pcRef.current.setLocalDescription(offer);
            await videoInterviewApi.sendSignal(roomId, {
              sender_id: peerIdRef.current,
              signal_type: 'offer',
              payload: offer,
            });
          } else if (sig.signal_type === 'offer' && pcRef.current) {
            await pcRef.current.setRemoteDescription(new RTCSessionDescription(sig.payload));
            const answer = await pcRef.current.createAnswer();
            await pcRef.current.setLocalDescription(answer);
            await videoInterviewApi.sendSignal(roomId, {
              sender_id: peerIdRef.current,
              signal_type: 'answer',
              payload: answer,
            });
          } else if (sig.signal_type === 'answer' && pcRef.current) {
            await pcRef.current.setRemoteDescription(new RTCSessionDescription(sig.payload));
          } else if (sig.signal_type === 'ice-candidate' && pcRef.current && sig.payload) {
            await pcRef.current.addIceCandidate(new RTCIceCandidate(sig.payload)).catch(() => {});
          } else if (sig.signal_type === 'chat') {
            setChatMessages((prev) => [
              ...prev,
              { sender: sig.payload.sender || sig.sender_role, text: sig.payload.text },
            ]);
          }
        }
      } catch {
        // ignore transient polling error
      }
    }, 1500);
  };

  const toggleMic = () => {
    if (!localStreamRef.current) return;
    localStreamRef.current.getAudioTracks().forEach((t) => {
      t.enabled = !micOn;
    });
    setMicOn(!micOn);
  };

  const toggleCam = () => {
    if (!localStreamRef.current) return;
    localStreamRef.current.getVideoTracks().forEach((t) => {
      t.enabled = !camOn;
    });
    setCamOn(!camOn);
  };

  const handleScreenShare = async () => {
    try {
      const displayStream = await navigator.mediaDevices.getDisplayMedia({ video: true });
      const screenTrack = displayStream.getVideoTracks()[0];
      if (localVideoRef.current) localVideoRef.current.srcObject = displayStream;
      if (pcRef.current) {
        const sender = pcRef.current.getSenders().find((s) => s.track && s.track.kind === 'video');
        if (sender) sender.replaceTrack(screenTrack);
      }
      screenTrack.onended = () => {
        if (localVideoRef.current && localStreamRef.current) {
          localVideoRef.current.srcObject = localStreamRef.current;
        }
      };
    } catch {
      setMediaNotice('Screen sharing was cancelled or is unsupported in this browser.');
    }
  };

  const handleEndCall = async () => {
    cleanupCall();
    if (roomInfo?.id) {
      await handleStatusChange(roomInfo.id, 'Completed');
    }
  };

  const handleSendChat = async (e) => {
    e.preventDefault();
    if (!chatInput.trim() || !roomId) return;
    const senderName = user?.candidate?.full_name || user?.recruiter?.full_name || 'You';
    setChatMessages((prev) => [...prev, { sender: senderName, text: chatInput }]);
    const msg = chatInput;
    setChatInput('');
    await videoInterviewApi.sendSignal(roomId, {
      sender_id: peerIdRef.current,
      signal_type: 'chat',
      payload: { sender: senderName, text: msg },
    });
  };

  const copyMeetingLink = (link) => {
    navigator.clipboard?.writeText(link);
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  };

  if (loading) return <div className="card">Loading Video Interview Management...</div>;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
      {error && <div className="alert alert-error">{error}</div>}

      {roomId && roomInfo && (
        <div className="card" style={{ background: '#0f172a', color: '#f8fafc', borderColor: '#1e293b' }}>
          <div className="card-header">
            <div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                <span className="badge badge-primary">WebRTC Video Interview Room</span>
                <StatusBadge status={roomInfo.status} />
              </div>
              <h2 style={{ margin: '0.5rem 0 0.2rem', fontSize: '1.3rem' }}>
                {roomInfo.job_title} — {roomInfo.company_name}
              </h2>
              <div style={{ fontSize: '0.85rem', color: '#cbd5e1' }}>
                Interviewer: {roomInfo.interviewer_name} • Scheduled: {roomInfo.scheduled_at}
              </div>
            </div>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => copyMeetingLink(roomInfo.meeting_link)}
            >
              <Copy size={14} /> {copied ? 'Link Copied!' : 'Copy Meeting Link'}
            </button>
          </div>

          {mediaNotice && (
            <div className="alert alert-warning" style={{ marginBottom: '1rem' }}>
              {mediaNotice}
            </div>
          )}

          <div className="grid-2" style={{ marginBottom: '1rem' }}>
            <div style={{ background: '#1e293b', borderRadius: 12, padding: '0.75rem' }}>
              <div style={{ fontSize: '0.8rem', color: '#94a3b8', marginBottom: '0.4rem' }}>Your Local Video</div>
              <video
                ref={localVideoRef}
                autoPlay
                muted
                playsInline
                style={{ width: '100%', height: 250, objectFit: 'cover', borderRadius: 8, background: '#020617' }}
              />
            </div>

            <div style={{ background: '#1e293b', borderRadius: 12, padding: '0.75rem' }}>
              <div style={{ fontSize: '0.8rem', color: '#94a3b8', marginBottom: '0.4rem' }}>Remote Participant (WebRTC Peer)</div>
              <video
                ref={remoteVideoRef}
                autoPlay
                playsInline
                style={{ width: '100%', height: 250, objectFit: 'cover', borderRadius: 8, background: '#020617' }}
              />
            </div>
          </div>

          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.75rem' }}>
            <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
              {!inCall ? (
                <button type="button" className="btn btn-success" onClick={startWebRtcSession}>
                  <Video size={16} /> Join Video Call (WebRTC)
                </button>
              ) : (
                <>
                  <button type="button" className="btn btn-secondary" onClick={toggleMic}>
                    {micOn ? <Mic size={16} /> : <MicOff size={16} />} {micOn ? 'Mute' : 'Unmute'}
                  </button>
                  <button type="button" className="btn btn-secondary" onClick={toggleCam}>
                    {camOn ? <Video size={16} /> : <VideoOff size={16} />} {camOn ? 'Camera Off' : 'Camera On'}
                  </button>
                  <button type="button" className="btn btn-secondary" onClick={handleScreenShare}>
                    <MonitorUp size={16} /> Share Screen
                  </button>
                  <button type="button" className="btn btn-danger" onClick={handleEndCall}>
                    <PhoneOff size={16} /> End &amp; Complete
                  </button>
                </>
              )}
            </div>

            <button type="button" className="btn btn-secondary" onClick={() => { cleanupCall(); navigate('/video-interview'); }}>
              Back to Schedule
            </button>
          </div>

          {inCall && (
            <div style={{ marginTop: '1rem', background: '#1e293b', borderRadius: 10, padding: '0.85rem' }}>
              <div style={{ fontSize: '0.82rem', fontWeight: 600, marginBottom: '0.5rem' }}>In-Call Room Chat</div>
              <div style={{ maxHeight: 140, overflowY: 'auto', marginBottom: '0.5rem', fontSize: '0.84rem' }}>
                {chatMessages.length === 0 ? (
                  <span style={{ color: '#94a3b8' }}>No messages yet.</span>
                ) : (
                  chatMessages.map((m, i) => (
                    <div key={i} style={{ marginBottom: '0.25rem' }}>
                      <strong>{m.sender}:</strong> {m.text}
                    </div>
                  ))
                )}
              </div>
              <form onSubmit={handleSendChat} style={{ display: 'flex', gap: '0.5rem' }}>
                <input
                  className="input"
                  value={chatInput}
                  onChange={(e) => setChatInput(e.target.value)}
                  placeholder="Send message in interview room..."
                />
                <button type="submit" className="btn btn-primary">
                  <Send size={15} />
                </button>
              </form>
            </div>
          )}
        </div>
      )}

      <div className="grid-2" style={{ alignItems: 'start' }}>
        <div className="card">
          <h2 className="card-title" style={{ display: 'flex', alignItems: 'center', gap: '0.45rem', marginBottom: '0.9rem' }}>
            <PlusCircle size={18} color="#4f46e5" /> Schedule Video Interview Session
          </h2>
          <form onSubmit={handleSchedule} style={{ display: 'flex', flexDirection: 'column', gap: '0.85rem' }}>
            <div>
              <label className="label">Interviewer Name / Panel</label>
              <input
                className="input"
                value={interviewerName}
                onChange={(e) => setInterviewerName(e.target.value)}
                required
              />
            </div>
            <div>
              <label className="label">Interviewer Email</label>
              <input
                className="input"
                type="email"
                value={interviewerEmail}
                onChange={(e) => setInterviewerEmail(e.target.value)}
              />
            </div>
            <div className="grid-2">
              <div>
                <label className="label">Date &amp; Time</label>
                <input
                  className="input"
                  type="datetime-local"
                  value={scheduledAt}
                  onChange={(e) => setScheduledAt(e.target.value)}
                  required
                />
              </div>
              <div>
                <label className="label">Duration (minutes)</label>
                <input
                  className="input"
                  type="number"
                  min="15"
                  max="120"
                  value={durationMinutes}
                  onChange={(e) => setDurationMinutes(e.target.value)}
                />
              </div>
            </div>
            <div>
              <label className="label">Session Notes</label>
              <textarea
                className="textarea"
                rows={2}
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                placeholder="Technical round focus topics..."
              />
            </div>
            <button type="submit" className="btn btn-primary" disabled={scheduling}>
              <Calendar size={16} /> {scheduling ? 'Scheduling...' : 'Schedule & Generate WebRTC Link'}
            </button>
          </form>
        </div>

        <div className="card">
          <h2 className="card-title" style={{ marginBottom: '0.9rem' }}>Scheduled Video Interviews</h2>
          {interviews.length === 0 ? (
            <div className="alert alert-info">No video interviews scheduled yet.</div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.85rem' }}>
              {interviews.map((iv) => (
                <div key={iv.id} style={{ border: '1px solid var(--border)', borderRadius: 10, padding: '0.95rem' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '0.5rem', flexWrap: 'wrap' }}>
                    <div style={{ fontWeight: 700 }}>{iv.interviewer_name}</div>
                    <StatusBadge status={iv.status} />
                  </div>
                  <div style={{ fontSize: '0.84rem', color: 'var(--text-muted)', marginTop: '0.3rem' }}>
                    Date &amp; Time: <strong>{iv.scheduled_at}</strong> ({iv.duration_minutes} mins)
                  </div>
                  <div style={{ fontSize: '0.8rem', marginTop: '0.35rem', wordBreak: 'break-all' }}>
                    Meeting Link: <code>{iv.meeting_link}</code>
                  </div>

                  <div style={{ display: 'flex', gap: '0.5rem', marginTop: '0.75rem', flexWrap: 'wrap' }}>
                    <button
                      type="button"
                      className="btn btn-primary"
                      onClick={() => navigate(`/video-interview/${iv.room_id}`)}
                    >
                      <Video size={14} /> Open WebRTC Room
                    </button>
                    <button
                      type="button"
                      className="btn btn-secondary"
                      onClick={() => copyMeetingLink(iv.meeting_link)}
                    >
                      <Copy size={14} /> Copy Link
                    </button>
                    {iv.status !== 'Completed' && (
                      <button
                        type="button"
                        className="btn btn-secondary"
                        onClick={() => handleStatusChange(iv.id, 'Completed')}
                      >
                        Mark Completed
                      </button>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
