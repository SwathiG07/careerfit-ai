from pydantic import BaseModel, Field
import uuid

class StudioAnalyzeRequest(BaseModel):
    resume_id: uuid.UUID
    target_role: str

class ATSSectionScore(BaseModel):
    score: int = Field(..., ge=0, le=100)
    explanation: str

class ATSScoreCard(BaseModel):
    overall_score: int = Field(..., ge=0, le=100)
    summary: ATSSectionScore
    skills: ATSSectionScore
    projects: ATSSectionScore
    experience: ATSSectionScore
    certifications: ATSSectionScore
    education: ATSSectionScore
    explainability_block: str = Field(..., description="A detailed explanation of why the user received this overall ATS score and what is pulling it down.")

class RoleAudit(BaseModel):
    strengths: list[str]
    weaknesses: list[str]
    missing_keywords: list[str]
    missing_skills: list[str]
    missing_certifications: list[str]

class KeywordGap(BaseModel):
    keyword: str
    importance: str = Field(..., description="High, Medium, or Low")
    estimated_learning_time: str = Field(..., description="e.g. 1-2 weeks, 1 month")
    why_it_matters: str = Field(..., description="Brief explanation of why this skill is important for the role")

class SectionEvaluation(BaseModel):
    section_name: str
    status: str = Field(..., description="Excellent, Good, Needs Improvement, or Weak")
    explanation: str

class BulletEnhancement(BaseModel):
    before: str
    after: str

class ProjectRecommendation(BaseModel):
    name: str
    why_it_matters: str
    skills_demonstrated: list[str]
    difficulty: str = Field(..., description="Beginner, Intermediate, or Advanced")

class CertRecommendation(BaseModel):
    name: str
    provider: str
    difficulty: str = Field(..., description="Beginner, Intermediate, or Advanced")
    reason: str

class ReadinessBreakdown(BaseModel):
    skills: int = Field(..., ge=0, le=100)
    projects: int = Field(..., ge=0, le=100)
    certifications: int = Field(..., ge=0, le=100)
    keywords: int = Field(..., ge=0, le=100)

class ResumeReadiness(BaseModel):
    overall_score: int = Field(..., ge=0, le=100)
    breakdown: ReadinessBreakdown
    explainability_block: str = Field(..., description="A clear, human-readable explanation of why the user is (or isn't) ready for this role, focusing on the biggest gaps.")

class StudioAnalysisResponse(BaseModel):
    ats_score_card: ATSScoreCard
    role_audit: RoleAudit
    keyword_gaps: list[KeywordGap]
    section_evaluations: list[SectionEvaluation]
    bullet_enhancements: list[BulletEnhancement]
    project_recommendations: list[ProjectRecommendation]
    certification_recommendations: list[CertRecommendation]
    resume_readiness: ResumeReadiness
