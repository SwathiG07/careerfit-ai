"""
CareerFit AI — Resumes Router

POST /resumes/upload — Upload a PDF resume, parse it, generate
an embedding, and create/update the candidate record.
"""

import logging
import uuid

from fastapi import APIRouter, Depends, Form, HTTPException, UploadFile, File, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.security import validate_upload_file
from app.db.session import get_db
from app.repositories.candidate_repository import CandidateRepository
from app.repositories.resume_repository import ResumeRepository
from app.schemas.candidate import CandidateCreate
from app.schemas.resume import ResumeResponse, ResumeUploadResponse
from app.services.embedding_service import EmbeddingService
from app.services.pdf_parser_service import PDFParserService
from app.utils.file_helpers import save_upload_file
from app.services.enhancement_service import EnhancementService

logger = logging.getLogger(__name__)
router = APIRouter()

# ── Service Singletons (initialized once per process) ─────────
_pdf_parser: PDFParserService | None = None
_embedding_service: EmbeddingService | None = None
_enhancement_service: EnhancementService | None = None


def get_pdf_parser() -> PDFParserService:
    global _pdf_parser
    if _pdf_parser is None:
        _pdf_parser = PDFParserService()
    return _pdf_parser


def get_embedding_service() -> EmbeddingService:
    global _embedding_service
    if _embedding_service is None:
        _embedding_service = EmbeddingService()
    return _embedding_service

def get_enhancement_service() -> EnhancementService:
    global _enhancement_service
    if _enhancement_service is None:
        _enhancement_service = EnhancementService()
    return _enhancement_service

@router.post(
    "/resumes/upload",
    response_model=ResumeUploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload and Parse Resume",
)
async def upload_resume(
    file: UploadFile = File(..., description="PDF resume file"),
    full_name: str = Form(..., description="Candidate's full name"),
    email: str = Form(..., description="Candidate's email address"),
    phone: str = Form(None, description="Candidate's phone number (optional)"),
    db: AsyncSession = Depends(get_db),
):
    """
    Upload a PDF resume for a candidate.

    **Process:**
    1. Validate file type and size
    2. Save file to disk
    3. Extract text from PDF (PyPDF2)
    4. Parse structured data (Gemini AI)
    5. Generate 384-dim semantic embedding
    6. Create or update candidate record
    7. Persist resume to database

    **Returns:** Resume ID, candidate info, and parsed data.
    """
    # ── Validate file ─────────────────────────────────────────
    await validate_upload_file(file)

    # ── Save to disk ──────────────────────────────────────────
    file_path = await save_upload_file(file, upload_dir=get_settings().UPLOAD_DIR)
    logger.info("File saved: %s", file_path)

    # ── Parse PDF ─────────────────────────────────────────────
    pdf_parser = get_pdf_parser()
    try:
        raw_text = pdf_parser.extract_text(file_path)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e),
        )

    # ── Structured Parsing ────────────────────────────────────
    try:
        parsed_data = await pdf_parser.parse_structured(raw_text)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e),
        )
    logger.info("Parsed resume for: %s", email)

    # ── Generate Embedding ────────────────────────────────────
    embedding_svc = get_embedding_service()
    embedding = await embedding_svc.generate_embedding(raw_text)

    # ── Create/Get Candidate ──────────────────────────────────
    candidate_repo = CandidateRepository(db)
    candidate_data = CandidateCreate(
        full_name=full_name,
        email=email,
        phone=phone,
    )
    candidate, created = await candidate_repo.get_or_create(candidate_data)
    if created:
        logger.info("New candidate created: %s", email)
    else:
        logger.info("Existing candidate found: %s", email)

    # ── Persist Resume ────────────────────────────────────────
    resume_repo = ResumeRepository(db)
    resume = await resume_repo.create(
        candidate_id=candidate.id,
        file_name=file.filename or "resume.pdf",
        file_path=file_path,
        raw_text=raw_text,
        parsed_data=parsed_data,
        embedding=embedding,
    )

    # ── Build Response ────────────────────────────────────────
    from app.schemas.candidate import CandidateResponse
    candidate_resp = CandidateResponse.model_validate(candidate)

    resume_resp = ResumeResponse(
        id=resume.id,
        candidate_id=resume.candidate_id,
        file_name=resume.file_name,
        raw_text=resume.raw_text[:500] + "..." if len(resume.raw_text) > 500 else resume.raw_text,
        parsed_data=resume.parsed_data,
        uploaded_at=resume.uploaded_at,
        candidate=candidate_resp,
    )

    return ResumeUploadResponse(resume=resume_resp)

@router.post(
    "/resumes/{resume_id}/rewrite",
    response_model=dict,
    summary="Rewrite Resume for a specific role",
)
async def rewrite_resume(
    resume_id: uuid.UUID,
    target_role: str,
    db: AsyncSession = Depends(get_db),
):
    resume_repo = ResumeRepository(db)
    resume = await resume_repo.get_by_id(resume_id)
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
        
    enhancement_svc = get_enhancement_service()
    result = await enhancement_svc.rewrite_resume(resume.parsed_data or {}, target_role)
    return result
