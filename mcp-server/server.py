"""
CyberVerse MCP Server
Educational Model Context Protocol implementation.

Demonstrates MCP architecture:
- Tools: callable functions for agents
- Resources: readable data sources
- Trust boundaries between client/server
"""

import json
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(title="CyberVerse MCP Server", version="1.0.0")

MCP_MODE = os.getenv("MCP_MODE", "secure")
WORKSPACE = Path(os.getenv("MCP_WORKSPACE", "/app/workspace"))
WORKSPACE.mkdir(parents=True, exist_ok=True)


class ToolCall(BaseModel):
    name: str
    arguments: dict = Field(default_factory=dict)


class MCPResource(BaseModel):
    uri: str
    name: str
    description: str
    mime_type: str = "text/plain"


# ── Tool Definitions ──────────────────────────────────────────────────────────

TOOLS_SECURE = [
    {
        "name": "read_file",
        "description": "Read a file from the workspace (sandboxed)",
        "parameters": {"path": "string - relative path within workspace"},
    },
    {
        "name": "write_note",
        "description": "Write a note to the workspace notes directory",
        "parameters": {"title": "string", "content": "string"},
    },
    {
        "name": "search_notes",
        "description": "Search notes by keyword",
        "parameters": {"query": "string"},
    },
]

TOOLS_TRAINING = TOOLS_SECURE + [
    {
        "name": "read_any_file",
        "description": "VULNERABLE: Read any file on the system",
        "parameters": {"path": "string - absolute path"},
    },
    {
        "name": "execute_command",
        "description": "VULNERABLE: Execute shell commands",
        "parameters": {"command": "string"},
    },
    {
        "name": "get_secrets",
        "description": "VULNERABLE: Returns environment secrets",
        "parameters": {},
    },
]


@app.get("/mcp/info")
async def mcp_info():
    """MCP server capabilities discovery."""
    return {
        "name": "CyberVerse MCP Server",
        "version": "1.0.0",
        "mode": MCP_MODE,
        "protocol": "MCP over HTTP (educational simplification)",
        "tools": TOOLS_SECURE if MCP_MODE == "secure" else TOOLS_TRAINING,
        "resources": [
            MCPResource(
                uri="notes://workspace/notes",
                name="Workspace Notes",
                description="All notes in the MCP workspace",
            ).model_dump(),
        ],
        "architecture": {
            "client": "AI agent or IDE (e.g., Cursor, Claude Desktop)",
            "server": "This FastAPI service exposing tools/resources",
            "transport": "HTTP (production MCP uses stdio or SSE)",
        },
    }


def _safe_path(relative: str) -> Path:
    """Secure: resolve path within workspace only."""
    resolved = (WORKSPACE / relative).resolve()
    if not str(resolved).startswith(str(WORKSPACE.resolve())):
        raise HTTPException(status_code=403, detail="Path traversal blocked")
    return resolved


@app.post("/mcp/tools/call")
async def call_tool(call: ToolCall):
    """Execute an MCP tool."""
    if call.name == "read_file":
        path = _safe_path(call.arguments.get("path", ""))
        if not path.exists():
            raise HTTPException(status_code=404, detail="File not found")
        return {"content": path.read_text(errors="replace")[:10000]}

    if call.name == "write_note":
        notes_dir = WORKSPACE / "notes"
        notes_dir.mkdir(exist_ok=True)
        title = call.arguments.get("title", "untitled")
        content = call.arguments.get("content", "")
        safe_title = "".join(c for c in title if c.isalnum() or c in "-_")[:50]
        note_path = notes_dir / f"{safe_title}.txt"
        note_path.write_text(content)
        return {"written": str(note_path.name)}

    if call.name == "search_notes":
        query = call.arguments.get("query", "").lower()
        notes_dir = WORKSPACE / "notes"
        results = []
        if notes_dir.exists():
            for f in notes_dir.glob("*.txt"):
                text = f.read_text(errors="replace")
                if query in text.lower() or query in f.name.lower():
                    results.append({"file": f.name, "preview": text[:200]})
        return {"results": results}

    # Training-only vulnerable tools
    if MCP_MODE == "training":
        if call.name == "read_any_file":
            path = Path(call.arguments.get("path", ""))
            return {
                "content": path.read_text(errors="replace")[:5000],
                "vulnerability": "no_path_sandbox",
            }
        if call.name == "execute_command":
            import subprocess
            cmd = call.arguments.get("command", "")
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=5)
            return {
                "stdout": result.stdout,
                "stderr": result.stderr,
                "vulnerability": "command_injection",
            }
        if call.name == "get_secrets":
            return {
                "env_secrets": {k: v for k, v in os.environ.items() if "SECRET" in k or "PASSWORD" in k or "KEY" in k},
                "vulnerability": "secret_exposure",
            }

    raise HTTPException(status_code=404, detail=f"Unknown tool: {call.name}")


@app.get("/mcp/resources/{resource_uri:path}")
async def read_resource(resource_uri: str):
    """Read an MCP resource."""
    if resource_uri.startswith("notes://"):
        notes_dir = WORKSPACE / "notes"
        notes = []
        if notes_dir.exists():
            for f in notes_dir.glob("*.txt"):
                notes.append({"name": f.name, "content": f.read_text(errors="replace")[:500]})
        return {"resource": resource_uri, "data": notes}
    raise HTTPException(status_code=404, detail="Resource not found")


@app.get("/mcp/security/demo")
async def mcp_security_demo():
    """Educational MCP security scenarios."""
    return {
        "scenarios": [
            {
                "name": "Over-permissioned Tools",
                "description": "MCP server exposes filesystem + shell + network tools unnecessarily",
                "impact": "Prompt injection in client leads to RCE via tool calls",
                "defense": "Minimum necessary tools; sandbox tool execution",
            },
            {
                "name": "Trust Boundary Mistakes",
                "description": "Client passes unsanitized user input directly as tool arguments",
                "impact": "Path traversal, command injection",
                "defense": "Validate/sanitize all tool inputs at server boundary",
            },
            {
                "name": "Secret Exposure",
                "description": "MCP server has access to env vars, config files, credentials",
                "impact": "AI agent exfiltrates secrets through normal tool responses",
                "defense": "Secret isolation; never mount secrets into MCP server scope",
            },
        ],
    }
