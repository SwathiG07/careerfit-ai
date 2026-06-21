"""
CareerFit AI — Analysis Router

POST /analysis               — Run full analysis pipeline
GET  /analysis/{id}          — Retrieve a specific analysis
GET  /candidates/{id}/analyses — List all analyses for a candidate
"""

import logging
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.schemas.analysis import AnalysisRequest, AnalysisResponse
from app.services.analysis_service import AnalysisService
from app.services.embedding_service import EmbeddingService
from app.services.matching_service import MatchingService
from app.services.enhancement_service import EnhancementService
from app.services.pdf_report_service import PDFReportService
from app.services.retrieval_engine import RoleRetrievalEngine
from app.services.skill_gap_engine import SkillGapEngine
from app.services.grounded_analysis_engine import GroundedAnalysisEngine
from app.services.explainability_engine import ExplainabilityEngine
from app.services.roadmap_engine import RoadmapEngine
from app.services.roadmap_validator import RoadmapValidator
from app.services.resource_engine import ResourceRecommendationEngine
from fastapi.responses import Response

logger = logging.getLogger(__name__)
router = APIRouter()

# ── Service Singletons ────────────────────────────────────────
_embedding_service: EmbeddingService | None = None
_matching_service: MatchingService | None = None
_enhancement_service: EnhancementService | None = None
_pdf_report_service: PDFReportService | None = None

_role_retrieval_engine: RoleRetrievalEngine | None = None
_skill_gap_engine: SkillGapEngine | None = None
_grounded_analysis_engine: GroundedAnalysisEngine | None = None
_explainability_engine: ExplainabilityEngine | None = None
_roadmap_engine: RoadmapEngine | None = None
_roadmap_validator: RoadmapValidator | None = None
_resource_engine: ResourceRecommendationEngine | None = None

def get_embedding_service() -> EmbeddingService:
    global _embedding_service
    if _embedding_service is None:
        _embedding_service = EmbeddingService()
    return _embedding_service


def get_matching_service() -> MatchingService:
    global _matching_service
    if _matching_service is None:
        _matching_service = MatchingService()
    return _matching_service


def get_role_retrieval_engine() -> RoleRetrievalEngine:
    global _role_retrieval_engine
    if _role_retrieval_engine is None:
        _role_retrieval_engine = RoleRetrievalEngine()
    return _role_retrieval_engine

def get_skill_gap_engine() -> SkillGapEngine:
    global _skill_gap_engine
    if _skill_gap_engine is None:
        _skill_gap_engine = SkillGapEngine()
    return _skill_gap_engine

def get_grounded_analysis_engine() -> GroundedAnalysisEngine:
    global _grounded_analysis_engine
    if _grounded_analysis_engine is None:
        _grounded_analysis_engine = GroundedAnalysisEngine()
    return _grounded_analysis_engine

def get_explainability_engine() -> ExplainabilityEngine:
    global _explainability_engine
    if _explainability_engine is None:
        _explainability_engine = ExplainabilityEngine()
    return _explainability_engine

def get_roadmap_engine() -> RoadmapEngine:
    global _roadmap_engine
    if _roadmap_engine is None:
        _roadmap_engine = RoadmapEngine()
    return _roadmap_engine

def get_roadmap_validator() -> RoadmapValidator:
    global _roadmap_validator
    if _roadmap_validator is None:
        _roadmap_validator = RoadmapValidator()
    return _roadmap_validator

def get_resource_engine() -> ResourceRecommendationEngine:
    global _resource_engine
    if _resource_engine is None:
        _resource_engine = ResourceRecommendationEngine()
    return _resource_engine

def get_enhancement_service() -> EnhancementService:
    global _enhancement_service
    if _enhancement_service is None:
        _enhancement_service = EnhancementService()
    return _enhancement_service

def get_pdf_report_service() -> PDFReportService:
    global _pdf_report_service
    if _pdf_report_service is None:
        _pdf_report_service = PDFReportService()
    return _pdf_report_service


def get_analysis_service(db: AsyncSession) -> AnalysisService:
    """Build the AnalysisService with all injected dependencies."""
    return AnalysisService(
        db=db,
        embedding_service=get_embedding_service(),
        matching_service=get_matching_service(),
        role_retrieval_engine=get_role_retrieval_engine(),
        skill_gap_engine=get_skill_gap_engine(),
        grounded_analysis_engine=get_grounded_analysis_engine(),
        explainability_engine=get_explainability_engine(),
        roadmap_engine=get_roadmap_engine(),
        roadmap_validator=get_roadmap_validator(),
        resource_engine=get_resource_engine(),
    )


