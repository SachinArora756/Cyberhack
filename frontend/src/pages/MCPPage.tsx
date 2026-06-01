import { useEffect, useState } from 'react';

const MCP_URL = import.meta.env.VITE_MCP_URL || 'http://localhost:8100';

export default function MCPPage() {
  const [info, setInfo] = useState<object | null>(null);
  const [security, setSecurity] = useState<object | null>(null);
  const [toolResult, setToolResult] = useState<object | null>(null);

  useEffect(() => {
    fetch(`${MCP_URL}/mcp/info`).then(r => r.json()).then(setInfo).catch(() => setInfo({ error: 'MCP server offline' }));
    fetch(`${MCP_URL}/mcp/security/demo`).then(r => r.json()).then(setSecurity).catch(console.error);
  }, []);

  const callTool = async (name: string, args: object) => {
    const res = await fetch(`${MCP_URL}/mcp/tools/call`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name, arguments: args }),
    });
    setToolResult(await res.json());
  };

  return (
    <div>
      <div className="page-header">
        <h2>MCP Environment</h2>
        <p>Model Context Protocol — tools, resources, and trust boundaries</p>
      </div>

      <div className="grid-2" style={{ marginBottom: '2rem' }}>
        <div className="card">
          <h3>MCP Architecture</h3>
          <pre>{`Client (AI Agent/IDE)
    ↕ JSON-RPC / HTTP
MCP Server (this service)
    ├── Tools (callable functions)
    ├── Resources (readable data)
    └── Prompts (templates)`}</pre>
        </div>
        <div className="card">
          <h3>Server Info</h3>
          <pre>{JSON.stringify(info, null, 2)}</pre>
        </div>
      </div>

      <div className="card" style={{ marginBottom: '2rem' }}>
        <h3>Try Tools</h3>
        <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
          <button className="btn-secondary" onClick={() => callTool('write_note', { title: 'test', content: 'Hello from CyberVerse' })}>Write Note</button>
          <button className="btn-secondary" onClick={() => callTool('search_notes', { query: 'hello' })}>Search Notes</button>
          <button className="btn-secondary" onClick={() => callTool('read_file', { path: 'notes/test.txt' })}>Read File</button>
        </div>
        {toolResult && <pre style={{ marginTop: '1rem' }}>{JSON.stringify(toolResult, null, 2)}</pre>}
      </div>

      {security && (
        <div className="card">
          <h3>Security Scenarios</h3>
          <pre>{JSON.stringify(security, null, 2)}</pre>
        </div>
      )}
    </div>
  );
}
