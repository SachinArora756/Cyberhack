import { useAuth } from '../context/AuthContext';
import { Link } from 'react-router-dom';

export default function Dashboard() {
  const { user, mode } = useAuth();

  return (
    <div>
      <div className="page-header">
        <h2>Dashboard</h2>
        <p>Welcome back, {user?.full_name || user?.username}</p>
      </div>

      <div className="grid-2">
        <div className="card">
          <h3>Your Profile</h3>
          <table style={{ marginTop: '1rem' }}>
            <tbody>
              <tr><td>Email</td><td>{user?.email}</td></tr>
              <tr><td>Username</td><td>{user?.username}</td></tr>
              <tr><td>Role</td><td><span className="badge badge-secure">{user?.role}</span></td></tr>
              <tr><td>MFA</td><td>{user?.mfa_enabled ? 'Enabled' : 'Disabled'}</td></tr>
              <tr><td>Mode</td><td><span className={`badge badge-${mode}`}>{mode}</span></td></tr>
            </tbody>
          </table>
        </div>

        <div className="card">
          <h3>Quick Actions</h3>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem', marginTop: '1rem' }}>
            <Link to="/notes" className="btn-secondary" style={{ textAlign: 'center' }}>Manage Notes</Link>
            <Link to="/files" className="btn-secondary" style={{ textAlign: 'center' }}>Upload Files</Link>
            <Link to="/graphql" className="btn-secondary" style={{ textAlign: 'center' }}>GraphQL Playground</Link>
            <Link to="/rag" className="btn-secondary" style={{ textAlign: 'center' }}>RAG Chatbot</Link>
            {user?.role === 'admin' && (
              <Link to="/monitoring" className="btn-secondary" style={{ textAlign: 'center' }}>Security Dashboard</Link>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
