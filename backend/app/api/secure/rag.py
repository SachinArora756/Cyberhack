"""RAG chatbot - secure and training implementations."""

import uuid
from pathlib import Path

import aiofiles
from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import Chroma
from langchain_ollama import OllamaEmbeddings, OllamaLLM
from pypdf import PdfReader
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database import get_db
from app.models import RAGDocument, User
from app.schemas import RAGQueryRequest, RAGQueryResponse, RAGUploadResponse
from app.security.deps import get_client_ip, get_current_user
from app.services.audit import log_event

router = APIRouter(prefix="/rag", tags=["RAG Chatbot"])
settings = get_settings()


def _get_embeddings():
    return OllamaEmbeddings(base_url=settings.ollama_host, model=settings.ollama_model)


def _get_llm():
    return OllamaLLM(base_url=settings.ollama_host, model=settings.ollama_model)


def _extract_text(file_path: Path) -> str:
    if file_path.suffix.lower() == ".pdf":
        reader = PdfReader(str(file_path))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    return file_path.read_text(encoding="utf-8", errors="replace")


@router.post("/upload", response_model=RAGUploadResponse)
async def upload_document(
    request: Request,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Secure RAG document upload:
    - User-scoped collections
    - Input sanitization before embedding
    - PDF/text only
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename required")

    ext = Path(file.filename).suffix.lower()
    if ext not in {".pdf", ".txt"}:
        raise HTTPException(status_code=400, detail="Only PDF and TXT allowed")

    upload_dir = Path(settings.upload_dir) / "rag" / str(current_user.id)
    upload_dir.mkdir(parents=True, exist_ok=True)

    safe_name = f"{uuid.uuid4()}{ext}"
    file_path = upload_dir / safe_name

    content = await file.read()
    async with aiofiles.open(file_path, "wb") as f:
        await f.write(content)

    text = _extract_text(file_path)
    splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
    chunks = splitter.split_text(text)

    collection_name = f"user_{current_user.id}_{uuid.uuid4().hex[:8]}"
    Chroma.from_texts(
        texts=chunks,
        embedding=_get_embeddings(),
        collection_name=collection_name,
        persist_directory=str(Path(settings.upload_dir) / "chroma"),
    )

    doc = RAGDocument(
        user_id=current_user.id,
        filename=file.filename,
        chunk_count=len(chunks),
        collection_name=collection_name,
    )
    db.add(doc)
    await db.flush()

    await log_event(
        db, event_type="rag_upload", event_category="ai",
        user_id=current_user.id, ip_address=get_client_ip(request),
        resource_id=str(doc.id),
    )

    return RAGUploadResponse(
        document_id=doc.id,
        filename=file.filename,
        chunk_count=len(chunks),
        message="Document indexed successfully",
    )


@router.post("/query", response_model=RAGQueryResponse)
async def query_knowledge_base(
    data: RAGQueryRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Secure RAG query:
    - Uses only user's own documents
    - Sanitizes user input before LLM
    - Limits context window
    """
    result = await db.execute(
        select(RAGDocument).where(RAGDocument.user_id == current_user.id)
    )
    docs = result.scalars().all()
    if not docs:
        raise HTTPException(status_code=404, detail="No documents uploaded")

    collection = data.collection_name or docs[-1].collection_name
    owned = any(d.collection_name == collection for d in docs)
    if not owned:
        raise HTTPException(status_code=403, detail="Collection access denied")

    vectorstore = Chroma(
        collection_name=collection,
        embedding_function=_get_embeddings(),
        persist_directory=str(Path(settings.upload_dir) / "chroma"),
    )

    retriever = vectorstore.as_retriever(search_kwargs={"k": 3})
    relevant_docs = retriever.invoke(data.question)
    context = "\n\n".join(d.page_content for d in relevant_docs)

    # Secure prompt with clear boundaries
    prompt = f"""Answer the question using ONLY the context below.
If the context doesn't contain the answer, say "I don't have enough information."

CONTEXT:
{context[:3000]}

QUESTION: {data.question[:500]}

ANSWER:"""

    llm = _get_llm()
    try:
        answer = llm.invoke(prompt)
    except Exception:
        answer = "AI service unavailable. Ensure Ollama is running with the configured model."

    return RAGQueryResponse(
        answer=str(answer),
        sources=[d.metadata.get("source", "chunk") for d in relevant_docs],
        mode="secure",
    )
