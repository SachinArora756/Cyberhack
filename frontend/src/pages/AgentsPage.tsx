import { useState } from 'react';
import { api } from '../services/api';

export default function AgentsPage() {
  const [task, setTask] = useState('Research OWASP Top 10 and summarize key web vulnerabilities');
  const [result, setResult] = useState<{ status: string; result: Record<string, string>; steps: Array<{ agent: string; action: string }> } | null>(null);
  const [loading, setLoading] = useState(false);

  const handleRun = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await api.runAgent(task);
      setResult(res);
    } catch (err) {
      setResult({ status: 'error', result: { error: err instanceof Error ? err.message : 'Failed' }, steps: [] });
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <div className="page-header">
        <h2>Agent System</h2>
        <p>Planner → Research → Report pipeline using LangGraph</p>
      </div>

      <div className="card" style={{ marginBottom: '2rem' }}>
        <h3>Architecture</h3>
        <pre>{`User Task → PlannerAgent (decompose)
              → ResearchAgent (gather info)
              → ReportAgent (synthesize)
              → Final Report`}</pre>
      </div>

      <form onSubmit={handleRun} className="card">
        <div className="form-group">
          <label>Task</label>
          <textarea value={task} onChange={e => setTask(e.target.value)} rows={3} required />
        </div>
        <button type="submit" className="btn-primary" disabled={loading}>
          {loading ? 'Running agents...' : 'Run Agent Pipeline'}
        </button>
      </form>

      {result && (
        <div className="card" style={{ marginTop: '1rem' }}>
          <h3>Result ({result.status})</h3>
          {result.steps?.map((s, i) => (
            <div key={i} style={{ marginBottom: '0.5rem', fontSize: '0.875rem' }}>
              <span className="badge badge-secure">{s.agent}</span> {s.action}
            </div>
          ))}
          <pre style={{ marginTop: '1rem' }}>{JSON.stringify(result.result, null, 2)}</pre>
        </div>
      )}
    </div>
  );
}
