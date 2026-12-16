import { createContext, useContext, useState } from 'react';
import { getStoredToken, getStoredUser } from '../services/api';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => getStoredToken());
  const [user, setUser] = useState(() => getStoredUser());

  const loginSession = (sessionData) => {
    const accessToken = sessionData.access_token;
    const userObj = {
      role: sessionData.role,
      candidate: sessionData.candidate || null,
      invitation: sessionData.invitation || null,
      recruiter: sessionData.recruiter || null,
    };
    localStorage.setItem('mod2_token', accessToken);
    localStorage.setItem('mod2_user', JSON.stringify(userObj));
    setToken(accessToken);
    setUser(userObj);
  };

  const logout = () => {
    localStorage.removeItem('mod2_token');
    localStorage.removeItem('mod2_user');
    setToken(null);
    setUser(null);
  };

  return (
    <AuthContext.Provider
      value={{
        token,
        user,
        isAuthenticated: Boolean(token && user),
        isRecruiter: user?.role === 'recruiter',
        loginSession,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
