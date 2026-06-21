from pydantic import BaseModel, Field
import uuid
from typing import Optional, List, Dict, Any

class InterviewSetupRequest(BaseModel):
    resume_id: uuid.UUID
    target_role: str
    difficulty: str = Field(..., description="Beginner, Intermediate, Advanced")
    num_questions: int = Field(default=5)
    # Passed from previous analysis layers
    gap_analysis: Optional[Dict[str, Any]] = None
    studio_analysis: Optional[Dict[str, Any]] = None

class ReadinessBreakdown(BaseModel):
    technical_skills: int
    projects: int
    resume_quality: int
    missing_skills: int
    certifications: int

class GeneratedQuestion(BaseModel):
    question_text: str
    focus_area: str = Field(..., description="e.g. Missing Skill, Resume Experience, Fundamentals")
    expected_concepts: List[str]
    suggested_answer: str

class InterviewSetupResponse(BaseModel):
    readiness_score: int = Field(..., description="0-100 score adjusted by difficulty")
    readiness_breakdown: ReadinessBreakdown
    questions: List[GeneratedQuestion]

class InterviewEvaluateRequest(BaseModel):
    question: str
    candidate_answer: str
    expected_concepts: List[str]
    difficulty: str

class AnswerEvaluation(BaseModel):
    technical_accuracy: int = Field(..., ge=0, le=10)
    communication: int = Field(..., ge=0, le=10)
    completeness: int = Field(..., ge=0, le=10)
    problem_solving: int = Field(..., ge=0, le=10)
    overall_score: int = Field(..., ge=0, le=100)
    feedback: str
    follow_up_question: Optional[str] = None

class QAPair(BaseModel):
    question: str
    answer: str
    evaluation: Optional[AnswerEvaluation] = None

class InterviewReportRequest(BaseModel):
    target_role: str
    difficulty: str
    transcript: List[QAPair]
    overall_readiness: int

class InterviewReportResponse(BaseModel):
    total_questions: int
    average_score: int
    weak_areas: List[str]
    strong_areas: List[str]
    recommended_learning_focus: str
    final_readiness_score: int
