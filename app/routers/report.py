import logging
from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel
from typing import Dict, Any

from app.schemas.report import ReportGenerateRequest, ExecutiveCareerReport
from app.services.executive_report_engine import ExecutiveReportEngine
from app.services.pdf_report_service import PDFReportService

logger = logging.getLogger(__name__)
router = APIRouter()

_executive_engine: ExecutiveReportEngine | None = None
_pdf_service: PDFReportService | None = None

def get_executive_engine() -> ExecutiveReportEngine:
    global _executive_engine
    if _executive_engine is None:
        _executive_engine = ExecutiveReportEngine()
    return _executive_engine

def get_pdf_service() -> PDFReportService:
    global _pdf_service
    if _pdf_service is None:
        _pdf_service = PDFReportService()
    return _pdf_service

@router.post(
    "/generate",
    response_model=ExecutiveCareerReport,
    summary="Generate Executive Career Report data",
)
async def generate_report(request: ReportGenerateRequest):
    engine = get_executive_engine()
    try:
        report = await engine.generate_report(
            candidate_name=request.candidate_name,
            target_role=request.target_role,
            analysis_data=request.analysis_data,
            studio_data=request.studio_data,
            interview_data=request.interview_data
        )
        return report
    except Exception as e:
        logger.error("Failed to generate executive report: %s", e)
        raise HTTPException(status_code=500, detail=str(e))

@router.post(
    "/download",
    summary="Download Executive Career Report PDF",
    responses={
        200: {
            "content": {"application/pdf": {}}
        }
    }
)
async def download_report(report_data: ExecutiveCareerReport):
    pdf_service = get_pdf_service()
    try:
        # Convert Pydantic model to dict
        data_dict = report_data.model_dump()
        pdf_bytes = pdf_service.generate_executive_pdf(data_dict)
        return Response(content=pdf_bytes, media_type="application/pdf")
    except Exception as e:
        logger.error("Failed to generate PDF: %s", e)
        raise HTTPException(status_code=500, detail=str(e))
