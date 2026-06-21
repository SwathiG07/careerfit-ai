"""
CareerFit AI - Intelligent Roadmap Engine

Generates personalized, dependency-ordered learning roadmaps.
Duration is dynamic based on gap size. Every skill is grounded
in the retrieved context — no hallucination allowed.

Single Source of Truth: All dependency information is read from
RoadmapValidator's SKILL_KB. No duplicate graphs.
"""

import logging
import math
from typing import Any, Dict, List, Set, Tuple

from app.services.roadmap_validator import SKILL_KB, normalize_kb_skill

logger = logging.getLogger(__name__)


# Skill complexity tiers (weeks needed to learn)
SKILL_COMPLEXITY = {
    # Foundations: 1 week
    "python": 1, "javascript": 1, "html": 1, "css": 1, "sql": 1,
    "git": 1, "linux": 1, "bash": 1, "java": 1, "c++": 1,
    "typescript": 1, "go": 1, "rust": 1, "scala": 1, "r": 1,

    # Tools / Frameworks: 1-2 weeks
    "docker": 1, "fastapi": 1, "flask": 1, "react": 2,
    "node.js": 1, "express": 1, "django": 2,
    "angular": 2, "vue": 2, "next": 2,
    "chromadb": 1, "pinecone": 1, "weaviate": 1, "faiss": 1,
    "airflow": 1, "mlflow": 1, "terraform": 2, "ansible": 1,
    "ci/cd": 1, "openai api": 1, "gemini api": 1,
    "cloud fundamentals": 1, "cloud computing": 1,
    "vector databases": 1, "ui/ux design": 1, "figma": 1,
    "pandas": 1,

    # Intermediate: 2 weeks
    "aws": 2, "azure": 2, "google cloud": 2, "gcp": 2,
    "kubernetes": 2, "spark": 2, "kafka": 2,
    "pytorch": 2, "tensorflow": 2, "hugging face": 2,
    "data visualization": 1, "data analysis": 1,
    "statistics": 2, "mathematics": 2,
    "langchain": 2, "langgraph": 2, "llamaindex": 2,

    # Advanced: 2-3 weeks
    "machine learning": 3, "deep learning": 3,
    "nlp": 2, "natural language processing": 2,
    "computer vision": 2, "generative ai": 2,
    "llm": 2, "large language models": 2,
    "rag": 2, "rlhf": 2, "peft": 2, "lora": 1,
    "system design": 2, "microservices": 2,
    "cloud architecture": 2, "data science": 3,
}

DEFAULT_COMPLEXITY = 1  # weeks


