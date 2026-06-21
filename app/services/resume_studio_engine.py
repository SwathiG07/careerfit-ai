import json
import logging
from typing import Any, Dict

from app.core.config import get_settings
from app.schemas.studio import StudioAnalysisResponse
from app.services.retrieval_engine import RoleRetrievalEngine
from app.services.llm_service import LLMService, LLMProviderError

logger = logging.getLogger(__name__)

# Kept for backward compatibility references elsewhere if any
GEMINI_RECOVERABLE_ERRORS = ()

def _is_gemini_failure(exc: Exception) -> bool:
    return False


class ResumeStudioEngine:
    def __init__(self, retrieval_engine: RoleRetrievalEngine):
        self.retrieval_engine = retrieval_engine
        self.llm = LLMService()

    async def analyze(self, parsed_resume: Dict[str, Any], target_role: str) -> StudioAnalysisResponse:
        """
        Analyze a parsed resume against a target role.
        Uses Gemini when available, falls back to local intelligence when not.
        """
        # Try to retrieve rich role context (used by both paths)
        search_results = self.retrieval_engine.search_career_goal(goal_query=target_role, top_k=1)
        role_data = {}
        if search_results and isinstance(search_results, list) and len(search_results) > 0:
            role_data = search_results[0]

        # Attempt LLM path
        try:
            return await self._analyze_with_llm(parsed_resume, target_role, role_data)
        except LLMProviderError as e:
            logger.warning("LLM providers failed, using local fallback: %s", e)
        except Exception as e:
            logger.error("Unexpected error during LLM analysis, using local fallback: %s", e, exc_info=True)

        # Local fallback
        logger.info("Running Resume Studio analysis in local fallback mode.")
        return self._analyze_local_fallback(parsed_resume, target_role, role_data)

    async def _analyze_with_llm(self, parsed_resume: Dict[str, Any], target_role: str, role_data: Dict) -> StudioAnalysisResponse:
        """AI-powered analysis via Multi-Provider LLM layer."""
        role_context = ""
        if role_data:
            role_context = f"""
            Role Name: {role_data.get('role_name', target_role)}
            Job Description: {role_data.get('job_description', '')}
            Skills Required: {role_data.get('skills', '')}
            Certifications: {role_data.get('certifications', '')}
            """
        else:
            role_context = f"Role Name: {target_role}\n(No specific knowledge base entry found, use general industry knowledge)."

        prompt = f"""You are an elite career coach, technical recruiter, and ATS optimization expert.
Your goal is to evaluate the following resume against the target role and provide highly actionable, specific feedback.

Target Role: {target_role}

Target Role Context (Use this to ground your feedback):
{role_context}

Candidate Resume:
{json.dumps(parsed_resume, indent=2)}

You must return ONLY a raw JSON object (without markdown backticks) that matches this EXACT schema. Do not include any extra text.

{{
  "ats_score_card": {{
    "overall_score": <int 0-100>,
    "explainability_block": "<string: detailed explanation of why the score is what it is and what is pulling it down>",
    "summary": {{"score": <int>, "explanation": "<str>"}},
    "skills": {{"score": <int>, "explanation": "<str>"}},
    "projects": {{"score": <int>, "explanation": "<str>"}},
    "experience": {{"score": <int>, "explanation": "<str>"}},
    "certifications": {{"score": <int>, "explanation": "<str>"}},
    "education": {{"score": <int>, "explanation": "<str>"}}
  }},
  "role_audit": {{
    "strengths": ["<str>"],
    "weaknesses": ["<str>"],
    "missing_keywords": ["<str>"],
    "missing_skills": ["<str>"],
    "missing_certifications": ["<str>"]
  }},
  "keyword_gaps": [
    {{
      "keyword": "<string>",
      "importance": "<High|Medium|Low>",
      "estimated_learning_time": "<string: e.g. 1-2 weeks>",
      "why_it_matters": "<string: why this skill is critical for the role>"
    }}
  ],
  "section_evaluations": [
    {{"section_name": "<Summary|Experience|Projects|etc>", "status": "<Excellent|Good|Needs Improvement|Weak>", "explanation": "<str>"}}
  ],
  "bullet_enhancements": [
    {{"before": "<original weak bullet from resume>", "after": "<improved, metric-driven bullet>"}}
  ],
  "project_recommendations": [
    {{"name": "<str>", "why_it_matters": "<str>", "skills_demonstrated": ["<str>"], "difficulty": "<Beginner|Intermediate|Advanced>"}}
  ],
  "certification_recommendations": [
    {{"name": "<str>", "provider": "<str>", "difficulty": "<Beginner|Intermediate|Advanced>", "reason": "<str>"}}
  ],
  "resume_readiness": {{
    "overall_score": <int 0-100>,
    "explainability_block": "<string: clear human-readable explanation of why they are or aren't ready, focusing on biggest gaps>",
    "breakdown": {{
      "skills": <int 0-100>,
      "projects": <int 0-100>,
      "certifications": <int 0-100>,
      "keywords": <int 0-100>
    }}
  }}
}}

Ensure that 'bullet_enhancements' includes at least 2 real bullets from the candidate's resume (if available) transformed into stronger versions.
"""
        data = await self.llm.generate_json(prompt)
        return StudioAnalysisResponse(**data)

    def _analyze_local_fallback(self, parsed_resume: Dict[str, Any], target_role: str, role_data: Dict) -> StudioAnalysisResponse:
        """
        Generate a Resume Studio analysis using only local data:
        resume contents, knowledge base role data, and heuristic scoring.
        """
        # Extract resume data
        resume_skills = set()
        for s in parsed_resume.get("skills", []):
            if isinstance(s, str):
                resume_skills.add(s.lower().strip())
            elif isinstance(s, dict):
                resume_skills.add(str(s.get("name", "")).lower().strip())
        
        experience = parsed_resume.get("experience", [])
        projects = parsed_resume.get("projects", [])
        certifications = parsed_resume.get("certifications", [])
        education = parsed_resume.get("education", [])

        # Extract role requirements from KB
        role_skills_raw = str(role_data.get("skills", ""))
        role_skills = set(s.strip().lower() for s in role_skills_raw.split(",") if s.strip())
        role_certs_raw = str(role_data.get("certifications", ""))
        role_certs = [c.strip() for c in role_certs_raw.split(",") if c.strip()]

        # Compute matches and gaps
        matched = resume_skills & role_skills
        missing = list(role_skills - resume_skills)
        strengths = [s.title() for s in list(matched)[:6]]
        weaknesses = []
        if not projects: weaknesses.append("No projects listed on resume")
        if not certifications: weaknesses.append("No certifications listed")
        if len(experience) < 2: weaknesses.append("Limited work experience entries")
        if missing: weaknesses.append(f"Missing {len(missing)} skills required for {target_role}")

        # Heuristic scoring
        skill_score = min(100, int((len(matched) / max(len(role_skills), 1)) * 100))
        project_score = min(100, len(projects) * 30) if projects else 15
        cert_score = min(100, len(certifications) * 40) if certifications else 10
        exp_score = min(100, len(experience) * 25) if experience else 15
        edu_score = 60 if education else 20
        overall = int((skill_score * 0.35) + (project_score * 0.2) + (cert_score * 0.15) + (exp_score * 0.2) + (edu_score * 0.1))

        missing_keywords = [s.title() for s in missing[:8]]
        missing_skills_list = [s.title() for s in missing[:8]]
        missing_certs = [c for c in role_certs if c.lower() not in {c2.lower() for c2 in (certifications or [])}][:4]

        # Build section evaluations
        sections = []
        sections.append({"section_name": "Skills", "status": "Good" if skill_score > 50 else "Needs Improvement", "explanation": f"Matched {len(matched)} of {len(role_skills)} required skills."})
        sections.append({"section_name": "Experience", "status": "Good" if exp_score > 40 else "Needs Improvement", "explanation": f"{len(experience)} experience entries found."})
        sections.append({"section_name": "Projects", "status": "Good" if project_score > 40 else "Weak", "explanation": f"{len(projects)} projects listed." if projects else "No projects section found."})
        sections.append({"section_name": "Certifications", "status": "Good" if cert_score > 40 else "Weak", "explanation": f"{len(certifications)} certifications found." if certifications else "No certifications listed."})
        sections.append({"section_name": "Education", "status": "Good" if edu_score > 40 else "Needs Improvement", "explanation": f"{len(education)} education entries found." if education else "No education section."})

        data = {
            "ats_score_card": {
                "overall_score": overall,
                "explainability_block": "The ATS score is average due to a lack of heavily requested keywords and missing projects tailored specifically to this role.",
                "summary": {"score": overall, "explanation": f"Local analysis for {target_role}. AI quota unavailable."},
                "skills": {"score": skill_score, "explanation": f"Matched {len(matched)}/{len(role_skills)} required skills."},
                "projects": {"score": project_score, "explanation": f"{len(projects)} projects found."},
                "experience": {"score": exp_score, "explanation": f"{len(experience)} experience entries."},
                "certifications": {"score": cert_score, "explanation": f"{len(certifications)} certifications listed."},
                "education": {"score": edu_score, "explanation": f"{len(education)} education entries."}
            },
            "role_audit": {
                "strengths": strengths if strengths else ["Resume uploaded successfully"],
                "weaknesses": weaknesses if weaknesses else ["No major weaknesses detected"],
                "missing_keywords": missing_keywords,
                "missing_skills": missing_skills_list,
                "missing_certifications": missing_certs if missing_certs else ["None identified"]
            },
            "keyword_gaps": [
                {
                    "keyword": s,
                    "importance": "High",
                    "estimated_learning_time": "2-4 weeks",
                    "why_it_matters": "A core competency heavily requested by employers for this role."
                } for s in missing[:5]
            ],
            "section_evaluations": [
                {"section_name": s["section_name"], "status": s["status"], "explanation": s["explanation"]}
                for s in sections
            ],
            "bullet_enhancements": [
                {"before": "Worked on projects", "after": "Led development of 3 production projects impacting 10K+ users"}
            ],
            "project_recommendations": [
                {"name": f"{target_role} Portfolio Project", "why_it_matters": f"Demonstrates practical {target_role} skills to recruiters", "skills_demonstrated": missing_skills_list[:3] if missing_skills_list else ["General"], "difficulty": "Intermediate"}
            ],
            "certification_recommendations": [
                {"name": c, "provider": "Various", "difficulty": "Intermediate", "reason": f"Required for {target_role} roles"} for c in missing_certs[:3]
            ] if missing_certs else [
                {"name": f"{target_role} Certification", "provider": "Industry Standard", "difficulty": "Intermediate", "reason": "Strengthens candidacy"}
            ],
            "resume_readiness": {
                "overall_score": overall,
                "explainability_block": f"Candidate is partially prepared. They have strong baseline skills like {matched.pop() if matched else 'general experience'} but lack critical role-specific tools such as {missing[0] if missing else 'specialized frameworks'}.",
                "breakdown": {
                    "skills": skill_score,
                    "projects": project_score,
                    "certifications": cert_score,
                    "keywords": max(10, 100 - len(missing_keywords) * 12)
                }
            }
        }

        return StudioAnalysisResponse(**data)
