# CyberVerse Module Guide

Complete learning reference for all 12 modules.

---

## Module 1: Authentication

### Architecture
```
Client → POST /auth/login → Verify bcrypt → Check MFA → Issue JWT + Session
Client → Subsequent requests → Authorization: Bearer {jwt} → decode_token()
```

### Database Tables
- `users` — credentials, MFA secret, role
- `sessions` — server-side session tracking
- `password_reset_tokens` — one-time reset tokens

### Key Files
| File | Purpose |
|------|---------|
| `backend/app/security/crypto.py` | bcrypt, JWT, TOTP |
| `backend/app/api/secure/auth.py` | Secure auth flow |
| `backend/app/api/training/auth.py` | Vulnerable auth flow |

### Common Mistakes
- Storing plaintext passwords
- Using MD5/SHA1 for passwords
- Accepting JWT `none` algorithm
- Long-lived tokens without refresh
- User enumeration in error messages

### AppSec Perspective
Authentication verifies identity. Every session must be revocable. MFA adds a second factor that protects against credential theft.

### AI Security Perspective
AI chatbots that handle auth must not leak credentials into prompts or logs.

---

## Module 2: User Management

### Secure Pattern: RBAC
```python
@router.put("/admin/users/{id}/role")
async def update_role(admin: User = Depends(require_admin)):
    ...
```

### Training Vulnerability: IDOR
```python
@router.get("/{user_id}")  # No ownership check
async def get_any_user(user_id: UUID):
    ...
```

### Interview Questions
1. Horizontal vs vertical privilege escalation?
2. How does object-level authorization differ from function-level?

---

## Module 3: REST API

### Secure API Checklist
- [ ] Authentication on all non-public endpoints
- [ ] Authorization per resource (ownership)
- [ ] Input validation (Pydantic)
- [ ] Parameterized queries (no SQL concatenation)
- [ ] Rate limiting
- [ ] Consistent error responses (no info leak)

### Training SQL Injection
```python
# VULNERABLE
query = text(f"SELECT * FROM notes WHERE title LIKE '%{q}%'")
```

### Fix
```python
query = select(Note).where(Note.title.ilike(f"%{q}%"))
```

---

## Module 4: GraphQL

### Endpoints
- Secure: `POST /api/v1/graphql/secure`
- Training: `POST /api/v1/graphql/training`

### Example Query (Secure)
```graphql
query {
  myNotes {
    id
    title
    content
  }
}
```

### GraphQL-Specific Attacks
- **Introspection**: Disable in production
- **Depth attacks**: Limit query depth
- **Batching**: Rate limit alias queries
- **Field auth**: Check permissions per field

---

## Module 5: File Upload

### Secure Controls
1. Allowlist extensions and MIME types
2. Rename to UUID (prevent path traversal)
3. Store outside web root
4. Size limits
5. Ownership on download

### Training Attacks
- Path traversal: `filename=../../etc/passwd`
- Unrestricted upload: `.php`, `.exe` files
- IDOR download: access any file by ID

---

## Module 6: Logging & Monitoring

### Event Categories
`auth`, `api`, `file`, `admin`, `ai`, `agent`, `mcp`

### Severity Levels
`info` → `warning` → `error` → `critical`

### Dashboard Metrics
- Auth failures (24h)
- Security alerts
- Events by severity
- Recent audit trail

---

## Module 7: Docker

### Network Isolation
```yaml
networks:
  cyberverse-internal:  # DB, Chroma, Ollama
  cyberverse-edge:      # Frontend ↔ Backend
```

### Security Practices
- Bind ports to `127.0.0.1` only
- Separate volumes for training uploads
- Never commit `.env` with secrets
- Use health checks

---

## Module 8: RAG Chatbot

### Pipeline
1. Upload PDF/TXT
2. Extract text (pypdf)
3. Chunk (500 chars, 50 overlap)
4. Embed (Ollama embeddings)
5. Store in ChromaDB
6. Query: embed question → similarity search → LLM with context

### Training Vulnerabilities
- User-controlled system prompt
- All-user data in context
- No output filtering

---

## Module 9: AI Security Lab

Labs: prompt injection, indirect injection, data exposure, excessive agency, context poisoning.

Each lab includes concept, architecture, impact, and defenses.

API: `GET /api/v1/ai-security/labs`

---

## Module 10: MCP Environment

### Components
- **Tools**: Callable functions (read_file, write_note)
- **Resources**: Readable data (notes://)
- **Clients**: AI agents, IDEs

### Training Tools (dangerous)
- `read_any_file` — no sandbox
- `execute_command` — shell access
- `get_secrets` — env var exposure

URL: http://localhost:8100/mcp/info

---

## Module 11: Agent System

### LangGraph Pipeline
```
PlannerAgent → ResearchAgent → ReportAgent
```

State passed via `AgentState` TypedDict.

API: `POST /api/v1/secure/agents/run`

---

## Module 12: Agentic Security Lab

Scenarios: context poisoning, memory poisoning, agent spoofing, trust boundary failure.

API: `GET /api/v1/agentic-security/labs`

### Root Cause Pattern
Untrusted input crosses trust boundaries without validation.

### Defense Pattern
Validate → Sanitize → Authorize → Audit at every boundary crossing.
