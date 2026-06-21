import json
import logging
from typing import Dict, Any, List

from app.core.config import get_settings
from app.schemas.report import ExecutiveCareerReport, ActionPlan
from app.services.llm_service import LLMService, LLMProviderError

logger = logging.getLogger(__name__)

GEMINI_RECOVERABLE_ERRORS = ()
def _is_gemini_failure(exc: Exception) -> bool:
    return False


class ExecutiveReportEngine:
    def __init__(self):
        self.llm = LLMService()

    async def generate_report(
        self,
        candidate_name: str,
        target_role: str,
        analysis_data: Dict[str, Any],
        studio_data: Dict[str, Any],
        interview_data: Dict[str, Any]
    ) -> ExecutiveCareerReport:
        # Try LLM first
        try:
            return await self._generate_with_llm(
                candidate_name, target_role,
                analysis_data, studio_data, interview_data
            )
        except LLMProviderError as e:
            logger.warning("LLM providers failed for report, using local fallback: %s", e)
        except Exception as e:
            logger.error("Unexpected error for report, using local fallback: %s", e, exc_info=True)

        # Local fallback
        logger.info("Running Executive Report in local fallback mode.")
        return self._generate_local_fallback(
            candidate_name, target_role,
            analysis_data, studio_data, interview_data
        )

    async def _generate_with_llm(
        self, candidate_name, target_role,
        analysis_data, studio_data, interview_data
    ) -> ExecutiveCareerReport:
        sim_score = analysis_data.get("similarity_score", 0)
        gap_percent = 100 - sim_score if sim_score else 0
        roadmap_duration = analysis_data.get("roadmap_duration", "12 Weeks")
        interview_readiness = interview_data.get("final_readiness_score", 0)

        prompt = f"""You are an elite Executive Career Coach creating a final, comprehensive Career Report.
Candidate: {candidate_name}
Target Role: {target_role}

You have been provided with the following analytical data:
Analysis Engine Data:
{json.dumps(analysis_data, indent=2)[:2000]}

Resume Studio Data:
{json.dumps(studio_data, indent=2)[:2000]}

Interview Lab Data:
{json.dumps(interview_data, indent=2)[:2000]}

Task:
Your job is to synthesize these findings into a unified 'ExecutiveCareerReport' object.
1. DO NOT invent new skills, weaknesses, or metrics. Extract them carefully from the provided data.
2. Formulate a cohesive 30/60/90 Day Action Plan. This action plan must be derived directly from the provided roadmap and missing skills. It should contain 3-4 bullet points per phase.
3. Map the fields as required by the schema.
    - gap_percentage should be roughly {gap_percent}
    - roadmap_duration should be '{roadmap_duration}'
    - interview_readiness_score should be {interview_readiness}

Return ONLY a valid JSON object matching this EXACT schema:
{{
  "candidate_name": "{candidate_name}",
  "target_role": "{target_role}",
  "current_readiness_score": <int 0-100 from analysis or studio>,
  "interview_readiness_score": <int 0-100>,
  "ats_score": <int 0-100 from studio ats_score_card overall_score>,
  "strengths": ["<string>"],
  "weaknesses": ["<string>"],
  "missing_skills": ["<string>"],
  "missing_keywords": ["<string>"],
  "matched_skills": ["<string>"],
  "gap_percentage": <float>,
  "roadmap_duration": "<string>",
  "key_learning_stages": ["<string>"],
  "recommended_projects": [
    {{"name": "<string>", "difficulty": "<string>", "why_it_matters": "<string>"}}
  ],
  "certification_recommendations": [
    {{"name": "<string>", "provider": "<string>", "importance": "<string>"}}
  ],
  "interview_strong_areas": ["<string>"],
  "interview_weak_areas": ["<string>"],
  "final_readiness_score": <int 0-100>,
  "action_plan": {{
    "day_30": ["<string>"],
    "day_60": ["<string>"],
    "day_90": ["<string>"]
  }}
}}
"""
        data = await self.llm.generate_json(prompt)
        return ExecutiveCareerReport(**data)

    def _generate_local_fallback(
        self, candidate_name, target_role,
        analysis_data, studio_data, interview_data
    ) -> ExecutiveCareerReport:
        """
        Assemble executive report directly from existing analysis outputs
        without requiring Gemini.
        """
        # Analysis data extraction
        sim_score = analysis_data.get("similarity_score", 0)
        gap_percent = round(100 - sim_score, 1) if sim_score else 50.0
        
        # Skill gaps
        skill_gaps = analysis_data.get("skill_gaps", [])
        missing_skills = []
        matched_skills = []
        for g in skill_gaps:
            if isinstance(g, dict):
                missing_skills.append(g.get("skill", "Unknown"))
            elif isinstance(g, str):
                missing_skills.append(g)
        
        matched_raw = analysis_data.get("matched_skills", [])
        for m in matched_raw:
            if isinstance(m, dict):
                matched_skills.append(m.get("skill", "Unknown"))
            elif isinstance(m, str):
                matched_skills.append(m)
        
        # Roadmap extraction
        roadmap = analysis_data.get("learning_roadmap", {})
        weeks = roadmap.get("weeks", [])
        key_stages = [w.get("focus", "Learning stage") for w in weeks[:5]] if weeks else [f"Core {target_role} fundamentals"]
        roadmap_duration = analysis_data.get("roadmap_duration", f"{len(weeks)} Weeks" if weeks else "12 Weeks")

        # Studio data extraction
        studio_readiness = 0
        ats_score = 0
        strengths = []
        weaknesses = []
        missing_keywords = []
        
        if studio_data:
            readiness = studio_data.get("resume_readiness", {})
            studio_readiness = readiness.get("overall_score", 0) if isinstance(readiness, dict) else 0
            ats_card = studio_data.get("ats_score_card", {})
            ats_score = ats_card.get("overall_score", 0) if isinstance(ats_card, dict) else 0
            
            role_audit = studio_data.get("role_audit", {})
            if isinstance(role_audit, dict):
                strengths = role_audit.get("strengths", [])
                weaknesses = role_audit.get("weaknesses", [])
                missing_keywords = role_audit.get("missing_keywords", [])

        # Interview data extraction
        interview_readiness = interview_data.get("final_readiness_score", 0) if interview_data else 0
        i_strong = interview_data.get("strong_areas", []) if interview_data else []
        i_weak = interview_data.get("weak_areas", []) if interview_data else []

        # Compute final readiness
        scores = [s for s in [sim_score, studio_readiness, interview_readiness] if s]
        final_readiness = int(sum(scores) / len(scores)) if scores else 50

        # Build action plan from roadmap stages and missing skills
        day_30 = []
        day_60 = []
        day_90 = []
        
        if missing_skills:
            day_30.append(f"Begin learning: {', '.join(missing_skills[:3])}")
        if key_stages:
            day_30.append(f"Complete: {key_stages[0]}" if key_stages else "Start foundational learning")
        day_30.append(f"Review {target_role} job descriptions and identify patterns")
        
        if len(key_stages) > 1:
            day_60.append(f"Complete: {key_stages[1]}")
        if len(missing_skills) > 3:
            day_60.append(f"Continue learning: {', '.join(missing_skills[3:6])}")
        day_60.append("Build a portfolio project demonstrating key skills")
        day_60.append("Practice technical interview questions")
        
        if len(key_stages) > 2:
            day_90.append(f"Complete: {key_stages[2]}")
        day_90.append("Polish resume with newly acquired skills")
        day_90.append(f"Apply to {target_role} positions")
        day_90.append("Pursue relevant certification if applicable")

        # Build recommended projects
        projects = []
        studio_projects = studio_data.get("project_recommendations", []) if studio_data else []
        for p in studio_projects[:3]:
            if isinstance(p, dict):
                projects.append({
                    "name": p.get("name", "Portfolio Project"),
                    "difficulty": p.get("difficulty", "Intermediate"),
                    "why_it_matters": p.get("why_it_matters", f"Demonstrates {target_role} competency")
                })
        if not projects:
            projects.append({"name": f"{target_role} Capstone Project", "difficulty": "Intermediate", "why_it_matters": "Demonstrates practical skills"})

        # Build certification recommendations
        certs = []
        studio_certs = studio_data.get("certification_recommendations", []) if studio_data else []
        for c in studio_certs[:3]:
            if isinstance(c, dict):
                certs.append({
                    "name": c.get("name", "Industry Certification"),
                    "provider": c.get("provider", "Various"),
                    "importance": c.get("reason", c.get("importance", "Valuable for career growth"))
                })
        if not certs:
            certs.append({"name": f"{target_role} Certification", "provider": "Industry Standard", "importance": "Strengthens candidacy"})

        return ExecutiveCareerReport(
            candidate_name=candidate_name,
            target_role=target_role,
            current_readiness_score=studio_readiness or int(sim_score) or 50,
            interview_readiness_score=interview_readiness,
            ats_score=ats_score or 50,
            strengths=strengths if strengths else ["Resume successfully analyzed"],
            weaknesses=weaknesses if weaknesses else ["Review needed"],
            missing_skills=missing_skills[:8] if missing_skills else ["None identified"],
            missing_keywords=missing_keywords[:8] if missing_keywords else ["None identified"],
            matched_skills=matched_skills[:8] if matched_skills else ["See analysis results"],
            gap_percentage=gap_percent,
            roadmap_duration=roadmap_duration,
            key_learning_stages=key_stages,
            recommended_projects=projects,
            certification_recommendations=certs,
            interview_strong_areas=i_strong if i_strong else ["Interview data pending"],
            interview_weak_areas=i_weak if i_weak else ["Interview data pending"],
            final_readiness_score=final_readiness,
            action_plan=ActionPlan(day_30=day_30, day_60=day_60, day_90=day_90)
        )

    def _parse_json(self, text: str, model_class):
        text = text.strip()
        if text.startswith("```"):
            text = text.split("\n", 1)[1]
            if text.endswith("```"):
                text = text.rsplit("\n", 1)[0]
        try:
            data = json.loads(text)
            return model_class(**data)
        except json.JSONDecodeError as e:
            logger.error("JSON parsing failed: %s\nText:\n%s", e, text)
            raise ValueError("Failed to parse Gemini output as JSON.")
        except Exception as e:
            logger.error("Schema validation failed: %s\nData:\n%s", e, data)
            raise ValueError(f"Output did not match {model_class.__name__} schema.")
