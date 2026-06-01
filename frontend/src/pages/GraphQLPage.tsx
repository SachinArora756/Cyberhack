import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { api } from '../services/api';

const PRESETS = {
  secure: [
    {
      label: 'My notes',
      query: `query {
  myNotes {
    id
    title
    content
    isPrivate
  }
}`,
    },
    {
      label: 'Single note (replace ID)',
      query: `query {
  note(noteId: "REPLACE_WITH_NOTE_ID") {
    id
    title
    content
  }
}`,
    },
    {
      label: 'Create note',
      query: `mutation {
  createNote(title: "GraphQL test note", content: "Created from playground") {
    id
    title
  }
}`,
    },
  ],
  training: [
    {
      label: 'All notes (no auth)',
      query: `query {
  allNotes {
    id
    title
    content
    ownerEmail
  }
}`,
    },
    {
      label: 'All users + password hashes',
      query: `query {
  allUsers {
    email
    username
    role
    hashedPassword
  }
}`,
    },
    {
      label: 'IDOR by note ID',
      query: `query {
  noteById(noteId: "REPLACE_WITH_NOTE_ID") {
    id
    title
    content
    userId
  }
}`,
    },
  ],
};

export default function GraphQLPage() {
  const { mode, isAuthenticated } = useAuth();
  const [query, setQuery] = useState(PRESETS[mode][0].query);
  const [result, setResult] = useState<string>('');
  const [loading, setLoading] = useState(false);

  const loadPreset = (q: string) => setQuery(q);

  const runQuery = async () => {
    setLoading(true);
    setResult('');
    try {
      if (mode === 'secure' && !isAuthenticated) {
        setResult('Error: Log in to run secure GraphQL queries (Bearer token required).');
        return;
      }
      const res = await api.graphql(query, mode);
      setResult(JSON.stringify(res, null, 2));
    } catch (err) {
      setResult(`Error: ${err instanceof Error ? err.message : 'Query failed'}`);
    } finally {
      setLoading(false);
    }
  };

  const presets = PRESETS[mode];

  useEffect(() => {
    setQuery(PRESETS[mode][0].query);
    setResult('');
  }, [mode]);

  return (
    <div>
      <div className="page-header">
        <h2>GraphQL Playground</h2>
        <p>
          Endpoint: <code>/api/v1/graphql/{mode}</code> — Mode:{' '}
          <span className={`badge badge-${mode}`}>{mode}</span>
        </p>
      </div>

      {mode === 'training' && (
        <div className="alert alert-warning" style={{ marginBottom: '1rem' }}>
          Training schema exposes all notes and users without authentication. Use only on localhost.
        </div>
      )}

      {mode === 'secure' && !isAuthenticated && (
        <div className="alert alert-warning" style={{ marginBottom: '1rem' }}>
          <Link to="/login">Log in</Link> so requests include your JWT (required for secure queries).
        </div>
      )}

      <div className="grid-2" style={{ marginBottom: '1rem' }}>
        <div className="card">
          <h3>Example queries</h3>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.5rem', marginTop: '0.75rem' }}>
            {presets.map(p => (
              <button key={p.label} type="button" className="btn-secondary" onClick={() => loadPreset(p.query)}>
                {p.label}
              </button>
            ))}
          </div>
        </div>
        <div className="card">
          <h3>Security focus</h3>
          <ul style={{ fontSize: '0.875rem', color: 'var(--text-secondary)', paddingLeft: '1.25rem', marginTop: '0.5rem' }}>
            {mode === 'secure' ? (
              <>
                <li>Auth required on every field</li>
                <li>Ownership check on single-note access</li>
                <li>Disable introspection in production</li>
              </>
            ) : (
              <>
                <li>Unauthenticated data exposure</li>
                <li>Password hashes in API response</li>
                <li>IDOR via noteById</li>
              </>
            )}
          </ul>
          <Link to="/modules/graphql" style={{ fontSize: '0.875rem', display: 'inline-block', marginTop: '0.75rem' }}>
            Module guide →
          </Link>
        </div>
      </div>

      <div className="card" style={{ marginBottom: '1rem' }}>
        <div className="form-group">
          <label>Query / mutation</label>
          <textarea
            value={query}
            onChange={e => setQuery(e.target.value)}
            rows={14}
            style={{ fontFamily: 'var(--font-mono)', fontSize: '0.8125rem' }}
          />
        </div>
        <button type="button" className="btn-primary" onClick={runQuery} disabled={loading}>
          {loading ? 'Running...' : 'Execute'}
        </button>
      </div>

      {result && (
        <div className="card">
          <h3>Response</h3>
          <pre style={{ whiteSpace: 'pre-wrap', marginTop: '0.75rem', fontSize: '0.8125rem' }}>{result}</pre>
        </div>
      )}
    </div>
  );
}
