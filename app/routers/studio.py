import logging
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.repositories.resume_repository import ResumeRepository
from app.schemas.studio import StudioAnalyzeRequest, StudioAnalysisResponse
from app.services.resume_studio_engine import ResumeStudioEngine
from app.services.retrieval_engine import RoleRetrievalEngine

logger = logging.getLogger(__name__)
router = APIRouter()

_role_retrieval_engine: RoleRetrievalEngine | None = None
_resume_studio_engine: ResumeStudioEngine | None = None

def get_role_retrieval_engine() -> RoleRetrievalEngine:
    global _role_retrieval_engine
    if _role_retrieval_engine is None:
        _role_retrieval_engine = RoleRetrievalEngine()
    return _role_retrieval_engine

def get_resume_studio_engine() -> ResumeStudioEngine:
    global _resume_studio_engine
    if _resume_studio_engine is None:
        _resume_studio_engine = ResumeStudioEngine(get_role_retrieval_engine())
    return _resume_studio_engine

@router.post(
    "/analyze",
    response_model=StudioAnalysisResponse,
    status_code=status.HTTP_200_OK,
    summary="Run Resume Studio Analysis",
)
async def analyze_resume_studio(
    request: StudioAnalyzeRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Run a comprehensive Resume Studio analysis against a specific target role.
    Automatically falls back to local intelligence if Gemini is unavailable.
    """
    resume_repo = ResumeRepository(db)
    resume = await resume_repo.get_by_id(request.resume_id)
    if not resume:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume not found",
        )
    
    if not resume.parsed_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Resume has no parsed data available.",
        )
        
    engine = get_resume_studio_engine()
    
    try:
        result = await engine.analyze(
            parsed_resume=resume.parsed_data,
            target_role=request.target_role,
        )
        return result
    except Exception as e:
        logger.error("Studio Analysis Failed completely: %s", e, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Resume Studio analysis failed unexpectedly. Please try again.",
        )
