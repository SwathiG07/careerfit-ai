"""
CareerFit AI — Skill Gap Detection Service

Uses Gemini API (free tier) to identify skill gaps between
a candidate's resume and the job description requirements.
Falls back to keyword-diff if Gemini is unavailable.
"""

import json
import logging
import re
from typing import Any

from app.core.config import get_settings
from app.core.constants import SkillPriority
from app.schemas.analysis import SkillGap

logger = logging.getLogger(__name__)


class SkillGapService:
    """
    Service for identifying skill gaps via Gemini AI.

    Analyzes the delta between a candidate's skills and the
    requirements in a job description, returning structured
    gap data with priority levels and free learning resources.
    """

    def __init__(self) -> None:
        settings = get_settings()
        if not settings.ENABLE_REMOTE_AI:
            self.model = None
            return

        import google.generativeai as genai

        genai.configure(api_key=settings.GEMINI_API_KEY.get_secret_value())
        self.model = genai.GenerativeModel(settings.GEMINI_MODEL)
        logger.info("SkillGapService initialized.")

    async def detect_gaps(
        self,
        parsed_resume: dict[str, Any],
        job_description: str,
        matched_skills: list[str],
    ) -> list[dict[str, Any]]:
        """
        Detect skill gaps between resume and job description.

        Args:
            parsed_resume: Structured resume data (from PDFParserService).
            job_description: Raw job description text.
            matched_skills: Skills already identified as matching.

        Returns:
            List of skill gap dicts with keys:
            skill, priority, description, resources.
        """
        settings = get_settings()
        if not settings.ENABLE_REMOTE_AI:
            return self._detect_with_keyword_diff(
                parsed_resume.get("skills", []),
                job_description,
                matched_skills,
            )

        try:
            return await self._detect_with_gemini(
                parsed_resume, job_description, matched_skills
            )
        except Exception as e:
            logger.warning("Gemini skill gap detection failed: %s. Using fallback.", e)
            return self._detect_with_keyword_diff(
                parsed_resume.get("skills", []),
                job_description,
                matched_skills,
            )

    async def extract_required_skills(self, job_description: str) -> list[dict[str, Any]]:
        """
        Extract a structured list of all required skills from a job description.
        """
        settings = get_settings()
        if not settings.ENABLE_REMOTE_AI:
            return self._extract_required_skills_fallback(job_description)

        try:
            return await self._extract_required_with_gemini(job_description)
        except Exception as e:
            logger.warning("Gemini required skills extraction failed: %s. Using fallback.", e)
            return self._extract_required_skills_fallback(job_description)

    async def _extract_required_with_gemini(self, job_description: str) -> list[dict[str, Any]]:
        prompt = f"""You are an expert technical recruiter. Extract all required skills, tools, and qualifications from this job description.
        
JOB DESCRIPTION:
{job_description[:2000]}

Return ONLY valid JSON (no markdown, no code fences) as a list of required skills.
[
  {{
    "skill": "Specific skill name (e.g., Python, AWS, Agile)",
    "priority": "critical|high|medium|low",
    "description": "Why this is required and context"
  }}
]

Rules:
- Extract all meaningful technical and soft skills.
- priority=critical: explicitly required, core to the role
- priority=high: strongly preferred, mentioned multiple times
- priority=medium: nice-to-have, mentioned once
- priority=low: implicit/background knowledge
- Limit to 20 skills maximum.
"""
        response = self.model.generate_content(prompt)
        text = response.text.strip()
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)

        skills = json.loads(text)
        logger.info("Gemini extracted %d required skills.", len(skills))
        return skills

    def _extract_required_skills_fallback(self, job_description: str) -> list[dict[str, Any]]:
        common_tech = [
            "Python", "JavaScript", "TypeScript", "Java", "Go", "Rust",
            "React", "Vue", "Angular", "Node.js", "FastAPI", "Django", "Flask",
            "PostgreSQL", "MySQL", "MongoDB", "Redis",
            "Docker", "Kubernetes", "AWS", "GCP", "Azure",
            "Machine Learning", "Deep Learning", "NLP", "TensorFlow", "PyTorch",
            "REST", "GraphQL", "CI/CD", "Agile", "Scrum",
            "Git", "Linux", "SQL", "Bash", "Terraform",
        ]
        jd_lower = job_description.lower()
        
        required = []
        for skill in common_tech:
            if skill.lower() in jd_lower:
                required.append({
                    "skill": skill,
                    "priority": SkillPriority.HIGH,
                    "description": f"{skill} is mentioned in the job description."
                })
        
        logger.info("Fallback extracted %d required skills.", len(required))
        return required[:20]

    async def _detect_with_gemini(
        self,
        parsed_resume: dict[str, Any],
        job_description: str,
        matched_skills: list[str],
    ) -> list[dict[str, Any]]:
        """Call Gemini API to identify structured skill gaps."""
        resume_skills = parsed_resume.get("skills", [])
        experience = parsed_resume.get("experience", [])
        education = parsed_resume.get("education", [])

        prompt = f"""You are an expert career coach and technical recruiter.

Analyze the candidate's profile against the job description (or career goal) and identify skill gaps.

CANDIDATE PROFILE:
- Skills: {', '.join(resume_skills) if resume_skills else 'Not specified'}
- Experience: {json.dumps(experience[:3]) if experience else 'Not specified'}
- Education: {json.dumps(education) if education else 'Not specified'}
- Already matched skills: {', '.join(matched_skills) if matched_skills else 'None'}

JOB DESCRIPTION / CAREER GOAL:
{job_description[:2000]}

Return ONLY valid JSON (no markdown, no code fences) as a list of skill gaps.
Categorize the gaps (e.g., skill, framework, tool, certification, experience).

[
  {{
    "skill": "Specific gap name (e.g., AWS, MLOps, 3+ years experience)",
    "priority": "critical|high|medium|low",
    "description": "Why this is required and context",
    "resources": [
      "https://exact-course-url.com",
      "https://exact-documentation-url.com"
    ]
  }}
]

Rules:
- Only list gaps NOT already in the candidate's profile.
- Categorize implicitly by naming the gap properly.
- priority=critical: explicitly required, core to the role
- priority=high: strongly preferred, mentioned multiple times
- priority=medium: nice-to-have, mentioned once
- priority=low: implicit/background knowledge
- resources MUST BE EXACT specific URLs to high-quality free tutorials, official docs, or YouTube videos (not generic homepages like youtube.com or freecodecamp.org).
- Return 5-10 gaps maximum, sorted by priority (critical first).
"""
        response = self.model.generate_content(prompt)
        text = response.text.strip()
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)

        gaps = json.loads(text)
        logger.info("Gemini detected %d skill gaps.", len(gaps))
        return gaps

    def _detect_with_keyword_diff(
        self,
        resume_skills: list[str],
        job_description: str,
        matched_skills: list[str],
    ) -> list[dict[str, Any]]:
        """
        Fallback: detect gaps by comparing known tech keywords
        in the JD against resume skills.
        """
        common_tech = [
            "Python", "JavaScript", "TypeScript", "Java", "Go", "Rust",
            "React", "Vue", "Angular", "Node.js", "FastAPI", "Django", "Flask",
            "PostgreSQL", "MySQL", "MongoDB", "Redis",
            "Docker", "Kubernetes", "AWS", "GCP", "Azure",
            "Machine Learning", "Deep Learning", "NLP", "TensorFlow", "PyTorch",
            "REST", "GraphQL", "CI/CD", "Agile", "Scrum",
            "Git", "Linux", "SQL", "Bash", "Terraform",
        ]
        jd_lower = job_description.lower()
        resume_lower = {s.lower() for s in resume_skills}
        matched_lower = {s.lower() for s in matched_skills}

        gaps = []
        for skill in common_tech:
            if (
                skill.lower() in jd_lower
                and skill.lower() not in resume_lower
                and skill.lower() not in matched_lower
            ):
                gaps.append({
                    "skill": skill,
                    "priority": SkillPriority.MEDIUM,
                    "description": f"{skill} is mentioned in the job description.",
                    "resources": [
                        f"https://www.youtube.com/results?search_query={skill}+tutorial",
                        f"https://www.freecodecamp.org/news/tag/{skill.lower().replace(' ', '-')}/",
                    ],
                })

        logger.info("Fallback detected %d keyword gaps.", len(gaps))
        return gaps[:8]  # cap at 8
