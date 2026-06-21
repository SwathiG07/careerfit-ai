from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any

class ActionPlan(BaseModel):
    day_30: List[str] = Field(description="List of actionable items for the first 30 days")
    day_60: List[str] = Field(description="List of actionable items for days 31-60")
    day_90: List[str] = Field(description="List of actionable items for days 61-90")

class ExecutiveCareerReport(BaseModel):
    candidate_name: str
    target_role: str
    current_readiness_score: int
    interview_readiness_score: int
    ats_score: int
    
    # Resume Summary
    strengths: List[str]
    weaknesses: List[str]
    missing_skills: List[str]
    missing_keywords: List[str]
    
    # Gap Analysis
    matched_skills: List[str]
    gap_percentage: float
    
    # Roadmap Summary
    roadmap_duration: str
    key_learning_stages: List[str]
    
    # Recommendations
    recommended_projects: List[Dict[str, str]] # e.g. [{"name": "X", "difficulty": "Y", "why_it_matters": "Z"}]
    certification_recommendations: List[Dict[str, str]] # e.g. [{"name": "X", "provider": "Y", "importance": "Z"}]
    
    # Interview Report
    interview_strong_areas: List[str]
    interview_weak_areas: List[str]
    final_readiness_score: int
    
    # Action Plan
    action_plan: ActionPlan

class ReportGenerateRequest(BaseModel):
    candidate_name: str
    target_role: str
    analysis_data: Dict[str, Any]
    studio_data: Dict[str, Any]
    interview_data: Dict[str, Any]
