import { useEffect, useState } from 'react';
import { api } from '../services/api';
import { useAuth } from '../context/AuthContext';

export default function NotesPage() {
  const { mode } = useAuth();
  const [notes, setNotes] = useState<Array<{ id: string; title: string; content: string; is_private: boolean }>>([]);
  const [title, setTitle] = useState('');
  const [content, setContent] = useState('');
  const [error, setError] = useState('');

  const loadNotes = async () => {
    try {
      const data = await api.getNotes(mode);
      setNotes(Array.isArray(data) ? data : []);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load notes');
    }
  };

  useEffect(() => { loadNotes(); }, [mode]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.createNote({ title, content, is_private: true }, mode);
      setTitle('');
      setContent('');
      loadNotes();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create note');
    }
  };

  return (
    <div>
      <div className="page-header">
        <h2>Notes</h2>
        <p>Mode: <span className={`badge badge-${mode}`}>{mode}</span> — {mode === 'training' ? 'Try IDOR by accessing other users\' note IDs' : 'Ownership enforced'}</p>
      </div>

      {error && <div className="alert alert-danger">{error}</div>}

      <form onSubmit={handleCreate} className="card" style={{ marginBottom: '2rem' }}>
        <h3>Create Note</h3>
        <div className="form-group"><label>Title</label><input value={title} onChange={e => setTitle(e.target.value)} required /></div>
        <div className="form-group"><label>Content</label><textarea value={content} onChange={e => setContent(e.target.value)} rows={3} /></div>
        <button type="submit" className="btn-primary">Create</button>
      </form>

      <div className="card">
        <h3>Your Notes</h3>
        {notes.length === 0 ? <p style={{ color: 'var(--text-secondary)' }}>No notes yet.</p> : (
          <table>
            <thead><tr><th>Title</th><th>Content</th><th>Private</th><th>ID</th></tr></thead>
            <tbody>
              {notes.map(n => (
                <tr key={n.id}>
                  <td>{n.title}</td>
                  <td>{n.content.slice(0, 50)}</td>
                  <td>{n.is_private ? 'Yes' : 'No'}</td>
                  <td><code style={{ fontSize: '0.75rem' }}>{n.id.slice(0, 8)}...</code></td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