class RoadmapEngine:
    """
    Generates personalized, dependency-ordered learning roadmaps.
    Duration scales dynamically with the size of the skill gap.

    Uses RoadmapValidator's SKILL_KB as the single source of truth
    for all dependency lookups — zero duplicate graphs.
    """

    def __init__(self):
        pass

    def _get_complexity(self, skill: str) -> int:
        """Get estimated weeks to learn a skill."""
        return SKILL_COMPLEXITY.get(normalize_kb_skill(skill), DEFAULT_COMPLEXITY)

    def _get_prerequisites(self, skill: str) -> List[str]:
        """Get prerequisites for a skill from the single SKILL_KB source."""
        normalized = normalize_kb_skill(skill)
        kb_entry = SKILL_KB.get(normalized)
        if kb_entry:
            return [normalize_kb_skill(p) for p in kb_entry.get("prerequisites", [])]
        return []

    def _collect_all_unsatisfied(
        self, missing_skills: List[str], candidate_skills_lower: Set[str]
    ) -> Dict[str, str]:
        """
        Starting from missing_skills, recursively walk the SKILL_KB
        prerequisite graph.  Any prerequisite that is NOT in
        candidate_skills is added to the result set (an unsatisfied node
        that must appear in the roadmap).

        Returns:
            dict mapping normalized_skill -> display_name
        """
        result: Dict[str, str] = {}
        visited: Set[str] = set()

        def _walk(skill_raw: str):
            norm = normalize_kb_skill(skill_raw)
            if norm in visited:
                return
            visited.add(norm)

            # Skip skills the candidate already knows
            if norm in candidate_skills_lower:
                return

            # Use the raw form for display when available
            result[norm] = skill_raw if norm not in result else result[norm]

            # Recurse into prerequisites
            for prereq in self._get_prerequisites(norm):
                _walk(prereq)

        for skill in missing_skills:
            _walk(skill)

        return result

    def _topological_sort(
        self, skills_map: Dict[str, str], candidate_skills_lower: Set[str]
    ) -> List[str]:
        """
        Strict topological sort over skills_map using SKILL_KB deps.

        Args:
            skills_map: dict of normalized_skill -> display_name
            candidate_skills_lower: set of normalized candidate skills (satisfied)

        Returns:
            List of display names in dependency-first order.
        """
        sorted_result: List[str] = []
        visited: Set[str] = set()
        visiting: Set[str] = set()  # cycle detection

        def visit(norm: str):
            if norm in visited or norm in candidate_skills_lower:
                return
            if norm in visiting:
                # Cycle — break it gracefully
                visited.add(norm)
                if norm in skills_map:
                    sorted_result.append(skills_map[norm])
                return

            visiting.add(norm)

            # Visit every prerequisite first
            for prereq in self._get_prerequisites(norm):
                prereq_norm = normalize_kb_skill(prereq)
                if prereq_norm in candidate_skills_lower:
                    continue
                if prereq_norm in skills_map:
                    visit(prereq_norm)

            visiting.discard(norm)
            visited.add(norm)
            if norm in skills_map:
                sorted_result.append(skills_map[norm])

        for norm in skills_map:
            visit(norm)

        return sorted_result

    def _calculate_duration(self, missing_skills: List[str]) -> Tuple[int, str]:
        """
        Calculate dynamic roadmap duration based on gap size.
        Returns (total_weeks, gap_category).
        """
        total_weeks = sum(self._get_complexity(s) for s in missing_skills)

        # Categorize and apply bounds
        if len(missing_skills) <= 3:
            # Small gap: 4-6 weeks
            category = "small"
            total_weeks = max(4, min(6, total_weeks))
        elif len(missing_skills) <= 7:
            # Medium gap: 8-12 weeks
            category = "medium"
            total_weeks = max(8, min(12, total_weeks))
        else:
            # Large gap: 16-24 weeks
            category = "large"
            total_weeks = max(16, min(24, total_weeks))

        return total_weeks, category

    def _build_weekly_plan(
        self, ordered_skills: List[str], total_weeks: int
    ) -> List[Dict[str, Any]]:
        """
        Distribute skills across weeks, respecting complexity.
        """
        weekly_plan = []
        current_week = 1

        for skill in ordered_skills:
            complexity = self._get_complexity(skill)

            # Don't exceed total duration
            if current_week > total_weeks:
                # Squeeze remaining into last week
                if weekly_plan:
                    weekly_plan[-1]["skills"].append(skill)
                    weekly_plan[-1]["focus"] += f", {skill}"
                continue

            entry = {
                "week": current_week,
                "end_week": min(current_week + complexity - 1, total_weeks),
                "skills": [skill],
                "focus": skill,
                "duration_weeks": complexity,
            }
            weekly_plan.append(entry)
            current_week += complexity

        # If we have leftover weeks, extend the last entry
        if weekly_plan and weekly_plan[-1]["end_week"] < total_weeks:
            weekly_plan[-1]["end_week"] = total_weeks
            weekly_plan[-1]["focus"] += " (with practice & projects)"

        return weekly_plan

    def _build_milestones(
        self, weekly_plan: List[Dict[str, Any]], target_role: str, total_weeks: int
    ) -> List[Dict[str, Any]]:
        """Generate milestone checkpoints."""
        milestones = []

        if not weekly_plan:
            return milestones

        # Milestone at ~25%
        q1_week = max(1, total_weeks // 4)
        skills_by_q1 = []
        for wp in weekly_plan:
            if wp["week"] <= q1_week:
                skills_by_q1.extend(wp["skills"])
        if skills_by_q1:
            milestones.append({
                "milestone": "Foundation Complete",
                "week": q1_week,
                "description": f"Core foundations learned: {', '.join(skills_by_q1[:3])}",
                "skills_covered": skills_by_q1,
            })

        # Milestone at ~50%
        mid_week = total_weeks // 2
        skills_by_mid = []
        for wp in weekly_plan:
            if wp["week"] <= mid_week:
                skills_by_mid.extend(wp["skills"])
        if len(skills_by_mid) > len(skills_by_q1):
            milestones.append({
                "milestone": "Intermediate Checkpoint",
                "week": mid_week,
                "description": f"Intermediate skills acquired. {len(skills_by_mid)} skills covered.",
                "skills_covered": skills_by_mid,
            })

        # Milestone at ~75%
        q3_week = (total_weeks * 3) // 4
        skills_by_q3 = []
        for wp in weekly_plan:
            if wp["week"] <= q3_week:
                skills_by_q3.extend(wp["skills"])
        if len(skills_by_q3) > len(skills_by_mid):
            milestones.append({
                "milestone": "Advanced Skills",
                "week": q3_week,
                "description": f"Advanced topics covered. Nearing {target_role} readiness.",
                "skills_covered": skills_by_q3,
            })

        # Final milestone
        all_skills = []
        for wp in weekly_plan:
            all_skills.extend(wp["skills"])
        milestones.append({
            "milestone": f"{target_role} Ready",
            "week": total_weeks,
            "description": f"All {len(all_skills)} missing skills covered. Ready to apply for {target_role} positions.",
            "skills_covered": all_skills,
        })

        return milestones

    def _validate_grounding(
        self, weekly_plan: List[Dict[str, Any]], allowed_skills: set
    ) -> List[str]:
        """Validate every skill in the roadmap exists in the allowed set."""
        allowed_lower = {s.lower().strip() for s in allowed_skills}
        hallucinated = []
        for wp in weekly_plan:
            for skill in wp.get("skills", []):
                if skill.lower().strip() not in allowed_lower:
                    hallucinated.append(skill)
        return hallucinated

    def generate_roadmap(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate a personalized, dependency-ordered learning roadmap.

        Args:
            data: Dict containing:
                - target_role: str
                - candidate_skills: List[str]
                - retrieved_role_skills: List[str]
                - missing_skills: List[str]
                - certifications: List[str]

        Returns:
            Structured roadmap dict.
        """
        target_role = data.get("target_role", "Unknown")
        candidate_skills = data.get("candidate_skills", [])
        missing_skills = data.get("missing_skills", [])
        retrieved_role_skills = data.get("retrieved_role_skills", [])
        certifications = data.get("certifications", [])

        candidate_lower = {normalize_kb_skill(s) for s in candidate_skills}

        # Step 1: Collect ALL unsatisfied nodes (missing + their prereqs)
        all_unsatisfied = self._collect_all_unsatisfied(missing_skills, candidate_lower)

        logger.info(
            "Roadmap: %d missing skills expanded to %d unsatisfied nodes",
            len(missing_skills), len(all_unsatisfied),
        )

        # Step 2: Strict topological sort over the full unsatisfied set
        ordered_skills = self._topological_sort(all_unsatisfied, candidate_lower)

        # Step 3: Calculate dynamic duration from the full set
        total_weeks, gap_category = self._calculate_duration(ordered_skills)

        # Step 4: Build weekly plan
        weekly_plan = self._build_weekly_plan(ordered_skills, total_weeks)

        # Step 5: Milestones
        milestones = self._build_milestones(weekly_plan, target_role, total_weeks)

        # Step 6: Hallucination check — allow KB skills too (injected prereqs)
        allowed = (
            set(retrieved_role_skills)
            | set(missing_skills)
            | set(candidate_skills)
            | set(SKILL_KB.keys())
        )
        hallucinated = self._validate_grounding(weekly_plan, allowed)

        if hallucinated:
            logger.warning("Roadmap hallucination detected: %s", hallucinated)

        # Step 7: Certification recommendations
        cert_recs = []
        for c in certifications:
            if c and c.strip():
                cert_recs.append(c.strip())

        return {
            "target_role": target_role,
            "roadmap_duration": f"{total_weeks} weeks",
            "gap_category": gap_category,
            "total_skills_to_learn": len(all_unsatisfied),
            "weekly_plan": weekly_plan,
            "milestones": milestones,
            "recommended_certifications": cert_recs,
            "hallucination_check": "PASSED" if not hallucinated else f"FAILED: {hallucinated}",
        }

