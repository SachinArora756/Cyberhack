import { useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { api } from '../services/api';

export default function FilesPage() {
  const { mode } = useAuth();
  const [result, setResult] = useState<object | null>(null);
  const [error, setError] = useState('');

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setError('');
    try {
      const res = await api.uploadFile(file, mode);
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Upload failed');
    }
  };

  return (
    <div>
      <div className="page-header">
        <h2>File Upload</h2>
        <p>Mode: <span className={`badge badge-${mode}`}>{mode}</span></p>
      </div>

      {mode === 'training' && (
        <div className="alert alert-danger">
          Training mode: Try uploading files with path traversal names like ../../etc/passwd
        </div>
      )}

      {error && <div className="alert alert-danger">{error}</div>}

      <div className="card">
        <h3>Upload File</h3>
        <p style={{ fontSize: '0.875rem', color: 'var(--text-secondary)', marginBottom: '1rem' }}>
          Secure: UUID rename, MIME validation, size limits. Training: user-controlled paths.
        </p>
        <input type="file" onChange={handleUpload} />
      </div>

      {result && (
        <div className="card" style={{ marginTop: '1rem' }}>
          <h3>Upload Result</h3>
          <pre>{JSON.stringify(result, null, 2)}</pre>
        </div>
      )}
    </div>
  );
}
