"""
Skill Gap Analysis Engine
Compares candidate skills against retrieved role requirements.
Pure deterministic matching — no AI/LLM involved in scoring.
"""
import re
import logging
from typing import List, Dict, Any

logger = logging.getLogger(__name__)


from app.services.skill_normalization_service import SkillNormalizationService

# Instantiate the centralized normalizer
normalizer = SkillNormalizationService()

def normalize_skill(skill: str) -> str:
    """Normalize a skill name for comparison using the central service."""
    result = normalizer.normalize(skill)
    return result.get("normalized_skill", "")


def parse_skills_string(skills_str: str) -> List[str]:
    """Parse a comma-separated skills string into a normalized list."""
    if not skills_str or not skills_str.strip():
        return []
    raw = [s.strip() for s in skills_str.split(",") if s.strip()]
    return raw


class SkillGapEngine:
    """
    Deterministic Skill Gap Analysis Engine.
    Compares candidate skills against role requirements from the retrieval engine.
    """

    def __init__(self):
        pass

    def analyze_single_role(
        self, candidate_skills: List[str], role: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Compare candidate skills against a single retrieved role.

        Args:
            candidate_skills: List of raw skill strings from the candidate's resume.
            role: A dict from the retrieval engine containing at minimum:
                  role_name, skills, certifications, similarity_score, source.

        Returns:
            Dict with role_name, match_score, matched_skills, missing_skills, certifications.
        """
        role_name = role.get("role_name", "Unknown")
        role_skills_str = role.get("skills", "")
        certifications = role.get("certifications", "")

        # Parse and normalize role skills
        role_skills_raw = parse_skills_string(role_skills_str)
        role_skills_normalized = {normalize_skill(s): s for s in role_skills_raw}

        # Normalize candidate skills
        candidate_normalized = {normalize_skill(s): s for s in candidate_skills}

        # Compare
        matched = []
        missing = []

        for norm_key, original_name in role_skills_normalized.items():
            if not norm_key:
                continue
            if norm_key in candidate_normalized:
                matched.append(original_name)
            else:
                missing.append(original_name)

        total_required = len(role_skills_normalized)
        if total_required > 0:
            match_score = round((len(matched) / total_required) * 100, 2)
        else:
            match_score = 0.0

        return {
            "role_name": role_name,
            "match_score": match_score,
            "matched_skills": sorted(matched),
            "missing_skills": sorted(missing),
            "total_required": total_required,
            "certifications": certifications,
        }

    def analyze_roles(
        self, candidate_skills: List[str], retrieved_roles: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Analyze skill gaps for the top retrieved roles.

        Args:
            candidate_skills: Raw skill list from resume.
            retrieved_roles: List of role dicts from the retrieval engine (top 5).

        Returns:
            List of analysis results sorted by match_score descending.
        """
        results = []
        for role in retrieved_roles:
            analysis = self.analyze_single_role(candidate_skills, role)
            results.append(analysis)

        # Sort by match_score descending (best match first)
        results.sort(key=lambda x: x["match_score"], reverse=True)
        return results

    def generate_comparison_report(
        self, candidate_skills: List[str], retrieved_roles: List[Dict[str, Any]]
    ) -> str:
        """
        Generate a formatted text comparison report.

        Args:
            candidate_skills: Raw skill list from resume.
            retrieved_roles: List of role dicts from the retrieval engine.

        Returns:
            Formatted string report.
        """
        analyses = self.analyze_roles(candidate_skills, retrieved_roles)

        def safe(text):
            """Sanitize for Windows console."""
            if not text:
                return ""
            return text.encode('ascii', 'replace').decode('ascii')

        lines = []
        lines.append("=" * 70)
        lines.append("  SKILL GAP ANALYSIS REPORT")
        lines.append("=" * 70)
        lines.append(f"\n  Candidate Skills ({len(candidate_skills)}):")
        lines.append(f"  {', '.join(sorted(candidate_skills))}")
        lines.append("")

        for rank, a in enumerate(analyses, 1):
            lines.append("-" * 70)
            lines.append(f"  #{rank}  {safe(a['role_name'])}  |  Match Score: {a['match_score']}%")
            lines.append(f"       Required Skills: {a['total_required']}")
            lines.append(f"       Matched ({len(a['matched_skills'])}): {safe(', '.join(a['matched_skills'])) if a['matched_skills'] else 'None'}")
            lines.append(f"       Missing ({len(a['missing_skills'])}): {safe(', '.join(a['missing_skills'])) if a['missing_skills'] else 'None'}")
            lines.append(f"       Certifications: {safe(a['certifications']) if a['certifications'] else 'N/A'}")
            lines.append("")

        lines.append("=" * 70)
        return "\n".join(lines)
