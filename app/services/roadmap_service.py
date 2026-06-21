"""
CareerFit AI — Learning Roadmap Service

Uses Gemini API (free tier) to generate a structured 90-day
(12-week) learning roadmap based on identified skill gaps.
"""

import json
import logging
import re
import urllib.parse
from typing import Any

from app.core.config import get_settings
from app.core.constants import ROADMAP_WEEKS
from app.schemas.analysis import LearningRoadmap, RoadmapWeek

logger = logging.getLogger(__name__)


class RoadmapService:
    """
    Service for generating AI-powered 90-day learning roadmaps.

    Takes skill gaps and candidate context, then uses Gemini (free tier)
    to produce a week-by-week structured learning plan with free resources.
    """

    def __init__(self) -> None:
        settings = get_settings()
        if not settings.ENABLE_REMOTE_AI:
            self.model = None
            return

        import google.generativeai as genai

        genai.configure(api_key=settings.GEMINI_API_KEY.get_secret_value())
        self.model = genai.GenerativeModel(settings.GEMINI_MODEL)
        logger.info("RoadmapService initialized.")

    async def generate_roadmap(
        self,
        skill_gaps: list[dict[str, Any]],
        candidate_profile: dict[str, Any],
        job_title: str = "the target role",
        duration_days: int = 90,
    ) -> dict[str, Any]:
        """
        Generate a personalized learning roadmap.

        Args:
            skill_gaps: List of skill gap dicts from SkillGapService.
            candidate_profile: Parsed resume data (skills, experience, etc.).
            job_title: The target job title (from JD).

        Returns:
            LearningRoadmap dict with title, summary, and 12 weeks.
        """
        settings = get_settings()
        if not settings.ENABLE_REMOTE_AI:
            return self._generate_template_roadmap(skill_gaps, job_title, duration_days)

        try:
            return await self._generate_with_gemini(
                skill_gaps, candidate_profile, job_title, duration_days
            )
        except Exception as e:
            logger.warning("Gemini roadmap generation failed: %s. Using template.", e)
            return self._generate_template_roadmap(skill_gaps, job_title, duration_days)

    async def _generate_with_gemini(
        self,
        skill_gaps: list[dict[str, Any]],
        candidate_profile: dict[str, Any],
        job_title: str,
        duration_days: int,
    ) -> dict[str, Any]:
        """Call Gemini to produce a structured learning roadmap."""
        critical_gaps = [g for g in skill_gaps if g.get("priority") == "critical"]
        high_gaps = [g for g in skill_gaps if g.get("priority") == "high"]
        other_gaps = [g for g in skill_gaps if g.get("priority") not in ("critical", "high")]

        existing_skills = candidate_profile.get("skills", [])
        num_weeks = max(1, duration_days // 7)

        prompt = f"""You are an expert learning & development coach.

Create a personalized {num_weeks}-week ({duration_days}-day) learning roadmap for a candidate targeting: {job_title}

CANDIDATE'S EXISTING SKILLS (DO NOT include these in the roadmap, start from their current level!):
{', '.join(existing_skills[:30]) if existing_skills else 'Not specified'}

SKILL GAPS TO ADDRESS:
- CRITICAL (must learn): {[g['skill'] for g in critical_gaps]}
- HIGH PRIORITY: {[g['skill'] for g in high_gaps]}
- MEDIUM/LOW: {[g['skill'] for g in other_gaps]}

Return ONLY valid JSON (no markdown, no code fences) with this exact structure:
{{
  "title": "{duration_days}-Day Learning Roadmap for {job_title}",
  "summary": "A 2-3 sentence overview of the learning strategy",
  "duration_days": {duration_days},
  "weeks": [
    {{
      "week": 1,
      "focus": "Main topic for this week",
      "tasks": [
        "Specific actionable task 1",
        "Specific actionable task 2",
        "Specific actionable task 3"
      ],
      "resources": [
        "[YouTube] https://www.youtube.com/results?search_query=Learn+<Specific+Week+Topic>",
        "[freeCodeCamp] https://www.freecodecamp.org/news/search/?query=<Specific+Week+Topic>"
      ],
      "milestone": "What should be completed/demonstrable by end of week"
    }}
  ]
}}

Rules:
- Exactly {num_weeks} weeks.
- Skip basic tutorials if the candidate already has the prerequisite skills.
- DO NOT hallucinate video URLs. You MUST provide exact YouTube and freeCodeCamp search URLs dynamically formatted for the week's specific topic, exactly as shown in the structure above.
- DO NOT provide roadmap.sh links.
- Tasks must be specific and actionable, not vague.
- Each week should build on the previous.
"""
        response = self.model.generate_content(prompt)
        text = response.text.strip()
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)

        roadmap_data = json.loads(text)

        # Validate structure
        if "weeks" not in roadmap_data:
            raise ValueError("Gemini response missing 'weeks' key")
        if len(roadmap_data["weeks"]) != num_weeks:
            logger.warning(
                "Gemini returned %d weeks, expected %d.",
                len(roadmap_data["weeks"]), num_weeks
            )

        logger.info(
            "Gemini roadmap generated: %d weeks.", len(roadmap_data["weeks"])
        )
        return roadmap_data

    def _generate_template_roadmap(
        self,
        skill_gaps: list[dict[str, Any]],
        job_title: str,
        duration_days: int,
    ) -> dict[str, Any]:
        """
        Fallback: Generate a basic template roadmap when Gemini is unavailable.
        """
        num_weeks = max(1, duration_days // 7)
        gap_names = [g.get("skill", "Unknown") for g in skill_gaps]
        phase_1 = gap_names[:2] if gap_names else ["Core Fundamentals"]
        phase_2 = gap_names[2:4] if len(gap_names) > 2 else ["Applied Skills"]
        phase_3 = gap_names[4:] if len(gap_names) > 4 else ["Advanced Topics"]

        weeks = []
        for i in range(1, num_weeks + 1):
            if i <= num_weeks // 3:
                focus = f"Foundation: {', '.join(phase_1)}"
                phase_label = "Foundation Phase"
            elif i <= (num_weeks // 3) * 2:
                focus = f"Application: {', '.join(phase_2)}"
                phase_label = "Application Phase"
            else:
                focus = f"Mastery: {', '.join(phase_3)}"
                phase_label = "Mastery Phase"

            topic_query = urllib.parse.quote(focus.split(': ')[-1])
            weeks.append({
                "week": i,
                "focus": focus,
                "tasks": [
                    f"Study core concepts of {focus.split(': ')[-1]}",
                    "Build a small practice project",
                    "Review and document learnings",
                ],
                "resources": [
                    f"[YouTube] https://www.youtube.com/results?search_query=Learn+{topic_query}",
                    f"[freeCodeCamp] https://www.freecodecamp.org/news/search/?query={topic_query}",
                ],
                "milestone": f"Complete Week {i} of {phase_label}",
            })

        return {
            "title": f"{duration_days}-Day Learning Roadmap for {job_title}",
            "summary": (
                f"A structured {num_weeks}-week plan to bridge skill gaps for {job_title}. "
                "Covers foundation, hands-on application, and advanced mastery phases. "
                "All resources are free and accessible online."
            ),
            "duration_days": duration_days,
            "weeks": weeks,
        }
