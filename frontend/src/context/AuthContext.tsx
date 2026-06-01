import { createContext, useContext, useState, useCallback, ReactNode } from 'react';
import { api, AppMode, setToken, clearToken, getToken } from '../services/api';

interface User {
  id: string;
  email: string;
  username: string;
  role: string;
  mfa_enabled: boolean;
  full_name: string | null;
}

interface AuthContextType {
  user: User | null;
  mode: AppMode;
  setMode: (mode: AppMode) => void;
  login: (email: string, password: string, mfaCode?: string) => Promise<void>;
  signup: (data: { email: string; username: string; password: string; full_name?: string }) => Promise<void>;
  logout: () => Promise<void>;
  loading: boolean;
  isAuthenticated: boolean;
}

const AuthContext = createContext<AuthContextType | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [mode, setMode] = useState<AppMode>('secure');
  const [loading, setLoading] = useState(false);

  const login = useCallback(async (email: string, password: string, mfaCode?: string) => {
    setLoading(true);
    try {
      const res = await api.login({ email, password, mfa_code: mfaCode }, mode);
      setToken(res.access_token);
      const me = await api.getMe(mode);
      setUser(me);
    } finally {
      setLoading(false);
    }
  }, [mode]);

  const signup = useCallback(async (data: { email: string; username: string; password: string; full_name?: string }) => {
    setLoading(true);
    try {
      await api.signup(data, mode);
      await login(data.email, data.password);
    } finally {
      setLoading(false);
    }
  }, [mode, login]);

  const logout = useCallback(async () => {
    try {
      if (getToken()) await api.logout(mode);
    } finally {
      clearToken();
      setUser(null);
    }
  }, [mode]);

  return (
    <AuthContext.Provider value={{
      user, mode, setMode, login, signup, logout, loading,
      isAuthenticated: !!user,
    }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within AuthProvider');
  return ctx;
}
