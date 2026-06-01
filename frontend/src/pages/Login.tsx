import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

export default function Login() {
  const { login, loading, mode } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState('user@cyberverse.local');
  const [password, setPassword] = useState('User123!');
  const [mfaCode, setMfaCode] = useState('');
  const [error, setError] = useState('');

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    try {
      await login(email, password, mfaCode || undefined);
      navigate('/dashboard');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Login failed');
    }
  };

  return (
    <div style={{ maxWidth: 400, margin: '2rem auto' }}>
      <div className="page-header">
        <h2>Login</h2>
        <p>Mode: <span className={`badge badge-${mode}`}>{mode}</span></p>
      </div>

      {error && <div className="alert alert-danger">{error}</div>}

      <form onSubmit={handleSubmit} className="card">
        <div className="form-group">
          <label>Email</label>
          <input type="email" value={email} onChange={e => setEmail(e.target.value)} required />
        </div>
        <div className="form-group">
          <label>Password</label>
          <input type="password" value={password} onChange={e => setPassword(e.target.value)} required />
        </div>
        <div className="form-group">
          <label>MFA Code (if enabled)</label>
          <input type="text" value={mfaCode} onChange={e => setMfaCode(e.target.value)} maxLength={6} placeholder="000000" />
        </div>
        <button type="submit" className="btn-primary" style={{ width: '100%' }} disabled={loading}>
          {loading ? 'Logging in...' : 'Login'}
        </button>
      </form>

      <p style={{ textAlign: 'center', marginTop: '1rem', fontSize: '0.875rem', color: 'var(--text-secondary)' }}>
        Demo: user@cyberverse.local / User123! or admin@cyberverse.local / Admin123!
        <br /><Link to="/signup">Create account</Link>
      </p>
    </div>
  );
}
