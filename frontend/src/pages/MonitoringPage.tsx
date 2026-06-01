import { useEffect, useState } from 'react';
import { api } from '../services/api';

export default function MonitoringPage() {
  const [stats, setStats] = useState<{
    total_events: number;
    auth_failures_24h: number;
    security_alerts_24h: number;
    recent_events: Array<{ event_type: string; severity: string; created_at: string }>;
  } | null>(null);
  const [error, setError] = useState('');

  useEffect(() => {
    api.getDashboard()
      .then(setStats)
      .catch(err => setError(err instanceof Error ? err.message : 'Access denied - admin only'));
  }, []);

  if (error) return <div className="alert alert-danger">{error}</div>;
  if (!stats) return <p>Loading...</p>;

  return (
    <div>
      <div className="page-header">
        <h2>Security Dashboard</h2>
        <p>Authentication logs, API events, and security alerts</p>
      </div>

      <div className="grid-3" style={{ marginBottom: '2rem' }}>
        <div className="card"><h3>{stats.total_events}</h3><p style={{ color: 'var(--text-secondary)' }}>Total Events</p></div>
        <div className="card"><h3>{stats.auth_failures_24h}</h3><p style={{ color: 'var(--text-secondary)' }}>Auth Failures (24h)</p></div>
        <div className="card"><h3>{stats.security_alerts_24h}</h3><p style={{ color: 'var(--text-secondary)' }}>Alerts (24h)</p></div>
      </div>

      <div className="card">
        <h3>Recent Events</h3>
        <table>
          <thead><tr><th>Event</th><th>Severity</th><th>Time</th></tr></thead>
          <tbody>
            {stats.recent_events.map((e, i) => (
              <tr key={i}>
                <td>{e.event_type}</td>
                <td><span className={`badge badge-${e.severity === 'warning' ? 'training' : 'secure'}`}>{e.severity}</span></td>
                <td>{new Date(e.created_at).toLocaleString()}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
