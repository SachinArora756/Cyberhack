import { useEffect, useState } from 'react';
import { api } from '../services/api';

export default function AgenticSecurityLab() {
  const [labs, setLabs] = useState<Array<{ id: string; title: string; severity: string; root_cause?: string; defenses?: string[] }>>([]);

  useEffect(() => {
    api.getAgenticLabs().then(setLabs).catch(console.error);
  }, []);

  return (
    <div>
      <div className="page-header">
        <h2>Agentic Security Lab</h2>
        <p>Multi-agent system vulnerabilities and trust boundary failures</p>
      </div>

      {labs.map(lab => (
        <div key={lab.id} className="card" style={{ marginBottom: '1rem' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between' }}>
            <h3>{lab.title}</h3>
            <span className={`badge badge-${lab.severity === 'critical' ? 'training' : 'secure'}`}>{lab.severity}</span>
          </div>
          {lab.root_cause && <p style={{ marginTop: '0.5rem', color: 'var(--text-secondary)' }}><strong>Root Cause:</strong> {lab.root_cause}</p>}
          {lab.defenses && (
            <ul style={{ marginTop: '0.5rem', paddingLeft: '1.25rem', fontSize: '0.875rem' }}>
              {lab.defenses.map((d, i) => <li key={i}>{d}</li>)}
            </ul>
          )}
        </div>
      ))}
    </div>
  );
}
