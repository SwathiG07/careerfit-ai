import logging
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.repositories.resume_repository import ResumeRepository
from app.schemas.interview import (
    InterviewSetupRequest,
    InterviewSetupResponse,
    InterviewEvaluateRequest,
    AnswerEvaluation,
    InterviewReportRequest,
    InterviewReportResponse
)
from app.services.interview_engine import InterviewEngine
from app.services.retrieval_engine import RoleRetrievalEngine

logger = logging.getLogger(__name__)
router = APIRouter()

_role_retrieval_engine: RoleRetrievalEngine | None = None
_interview_engine: InterviewEngine | None = None

def get_role_retrieval_engine() -> RoleRetrievalEngine:
    global _role_retrieval_engine
    if _role_retrieval_engine is None:
        _role_retrieval_engine = RoleRetrievalEngine()
    return _role_retrieval_engine

def get_interview_engine() -> InterviewEngine:
    global _interview_engine
    if _interview_engine is None:
        _interview_engine = InterviewEngine(get_role_retrieval_engine())
    return _interview_engine

@router.post(
    "/setup",
    response_model=InterviewSetupResponse,
    summary="Initialize an interview session",
)
async def setup_interview(
    request: InterviewSetupRequest,
    db: AsyncSession = Depends(get_db),
):
    resume_repo = ResumeRepository(db)
    resume = await resume_repo.get_by_id(request.resume_id)
    if not resume or not resume.parsed_data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume not found or not parsed."
        )
        
    engine = get_interview_engine()
    try:
        result = await engine.generate_interview_setup(
            parsed_resume=resume.parsed_data,
            target_role=request.target_role,
            difficulty=request.difficulty,
            num_questions=request.num_questions,
            gap_analysis=request.gap_analysis,
            studio_analysis=request.studio_analysis
        )
        return result
    except Exception as e:
        logger.error("Interview setup failed: %s", e)
        raise HTTPException(status_code=500, detail=str(e))

@router.post(
    "/evaluate",
    response_model=AnswerEvaluation,
    summary="Evaluate an interview answer",
)
async def evaluate_answer(
    request: InterviewEvaluateRequest
):
    engine = get_interview_engine()
    try:
        result = await engine.evaluate_answer(
            question=request.question,
            candidate_answer=request.candidate_answer,
            expected_concepts=request.expected_concepts,
            difficulty=request.difficulty
        )
        return result
    except Exception as e:
        logger.error("Answer evaluation failed: %s", e)
        raise HTTPException(status_code=500, detail=str(e))

@router.post(
    "/report",
    response_model=InterviewReportResponse,
    summary="Generate final interview report",
)
async def generate_report(
    request: InterviewReportRequest
):
    engine = get_interview_engine()
    try:
        result = await engine.generate_final_report(
            target_role=request.target_role,
            difficulty=request.difficulty,
            transcript=request.transcript,
            overall_readiness=request.overall_readiness
        )
        return result
    except Exception as e:
        logger.error("Report generation failed: %s", e)
        raise HTTPException(status_code=500, detail=str(e))
