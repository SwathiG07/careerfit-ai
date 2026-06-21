"""
CareerFit AI — Enhancement Service

Provides AI tools for candidates to improve their chances:
- Resume Rewriter
- Interview Preparation
- Recruiter Feedback
"""

import json
import logging
import re
from typing import Any

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class EnhancementService:
    """Service for generating candidate enhancements using Gemini."""

    def __init__(self) -> None:
        settings = get_settings()
        if not settings.ENABLE_REMOTE_AI:
            self.model = None
            return

        import google.generativeai as genai

        genai.configure(api_key=settings.GEMINI_API_KEY.get_secret_value())
        self.model = genai.GenerativeModel(settings.GEMINI_MODEL)
        logger.info("EnhancementService initialized.")

    async def rewrite_resume(
        self, parsed_resume: dict[str, Any], target_role: str
    ) -> dict[str, Any]:
        """Generate an ATS-optimized, role-specific version of the resume."""
        settings = get_settings()
        if not settings.ENABLE_REMOTE_AI:
            return self._rewrite_resume_local(parsed_resume, target_role)

        prompt = f"""You are an expert resume writer and technical recruiter.
Rewrite this resume to make it ATS-optimized and highly targeted for the role: {target_role}.
Use strong action verbs, quantify achievements, and highlight the most relevant skills.

CANDIDATE DATA:
{json.dumps(parsed_resume)}

Return ONLY valid JSON with this exact structure:
{{
  "summary": "Powerful new 3-sentence professional summary.",
  "experience": [
    {{
      "company": "Company",
      "title": "Title",
      "duration": "Duration",
      "description": "Rewritten bullet points focusing on impact and metrics."
    }}
  ],
  "projects": [
    {{
      "name": "Project Name",
      "description": "Rewritten project description highlighting relevance."
    }}
  ],
  "skills": ["Prioritized list of skills"]
}}
"""
        return self._call_gemini_json(prompt)

    async def generate_interview_prep(
        self, parsed_resume: dict[str, Any], job_description: str
    ) -> dict[str, Any]:
        """Generate tailored interview questions based on the resume and JD."""
        settings = get_settings()
        if not settings.ENABLE_REMOTE_AI:
            return self._generate_interview_prep_local(parsed_resume, job_description)

        prompt = f"""You are a Senior Engineering Manager conducting an interview.
Generate interview questions tailored to the candidate's resume and the job description.

JOB DESCRIPTION:
{job_description[:2000]}

CANDIDATE DATA:
{json.dumps(parsed_resume)[:3000]}

Return ONLY valid JSON with this exact structure:
{{
  "technical_questions": [
    {{"question": "...", "expected_answer_concepts": "...", "difficulty": "Medium"}}
  ],
  "project_questions": [
    {{"question": "Deep dive into a specific project from resume...", "expected_answer_concepts": "..."}}
  ],
  "behavioral_questions": [
    {{"question": "...", "expected_answer_concepts": "..."}}
  ],
  "skill_specific_questions": [
    {{"question": "...", "expected_answer_concepts": "..."}}
  ]
}}
Ensure you return exactly 3 questions per category.
        """
        return self._call_gemini_json(prompt)

    async def generate_recruiter_feedback(
        self, parsed_resume: dict[str, Any], job_description: str
    ) -> dict[str, Any]:
        """Generate realistic recruiter screening feedback."""
        settings = get_settings()
        if not settings.ENABLE_REMOTE_AI:
            return self._generate_recruiter_feedback_local(parsed_resume, job_description)

        prompt = f"""You are an internal Technical Recruiter screening candidates.
Evaluate this candidate against the job description and provide realistic feedback.

JOB DESCRIPTION:
{job_description[:2000]}

CANDIDATE DATA:
{json.dumps(parsed_resume)[:3000]}

Return ONLY valid JSON with this exact structure:
{{
  "strengths": ["Strength 1", "Strength 2", "Strength 3"],
  "weaknesses": ["Weakness 1", "Weakness 2"],
  "hiring_recommendation": "Strong Yes | Yes | Borderline | No",
  "improvement_suggestions": ["Suggestion 1", "Suggestion 2"]
}}
"""
        return self._call_gemini_json(prompt)

    def _call_gemini_json(self, prompt: str) -> dict[str, Any]:
        """Helper to call Gemini and parse JSON."""
        try:
            response = self.model.generate_content(prompt)
            text = response.text.strip()
            text = re.sub(r"^```(?:json)?\s*", "", text)
            text = re.sub(r"\s*```$", "", text)
            return json.loads(text)
        except Exception as e:
            logger.error("Gemini enhancement failed: %s", e)
            return {"error": "AI generation failed. Please try again."}

    def _rewrite_resume_local(
        self, parsed_resume: dict[str, Any], target_role: str
    ) -> dict[str, Any]:
        skills = parsed_resume.get("skills", []) or []
        top_skills = skills[:8]
        experience = parsed_resume.get("experience", []) or []
        projects = parsed_resume.get("projects", []) or []

        summary = (
            f"Targeted {target_role} profile with strengths in "
            f"{', '.join(top_skills[:4]) if top_skills else 'core software engineering'}."
        )
        return {
            "summary": summary,
            "experience": experience,
            "projects": projects,
            "skills": top_skills or skills,
        }

    def _generate_interview_prep_local(
        self, parsed_resume: dict[str, Any], job_description: str
    ) -> dict[str, Any]:
        skills = parsed_resume.get("skills", []) or []
        focus_skills = skills[:4] if skills else ["Python", "APIs", "System Design", "Debugging"]
        return {
            "technical_questions": [
                {
                    "question": f"How have you used {focus_skills[0]} in a production system?",
                    "expected_answer_concepts": "Concrete example, trade-offs, measurable impact.",
                    "difficulty": "Medium",
                },
                {
                    "question": "Describe a backend problem you diagnosed and how you fixed it.",
                    "expected_answer_concepts": "Root cause analysis, logging, metrics, remediation.",
                    "difficulty": "Medium",
                },
                {
                    "question": f"How would you design an API for a {focus_skills[1].lower() if len(focus_skills) > 1 else 'service'} workflow?",
                    "expected_answer_concepts": "REST design, validation, error handling, versioning.",
                    "difficulty": "Hard",
                },
            ],
            "project_questions": [
                {
                    "question": "Walk me through the most impactful project on your resume.",
                    "expected_answer_concepts": "Problem, approach, results, lessons learned.",
                },
                {
                    "question": "What was the hardest trade-off you made on a project?",
                    "expected_answer_concepts": "Latency vs. cost, speed vs. quality, scope choices.",
                },
                {
                    "question": "How did you measure success after launch?",
                    "expected_answer_concepts": "Metrics, adoption, reliability, performance, feedback loops.",
                },
            ],
            "behavioral_questions": [
                {
                    "question": "Tell me about a time you disagreed with a teammate.",
                    "expected_answer_concepts": "Communication, empathy, resolution, collaboration.",
                },
                {
                    "question": "Describe a time you had to learn something quickly.",
                    "expected_answer_concepts": "Learning strategy, execution, outcome.",
                },
                {
                    "question": "How do you handle ambiguous requirements?",
                    "expected_answer_concepts": "Clarification, iteration, stakeholder alignment.",
                },
            ],
            "skill_specific_questions": [
                {
                    "question": f"How would you improve your use of {skill} for scale and maintainability?"
                    if (skill := focus_skills[0])
                    else "How would you improve the architecture for scale and maintainability?",
                    "expected_answer_concepts": "Performance, testing, modularity, documentation.",
                },
                {
                    "question": "How do you keep your skills current in a fast-changing stack?",
                    "expected_answer_concepts": "Learning habits, projects, documentation, communities.",
                },
                {
                    "question": "What tools do you use to keep code quality high?",
                    "expected_answer_concepts": "Linting, tests, CI/CD, reviews, observability.",
                },
            ],
        }

    def _generate_recruiter_feedback_local(
        self, parsed_resume: dict[str, Any], job_description: str
    ) -> dict[str, Any]:
        skills = parsed_resume.get("skills", []) or []
        strengths = skills[:3] or ["Clear technical background", "Relevant experience", "Structured resume"]
        weaknesses = []
        if "kubernetes" in job_description.lower() and "kubernetes" not in [s.lower() for s in skills]:
            weaknesses.append("Kubernetes experience is limited")
        if "system design" in job_description.lower():
            weaknesses.append("System design depth is not explicit")
        if not weaknesses:
            weaknesses = ["Could quantify more outcomes and impact"]

        return {
            "strengths": strengths,
            "weaknesses": weaknesses[:3],
            "hiring_recommendation": "Yes" if len(strengths) >= 2 else "Borderline",
            "improvement_suggestions": [
                "Quantify achievements with metrics.",
                "Add 1-2 role-specific projects or bullets.",
                "Tailor the top skills section to the target role.",
            ],
        }
