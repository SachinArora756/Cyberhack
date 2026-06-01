import { Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

const MODULE_PATHS: Record<string, string> = {
  files: '/files',
  monitoring: '/monitoring',
  graphql: '/graphql',
  rag: '/rag',
  'ai-security': '/ai-security',
  mcp: '/mcp',
  agents: '/agents',
  'agentic-security': '/agentic-security',
};

const MODULES = [
  { id: 'auth', title: 'Authentication', desc: 'Login, MFA, JWT, sessions', level: 'Beginner' },
  { id: 'users', title: 'User Management', desc: 'RBAC, profiles, admin dashboard', level: 'Beginner' },
  { id: 'api', title: 'REST API', desc: 'Secure vs vulnerable API design', level: 'Intermediate' },
  { id: 'graphql', title: 'GraphQL', desc: 'Queries, mutations, authorization', level: 'Intermediate' },
  { id: 'files', title: 'File Upload', desc: 'Path traversal, MIME validation', level: 'Intermediate' },
  { id: 'monitoring', title: 'Logging & Monitoring', desc: 'Audit logs, security dashboard', level: 'Intermediate' },
  { id: 'docker', title: 'Docker Environment', desc: 'Containers, networking, secrets', level: 'Beginner' },
  { id: 'rag', title: 'RAG Chatbot', desc: 'Embeddings, chunking, vector DB', level: 'Advanced' },
  { id: 'ai-security', title: 'AI Security Lab', desc: 'Prompt injection, data exposure', level: 'Advanced' },
  { id: 'mcp', title: 'MCP Environment', desc: 'Tools, resources, trust boundaries', level: 'Advanced' },
  { id: 'agents', title: 'Agent System', desc: 'Planning, memory, orchestration', level: 'Advanced' },
  { id: 'agentic-security', title: 'Agentic Security', desc: 'Memory poisoning, agent spoofing', level: 'Advanced' },
];

export default function Home() {
  const { mode } = useAuth();

  return (
    <div>
      <div className="page-header">
        <h2>Welcome to CyberVerse</h2>
        <p>A local-only platform to learn cybersecurity by building secure and vulnerable systems side by side.</p>
      </div>

      <div className="alert alert-warning">
        <strong>Local Only:</strong> This platform contains intentionally vulnerable code in Training Mode.
        Never expose training endpoints to public networks.
      </div>

      <div className="card" style={{ marginBottom: '2rem' }}>
        <h3 style={{ marginBottom: '0.5rem' }}>Current Mode: <span className={`badge badge-${mode}`}>{mode}</span></h3>
        <p style={{ color: 'var(--text-secondary)', fontSize: '0.875rem' }}>
          Toggle between Secure and Training mode in the sidebar. Secure mode demonstrates defensive implementations.
          Training mode exposes vulnerabilities for hands-on learning.
        </p>
      </div>

      <h3 style={{ marginBottom: '1rem' }}>Learning Modules</h3>
      <div className="grid-3">
        {MODULES.map(m => (
          <Link key={m.id} to={MODULE_PATHS[m.id] ?? `/modules/${m.id}`} className="card" style={{ textDecoration: 'none', color: 'inherit' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.5rem' }}>
              <strong>{m.title}</strong>
              <span style={{ fontSize: '0.75rem', color: 'var(--accent)' }}>{m.level}</span>
            </div>
            <p style={{ fontSize: '0.875rem', color: 'var(--text-secondary)' }}>{m.desc}</p>
          </Link>
        ))}
      </div>
    </div>
  );
}