@router.post(
    "/analysis",
    response_model=AnalysisResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Run Resume Analysis",
)
async def create_analysis(
    request: AnalysisRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Run the full AI analysis pipeline on a resume vs. a job description.

    **Pipeline:**
    1. Fetch resume from DB
    2. Generate job description embedding
    3. Calculate semantic similarity (0–100 score)
    4. Extract matched skills
    5. Detect skill gaps (Gemini AI)
    6. Generate 90-day learning roadmap (Gemini AI)
    7. Persist all results

    **Returns:** Complete analysis with score, gaps, matched skills, and roadmap.
    """
    service = get_analysis_service(db)
    try:
        result = await service.run_analysis(
            resume_id=request.resume_id,
            job_description=request.job_description,
            analysis_mode=request.analysis_mode,
            roadmap_duration=request.roadmap_duration,
        )
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except Exception as e:
        logger.error("Analysis pipeline failed: %s", e, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Analysis failed: {str(e)}",
        )


@router.get(
    "/analysis/{analysis_id}",
    response_model=AnalysisResponse,
    summary="Get Analysis by ID",
)
async def get_analysis(
    analysis_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """
    Retrieve a previously completed analysis by its UUID.
    """
    service = get_analysis_service(db)
    result = await service.get_analysis(analysis_id)
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Analysis {analysis_id} not found.",
        )
    return result


@router.get(
    "/candidates/{candidate_id}/analyses",
    response_model=list[AnalysisResponse],
    summary="Get All Analyses for a Candidate",
)
async def get_candidate_analyses(
    candidate_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """
    Retrieve all analysis history for a specific candidate.

    Returns analyses ordered by creation date (newest first).
    """
    service = get_analysis_service(db)
    results = await service.get_candidate_analyses(candidate_id)
    return results

@router.post(
    "/analysis/{analysis_id}/interview-prep",
    response_model=dict,
    summary="Generate Interview Preparation",
)
async def generate_interview_prep(
    analysis_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    service = get_analysis_service(db)
    analysis = await service.get_analysis(analysis_id)
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")
        
    # We need the resume parsed data, which means we need the resume object
    from app.repositories.resume_repository import ResumeRepository
    resume_repo = ResumeRepository(db)
    resume = await resume_repo.get_by_id(analysis.resume_id)
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
        
    enhancement_svc = get_enhancement_service()
    result = await enhancement_svc.generate_interview_prep(
        resume.parsed_data or {}, 
        analysis.job_description
    )
    return result

@router.post(
    "/analysis/{analysis_id}/recruiter-feedback",
    response_model=dict,
    summary="Generate Recruiter Feedback",
)
async def generate_recruiter_feedback(
    analysis_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    service = get_analysis_service(db)
    analysis = await service.get_analysis(analysis_id)
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")
        
    from app.repositories.resume_repository import ResumeRepository
    resume_repo = ResumeRepository(db)
    resume = await resume_repo.get_by_id(analysis.resume_id)
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
        
    enhancement_svc = get_enhancement_service()
    result = await enhancement_svc.generate_recruiter_feedback(
        resume.parsed_data or {}, 
        analysis.job_description
    )
    return result

@router.get(
    "/analysis/{analysis_id}/download",
    summary="Download Analysis PDF Report",
)
async def download_analysis_report(
    analysis_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    service = get_analysis_service(db)
    analysis = await service.get_analysis(analysis_id)
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")

    candidate_name = "Candidate"
    from app.repositories.candidate_repository import CandidateRepository
    candidate_repo = CandidateRepository(db)
    candidate = await candidate_repo.get_by_id(analysis.candidate_id)
    if candidate:
        candidate_name = candidate.full_name

    pdf_service = get_pdf_report_service()
    
    analysis_data = {
        "similarity_score": analysis.similarity_score,
        "skill_gaps": analysis.skill_gaps,
        "learning_roadmap": analysis.learning_roadmap
    }
    
    pdf_bytes = pdf_service.generate_report(analysis_data, candidate_name)
    
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=report_{analysis_id}.pdf"}
    )
