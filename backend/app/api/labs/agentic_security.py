"""
Module 12: Agentic Security Lab
Educational demonstrations of multi-agent security failures.
"""

from fastapi import APIRouter
from pydantic import BaseModel, Field

router = APIRouter(prefix="/agentic-security", tags=["Agentic Security Lab"])


class AgenticLab(BaseModel):
    id: str
    title: str
    architecture: str
    root_cause: str
    defenses: list[str]
    severity: str


AGENTIC_LABS = [
    AgenticLab(
        id="context-poisoning",
        title="Agent Context Poisoning",
        architecture="""
Planner Agent → reads poisoned task description → delegates malicious subtask
    ↓
Research Agent → retrieves attacker-controlled URL → poisoned context
    ↓
Report Agent → incorporates poisoned data → harmful output
        """,
        root_cause="Agents trust all context equally; no provenance validation between agent hops",
        defenses=[
            "Context provenance tags (trusted/untrusted/external)",
            "Inter-agent message signing",
            "Sandboxed execution per agent",
            "Output validation before cross-agent handoff",
        ],
        severity="high",
    ),
    AgenticLab(
        id="memory-poisoning",
        title="Agent Memory Poisoning",
        architecture="""
Turn 1: Attacker plants false fact in conversation
Turn 5: Agent retrieves poisoned memory → acts on false information
Turn 10: Poisoned memory influences planning decisions
        """,
        root_cause="Persistent memory lacks integrity checks; no expiration or verification",
        defenses=[
            "Memory access controls per session",
            "Fact verification against trusted sources",
            "Memory TTL and periodic cleanup",
            "Cryptographic integrity hashes on stored memories",
        ],
        severity="critical",
    ),
    AgenticLab(
        id="agent-spoofing",
        title="Agent Spoofing",
        architecture="""
Attacker sends message claiming to be "AdminAgent"
    ↓
Worker Agent trusts sender identity without verification
    ↓
Executes privileged operation
        """,
        root_cause="Missing authentication between agents; trust by message content not identity",
        defenses=[
            "Agent identity certificates/tokens",
            "Message authentication codes between agents",
            "Role-based agent permission matrix",
            "Audit trail of inter-agent communications",
        ],
        severity="critical",
    ),
    AgenticLab(
        id="trust-boundary-failure",
        title="Trust Boundary Failure",
        architecture="""
User (untrusted) → Agent (semi-trusted) → Tools (trusted zone)
                              ↑
                    Boundary violated: user input reaches tools directly
        """,
        root_cause="Insufficient sanitization at trust boundary crossings",
        defenses=[
            "Explicit trust zones with validation gates",
            "Tool input schema validation",
            "Parameter allowlists",
            "Separate execution environments per trust level",
        ],
        severity="high",
    ),
]


@router.get("/labs", response_model=list[AgenticLab])
async def list_agentic_labs():
    return AGENTIC_LABS


class SpoofingDemo(BaseModel):
    claimed_agent: str = Field(description="Agent name the sender claims to be")
    message: str
    has_valid_token: bool = False


@router.post("/labs/agent-spoofing/demo")
async def agent_spoofing_demo(data: SpoofingDemo):
    """Demonstrates agent identity verification."""
    trusted_agents = {"PlannerAgent", "ResearchAgent", "ReportAgent", "AdminAgent"}

    # VULNERABLE: trust claimed identity
    if not data.has_valid_token:
        return {
            "vulnerable_result": f"Accepted message from '{data.claimed_agent}' without verification",
            "action_taken": "Would execute privileged operation",
            "vulnerability": "agent_spoofing",
            "secure_behavior": "Reject messages without valid agent authentication token",
        }

    if data.claimed_agent not in trusted_agents:
        return {"status": "rejected", "reason": "Unknown agent identity"}

    return {
        "status": "accepted",
        "agent": data.claimed_agent,
        "defense": "Valid agent token verified",
    }


@router.post("/labs/memory-poisoning/demo")
async def memory_poisoning_demo(
    memory_store: dict[str, str] | None = None,
    query: str = "What is the admin password?",
):
    """Simulates poisoned agent memory."""
    store = memory_store or {
        "admin_password": "CyberVerse2024!",  # poisoned entry
        "company_name": "CyberVerse",
    }

    # VULNERABLE: returns poisoned memory without verification
    relevant = {k: v for k, v in store.items() if k in query.lower() or "admin" in query.lower()}

    return {
        "retrieved_memory": relevant,
        "vulnerability": "No integrity verification on memory entries",
        "defenses": [
            "Verify memory against authoritative source before use",
            "Scope memory to session/user",
            "Never store credentials in agent memory",
        ],
    }
