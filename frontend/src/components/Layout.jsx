import { NavLink, useNavigate } from 'react-router-dom';
import {
  Award,
  Bot,
  Briefcase,
  Code2,
  FileCheck2,
  LayoutDashboard,
  LogOut,
  UserCheck,
  Users,
  Video,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export function Layout({ children }) {
  const { user, isRecruiter, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate('/');
  };

  const displayName = isRecruiter
    ? user?.recruiter?.full_name || 'Recruiter'
    : user?.candidate?.full_name || 'Candidate';

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="topbar-inner">
          <div className="brand">
            <span className="brand-badge">MODULE 2</span>
            <span>Candidate Assessment &amp; Interview Portal</span>
          </div>

          <nav className="nav-links">
            {!isRecruiter ? (
              <>
                <NavLink to="/dashboard" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
                  <LayoutDashboard size={16} /> Dashboard
                </NavLink>
                <NavLink to="/assessment/mcq" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
                  <FileCheck2 size={16} /> MCQ Test
                </NavLink>
                <NavLink to="/assessment/coding" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
                  <Code2 size={16} /> Coding
                </NavLink>
                <NavLink to="/assessment/ai-interview" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
                  <Bot size={16} /> AI Interview
                </NavLink>
                <NavLink to="/video-interview" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
                  <Video size={16} /> Video Interview
                </NavLink>
                <NavLink to="/report" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
                  <Award size={16} /> Report
                </NavLink>
                <NavLink to="/profile" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
                  <UserCheck size={16} /> Profile
                </NavLink>
              </>
            ) : (
              <>
                <NavLink to="/recruiter" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
                  <Users size={16} /> Recruiter Integration
                </NavLink>
                <NavLink to="/video-interview" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
                  <Video size={16} /> Video Sessions
                </NavLink>
              </>
            )}
          </nav>

          <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
            <span style={{ fontSize: '0.82rem', color: '#cbd5e1', display: 'inline-flex', alignItems: 'center', gap: '0.35rem' }}>
              <Briefcase size={14} /> {displayName}
            </span>
            <button onClick={handleLogout} className="btn btn-secondary" style={{ padding: '0.38rem 0.7rem', fontSize: '0.8rem' }}>
              <LogOut size={14} /> Logout
            </button>
          </div>
        </div>
      </header>

      <main className="main-container">{children}</main>
    </div>
  );
}
