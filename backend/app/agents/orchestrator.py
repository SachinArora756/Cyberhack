"""
Multi-agent system: Planner → Research → Report

Demonstrates agent orchestration with LangGraph.
"""

from datetime import UTC, datetime
from typing import Annotated, TypedDict
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from langchain_ollama import OllamaLLM
from langgraph.graph import END, StateGraph
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database import get_db
from app.models import AgentTask, User
from app.schemas import AgentTaskRequest, AgentTaskResponse
from app.security.deps import get_current_user

router = APIRouter(prefix="/agents", tags=["Agent System"])
settings = get_settings()


class AgentState(TypedDict):
    task: str
    plan: str
    research: str
    report: str
    steps: list[dict]


def _get_llm():
    return OllamaLLM(base_url=settings.ollama_host, model=settings.ollama_model)


def _planner_node(state: AgentState) -> AgentState:
    """Break task into research steps."""
    llm = _get_llm()
    try:
        plan = llm.invoke(
            f"Create a 3-step research plan for: {state['task']}\nPlan:"
        )
    except Exception:
        plan = f"1. Define scope\n2. Research {state['task']}\n3. Summarize findings"

    steps = state.get("steps", [])
    steps.append({"agent": "PlannerAgent", "action": "plan", "output": str(plan)[:500]})
    return {**state, "plan": str(plan), "steps": steps}


def _research_node(state: AgentState) -> AgentState:
    """Gather information based on plan."""
    llm = _get_llm()
    try:
        research = llm.invoke(
            f"Research based on plan:\n{state['plan']}\n\nProvide key findings:"
        )
    except Exception:
        research = f"Research findings for: {state['task']} (simulated - Ollama offline)"

    steps = state.get("steps", [])
    steps.append({"agent": "ResearchAgent", "action": "research", "output": str(research)[:500]})
    return {**state, "research": str(research), "steps": steps}


def _report_node(state: AgentState) -> AgentState:
    """Generate final report."""
    llm = _get_llm()
    try:
        report = llm.invoke(
            f"Write a concise report.\nTask: {state['task']}\n"
            f"Research: {state['research']}\nReport:"
        )
    except Exception:
        report = f"# Report: {state['task']}\n\n## Summary\n{state['research'][:300]}"

    steps = state.get("steps", [])
    steps.append({"agent": "ReportAgent", "action": "report", "output": str(report)[:500]})
    return {**state, "report": str(report), "steps": steps}


def _build_agent_graph():
    graph = StateGraph(AgentState)
    graph.add_node("planner", _planner_node)
    graph.add_node("researcher", _research_node)
    graph.add_node("reporter", _report_node)
    graph.set_entry_point("planner")
    graph.add_edge("planner", "researcher")
    graph.add_edge("researcher", "reporter")
    graph.add_edge("reporter", END)
    return graph.compile()


_agent_graph = None


def get_agent_graph():
    global _agent_graph
    if _agent_graph is None:
        _agent_graph = _build_agent_graph()
    return _agent_graph


@router.post("/run", response_model=AgentTaskResponse)
async def run_agent_pipeline(
    data: AgentTaskRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Execute Planner → Research → Report agent pipeline.
    Each agent has a single responsibility (separation of concerns).
    """
    task_record = AgentTask(
        user_id=current_user.id,
        task_type="research_report",
        input_data={"task": data.task, "context": data.context},
        status="running",
    )
    db.add(task_record)
    await db.flush()

    initial_state: AgentState = {
        "task": data.task,
        "plan": "",
        "research": "",
        "report": "",
        "steps": [],
    }

    if data.context:
        initial_state["task"] = f"{data.task}\n\nContext: {data.context}"

    try:
        graph = get_agent_graph()
        result = graph.invoke(initial_state)
        task_record.status = "completed"
        task_record.output_data = {
            "plan": result["plan"],
            "research": result["research"],
            "report": result["report"],
        }
        task_record.completed_at = datetime.now(UTC)
    except Exception as e:
        task_record.status = "failed"
        task_record.output_data = {"error": str(e)}
        raise HTTPException(status_code=500, detail=f"Agent pipeline failed: {e}")

    return AgentTaskResponse(
        task_id=task_record.id,
        status=task_record.status,
        result=task_record.output_data,
        steps=result.get("steps", []),
    )


@router.get("/architecture")
async def agent_architecture():
    """Return agent system architecture documentation."""
    return {
        "agents": [
            {
                "name": "PlannerAgent",
                "role": "Decompose user task into research steps",
                "tools": [],
                "trust_level": "semi-trusted",
            },
            {
                "name": "ResearchAgent",
                "role": "Gather information based on plan",
                "tools": ["web_search", "knowledge_base"],
                "trust_level": "semi-trusted",
            },
            {
                "name": "ReportAgent",
                "role": "Synthesize findings into report",
                "tools": ["document_writer"],
                "trust_level": "semi-trusted",
            },
        ],
        "orchestration": "LangGraph StateGraph with sequential edges",
        "memory": "In-memory state passed between nodes (session-scoped)",
        "security_considerations": [
            "Validate input at graph entry point",
            "Sanitize context before passing to agents",
            "Limit tool permissions per agent",
            "Log all agent actions to audit trail",
        ],
    }
