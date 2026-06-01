import { Link, useParams } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

const MODULE_CONTENT: Record<string, {
  title: string;
  concepts: string[];
  secure: string[];
  vulnerable: string[];
  interview: string[];
  labPath?: string;
}> = {
  auth: {
    title: 'Module 1: Authentication',
    labPath: '/login',
    concepts: [
      'Sessions: Server-side state linked to session ID in cookie',
      'Cookies: HttpOnly, Secure, SameSite flags prevent XSS/CSRF theft',
      'JWT: Stateless tokens with signed claims (sub, exp, role)',
      'OAuth: Delegated authorization via third-party identity provider',
      'RBAC: Role-Based Access Control assigns permissions by role',
    ],
    secure: ['bcrypt password hashing', 'JWT with short expiry + refresh tokens', 'MFA via TOTP', 'Server-side session revocation', 'Password strength validation'],
    vulnerable: ['MD5 password hashing', 'JWT with credentials in payload', 'none algorithm acceptance', 'User enumeration', 'No rate limiting'],
    interview: ['Difference between authentication and authorization?', 'How does bcrypt protect against rainbow tables?', 'Explain JWT structure and common attacks', 'What is session fixation?'],
  },
  users: {
    title: 'Module 2: User Management',
    labPath: '/dashboard',
    concepts: ['Access control: who can access what resources', 'Object ownership: users own their data', 'Privilege escalation: gaining higher permissions than intended'],
    secure: ['RBAC with require_admin dependency', 'Users can only edit own profile', 'Audit logging on role changes', 'Prevent self-demotion'],
    vulnerable: ['IDOR on user profiles', 'Unauthenticated role changes', 'Admin dashboard without auth check'],
    interview: ['Explain horizontal vs vertical privilege escalation', 'What is IDOR and how do you prevent it?', 'Describe RBAC vs ABAC'],
  },
  api: {
    title: 'Module 3: REST API',
    labPath: '/notes',
    concepts: ['REST: Resource-oriented HTTP API design', 'JWT validation on every protected endpoint', 'API authorization: check permissions per resource', 'Rate limiting: prevent brute force and DoS'],
    secure: ['Ownership checks on notes/files', 'Pydantic input validation', 'Admin-only endpoints with RBAC', 'Structured error responses'],
    vulnerable: ['SQL injection in search', 'Mass assignment', 'Missing authentication on DELETE', 'IDOR on note access'],
    interview: ['REST vs GraphQL security tradeoffs?', 'How do you implement rate limiting?', 'What is mass assignment?'],
  },
  graphql: {
    title: 'Module 4: GraphQL',
    concepts: ['Queries: read data with field selection', 'Mutations: modify data', 'Authorization: field-level and object-level checks'],
    secure: ['Auth required for all queries', 'Ownership check on single note', 'User-scoped data only'],
    vulnerable: ['all_notes without auth', 'all_users exposes password hashes', 'IDOR via note_by_id'],
    interview: ['GraphQL-specific attacks (batching, introspection)?', 'How to implement field-level auth in GraphQL?'],
    labPath: '/graphql',
  },
  files: {
    title: 'Module 5: File Upload',
    concepts: ['MIME validation', 'Extension allowlists', 'UUID renaming', 'Storage outside web root'],
    secure: ['Allowlisted types', 'UUID filenames', 'Ownership on download', 'Size limits'],
    vulnerable: ['Path traversal via filename', 'Unrestricted extensions', 'IDOR on download'],
    interview: ['How does path traversal work in uploads?', 'What is MIME sniffing?'],
    labPath: '/files',
  },
  monitoring: {
    title: 'Module 6: Logging & Monitoring',
    concepts: ['Audit trails', 'Severity levels', 'Security dashboards', 'Event correlation'],
    secure: ['Structured audit logging', 'Admin-only dashboard', 'Auth failure tracking'],
    vulnerable: ['N/A — monitoring is secure-only in this platform'],
    interview: ['What should you log vs not log?', 'How do you detect credential stuffing?'],
    labPath: '/monitoring',
  },
  rag: {
    title: 'Module 8: RAG Chatbot',
    concepts: ['Embeddings', 'Chunking', 'Vector retrieval', 'Context window limits'],
    secure: ['User-scoped collections', 'Bounded prompts', 'PDF/TXT only'],
    vulnerable: ['Prompt injection via system_prompt', 'All-user context dump', 'Context poisoning'],
    interview: ['How does RAG change the threat model?', 'Defenses against prompt injection?'],
    labPath: '/rag',
  },
  docker: {
    title: 'Module 7: Docker Environment',
    concepts: [
      'Container networking: internal vs edge networks isolate services',
      'Secrets: never hardcode; use env vars or secret managers',
      'Volumes: persist data; separate upload volumes for training',
    ],
    secure: ['127.0.0.1 port binding only', 'Separate internal network', 'Training mode env gating', 'Read-only app mounts'],
    vulnerable: ['N/A - Docker config is infrastructure, not application'],
    interview: ['Docker security best practices?', 'Difference between bridge and host networking?', 'How to manage secrets in Docker?'],
  },
};

export default function ModulePage() {
  const { moduleId } = useParams<{ moduleId: string }>();
  const { mode } = useAuth();
  const content = MODULE_CONTENT[moduleId || ''];

  if (!content) {
    return <div className="card"><h2>Module not found</h2></div>;
  }

  return (
    <div>
      <div className="page-header">
        <h2>{content.title}</h2>
        <p>Mode: <span className={`badge badge-${mode}`}>{mode}</span></p>
        {content.labPath && (
          <Link to={content.labPath} className="btn-primary" style={{ display: 'inline-block', marginTop: '0.75rem' }}>
            Open interactive lab →
          </Link>
        )}
      </div>

      <div className="grid-2" style={{ marginBottom: '2rem' }}>
        <div className="card">
          <h3>Key Concepts</h3>
          <ul style={{ marginTop: '0.5rem', paddingLeft: '1.25rem', color: 'var(--text-secondary)', fontSize: '0.875rem' }}>
            {content.concepts.map((c, i) => <li key={i} style={{ marginBottom: '0.375rem' }}>{c}</li>)}
          </ul>
        </div>
        <div className="card">
          <h3>Architecture</h3>
          <pre>{`Browser → React Frontend → FastAPI Backend → PostgreSQL
                    ↓
              /api/v1/secure/*  (defensive)
              /api/v1/training/* (vulnerable, gated)`}</pre>
        </div>
      </div>

      <div className="grid-2" style={{ marginBottom: '2rem' }}>
        <div className="card">
          <h3><span className="badge badge-secure">Secure</span> Implementation</h3>
          <ul style={{ marginTop: '0.5rem', paddingLeft: '1.25rem', fontSize: '0.875rem' }}>
            {content.secure.map((s, i) => <li key={i}>{s}</li>)}
          </ul>
        </div>
        <div className="card">
          <h3><span className="badge badge-training">Training</span> Vulnerabilities</h3>
          <ul style={{ marginTop: '0.5rem', paddingLeft: '1.25rem', fontSize: '0.875rem' }}>
            {content.vulnerable.map((v, i) => <li key={i}>{v}</li>)}
          </ul>
        </div>
      </div>

      <div className="card">
        <h3>Interview Questions</h3>
        <ol style={{ marginTop: '0.5rem', paddingLeft: '1.25rem', fontSize: '0.875rem', color: 'var(--text-secondary)' }}>
          {content.interview.map((q, i) => <li key={i} style={{ marginBottom: '0.375rem' }}>{q}</li>)}
        </ol>
      </div>
    </div>
  );
}
