from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from pydantic import BaseModel, Field

from middleware.auth_middleware import get_current_user
from rag import answer_with_rag, delete_document, index_document, list_documents

router = APIRouter(prefix="/api/rag", tags=["rag"])


class RagDocumentRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=160)
    content: str = Field(..., min_length=10, max_length=100000)
    symbol: Optional[str] = Field(default=None, max_length=16)


class RagAskRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=1000)
    symbol: Optional[str] = Field(default=None, max_length=16)


@router.get("/documents")
def get_rag_documents(current_user: dict = Depends(get_current_user)) -> dict:
    return {"documents": list_documents(current_user["id"])}


@router.post("/documents")
def create_rag_document(
    payload: RagDocumentRequest,
    current_user: dict = Depends(get_current_user),
) -> dict:
    doc = index_document(
        user_id=current_user["id"],
        title=payload.title.strip(),
        content=payload.content.strip(),
        doc_type="note",
        symbol=payload.symbol.strip() if payload.symbol else None,
    )
    return {"document": doc}


@router.post("/upload")
async def upload_rag_file(
    file: UploadFile = File(...),
    symbol: Optional[str] = Form(default=None),
    current_user: dict = Depends(get_current_user),
) -> dict:
    raw = await file.read()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only UTF-8 text files (.txt, .md, .csv, .json) are supported",
        ) from exc

    if len(text.strip()) < 10:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty or too short",
        )

    doc = index_document(
        user_id=current_user["id"],
        title=file.filename or "Uploaded Note",
        content=text.strip(),
        doc_type="upload",
        symbol=symbol.strip() if symbol else None,
    )
    return {"document": doc}


@router.delete("/documents/{doc_id}")
def remove_rag_document(
    doc_id: int,
    current_user: dict = Depends(get_current_user),
) -> dict:
    if not delete_document(current_user["id"], doc_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    return {"deleted": True}


@router.post("/ask")
def ask_rag(
    payload: RagAskRequest,
    current_user: dict = Depends(get_current_user),
) -> dict:
    try:
        return answer_with_rag(
            user_id=current_user["id"],
            question=payload.question.strip(),
            symbol=payload.symbol.strip() if payload.symbol else None,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
