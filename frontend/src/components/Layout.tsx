import { Outlet, NavLink } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import './Layout.css';

const MODULES = [
  { id: 'auth', label: 'Authentication', path: '/modules/auth' },
  { id: 'users', label: 'User Management', path: '/modules/users' },
  { id: 'api', label: 'REST API', path: '/modules/api' },
  { id: 'graphql', label: 'GraphQL', path: '/graphql' },
  { id: 'files', label: 'File Upload', path: '/files' },
  { id: 'monitoring', label: 'Monitoring', path: '/monitoring' },
  { id: 'docker', label: 'Docker', path: '/modules/docker' },
  { id: 'rag', label: 'RAG Chatbot', path: '/rag' },
  { id: 'ai-security', label: 'AI Security Lab', path: '/ai-security' },
  { id: 'mcp', label: 'MCP Environment', path: '/mcp' },
  { id: 'agents', label: 'Agent System', path: '/agents' },
  { id: 'agentic-security', label: 'Agentic Security', path: '/agentic-security' },
];

export default function Layout() {
  const { user, mode, setMode, logout, isAuthenticated } = useAuth();

  return (
    <div className="layout">
      <aside className="sidebar">
        <div className="sidebar-header">
          <h1>CyberVerse</h1>
          <p className="tagline">Learn Security by Building</p>
        </div>

        <div className="mode-toggle">
          <label>Environment Mode</label>
          <div className="toggle-buttons">
            <button
              className={mode === 'secure' ? 'active secure' : ''}
              onClick={() => setMode('secure')}
            >
              Secure
            </button>
            <button
              className={mode === 'training' ? 'active training' : ''}
              onClick={() => setMode('training')}
            >
              Training
            </button>
          </div>
          {mode === 'training' && (
            <div className="alert alert-danger" style={{ marginTop: '0.5rem', fontSize: '0.75rem', padding: '0.5rem' }}>
              Vulnerable mode — local only
            </div>
          )}
        </div>

        <nav>
          <NavLink to="/" end className={({ isActive }) => isActive ? 'active' : ''}>Home</NavLink>
          {isAuthenticated && (
            <NavLink to="/dashboard" className={({ isActive }) => isActive ? 'active' : ''}>Dashboard</NavLink>
          )}
          <div className="nav-section">Modules</div>
          {MODULES.map(m => (
            <NavLink key={m.id} to={m.path} className={({ isActive }) => isActive ? 'active' : ''}>
              {m.label}
            </NavLink>
          ))}
        </nav>

        <div className="sidebar-footer">
          {isAuthenticated ? (
            <>
              <span className="user-info">{user?.username} ({user?.role})</span>
              <button className="btn-secondary" onClick={logout}>Logout</button>
            </>
          ) : (
            <NavLink to="/login" className="btn-primary" style={{ display: 'block', textAlign: 'center' }}>
              Login
            </NavLink>
          )}
        </div>
      </aside>

      <main className="content">
        <Outlet />
      </main>
    </div>
  );
}
