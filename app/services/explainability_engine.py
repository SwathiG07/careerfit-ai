"""
Explainability Engine

Provides transparent reasoning for metrics, recommendations, and roadmap generation.
Uses a hybrid approach of deterministic math/KB logic and strictly grounded LLM summaries.
"""

import json
import logging
import re
from typing import Any, Dict, List

from app.core.config import get_settings
from app.services.roadmap_validator import SKILL_KB, normalize_kb_skill

logger = logging.getLogger(__name__)


class HallucinationError(Exception):
    pass


class ExplainabilityEngine:
    """Centralized service for generating transparent explanations."""

    def __init__(self):
        settings = get_settings()
        self.kb = SKILL_KB
        
        if not settings.ENABLE_REMOTE_AI:
            self.model = None
            return

        import google.generativeai as genai
        genai.configure(api_key=settings.GEMINI_API_KEY.get_secret_value())
        self.model = genai.GenerativeModel(settings.GEMINI_MODEL)
        logger.info("ExplainabilityEngine initialized with Gemini.")

    # ============================================================
    # 1. Match Score Explanation (Deterministic)
    # ============================================================
    def explain_match_score(
        self, match_score: float, matched_skills: List[str], missing_skills: List[str]
    ) -> Dict[str, Any]:
        """Explain the exact math behind the match score."""
        matched_count = len(matched_skills)
        missing_count = len(missing_skills)
        total_required = matched_count + missing_count
        
        if total_required == 0:
            explanation = "0 matched skills / 0 required skills = 0%"
        else:
            explanation = f"{matched_count} matched skills / {total_required} required skills = {match_score}%"
            
        return {
            "match_score": match_score,
            "matched_skills": matched_skills,
            "missing_skills": missing_skills,
            "explanation": explanation
        }

    # ============================================================
    # 4. Roadmap Explanation (Deterministic)
    # ============================================================
    def explain_roadmap(self, ordered_skills: List[str]) -> List[Dict[str, str]]:
        """Explain the dependency logic behind roadmap ordering using the KB."""
        explanations = []
        
        for skill in ordered_skills:
            norm_skill = normalize_kb_skill(skill)
            kb_entry = self.kb.get(norm_skill)
            
            if kb_entry and kb_entry.get("prerequisites"):
                prereqs = [p.title() for p in kb_entry["prerequisites"]]
                reasoning = kb_entry.get("reasoning", f"Requires foundational knowledge of {', '.join(prereqs)}.")
                
                explanations.append({
                    "skill": skill,
                    "reason": f"Appears after {', '.join(prereqs)} because {reasoning.lower().replace(norm_skill, '', 1).strip(' :') or reasoning}"
                })
            else:
                explanations.append({
                    "skill": skill,
                    "reason": "This is a foundational skill with no direct prerequisites."
                })
                
        return explanations

    # ============================================================
    # 2, 3, 5, 6. Qualitative Explanations (Hybrid LLM + Fallback)
    # ============================================================
    async def generate_full_explanation(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generates the full explainability payload.
        
        Input Schema:
        - target_role: str
        - similarity_score: float
        - match_score: float
        - candidate_skills: List[str]
        - matched_skills: List[str]
        - missing_skills: List[str]
        - roadmap_skills: List[str]
        - certifications: List[str]
        """
        # Deterministic parts
        match_exp = self.explain_match_score(
            data.get("match_score", 0), 
            data.get("matched_skills", []), 
            data.get("missing_skills", [])
        )
        roadmap_exp = self.explain_roadmap(data.get("roadmap_skills", []))
        
        # Hybrid qualitative parts
        qualitative = await self._generate_qualitative(data)
        
        return {
            "role_explanation": qualitative.get("role_explanation", {}),
            "match_explanation": match_exp,
            "skill_gap_explanations": qualitative.get("skill_gap_explanations", []),
            "roadmap_explanations": roadmap_exp,
            "certification_explanations": qualitative.get("certification_explanations", []),
            "readiness_assessment": qualitative.get("readiness_assessment", {})
        }

    async def _generate_qualitative(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Generate the qualitative explanations using LLM or local fallback."""
        if self.model is None:
            return self._generate_local_fallback(data)
            
        prompt = self._build_prompt(data)
        
        try:
            response = self.model.generate_content(prompt)
            parsed = self._parse_json(response.text)
            
            # Hallucination check
            allowed_skills = set(data.get("candidate_skills", [])) | \
                             set(data.get("matched_skills", [])) | \
                             set(data.get("missing_skills", [])) | \
                             set(data.get("roadmap_skills", []))
            
            allowed_certs = set(data.get("certifications", []))
            
            self._validate_no_hallucinations(parsed, allowed_skills, allowed_certs)
            
            return parsed
            
        except HallucinationError as e:
            logger.warning("Explainability Hallucination detected: %s. Using local fallback.", e)
            return self._generate_local_fallback(data)
        except Exception as e:
            logger.error("Explainability LLM generation failed: %s. Using local fallback.", e)
            return self._generate_local_fallback(data)

    def _build_prompt(self, data: Dict[str, Any]) -> str:
        role = data.get("target_role", "Unknown")
        certs = data.get("certifications", [])
        
        return f"""You are the Explainability Engine for CareerFit AI.
Your job is to generate transparent reasoning for why the system made its recommendations.

=== GROUNDING CONTEXT ===
Target Role: {role}
Semantic Similarity Score: {data.get("similarity_score", 0)}
Candidate Skills: {', '.join(data.get("candidate_skills", []))}
Matched Skills: {', '.join(data.get("matched_skills", []))}
Missing Skills: {', '.join(data.get("missing_skills", []))}
Certifications: {', '.join(certs) if certs else 'None'}
=== END CONTEXT ===

STRICT RULES:
1. DO NOT invent any missing skills or certifications. Only explain those listed above.
2. Return ONLY valid JSON matching this exact structure:

{{
  "role_explanation": {{
    "recommended_role": "{role}",
    "similarity_score": {data.get("similarity_score", 0)},
    "reason": "Explain why the candidate's skills align with this role (2 sentences)."
  }},
  "skill_gap_explanations": [
    {{
      "missing_skill": "<Must exactly match an item in Missing Skills>",
      "importance": "Why is this skill required for {role}?",
      "impact": "How learning this improves readiness."
    }}
  ],
  "certification_explanations": [
    {{
      "certification": "<Must exactly match an item in Certifications>",
      "reason": "Why this cert is valuable for {role}."
    }}
  ],
  "readiness_assessment": {{
    "readiness_level": "Beginner|Intermediate|Advanced|Ready",
    "reason": "Overall summary of why they are at this level based on matched vs missing skills."
  }}
}}
"""

    def _parse_json(self, text: str) -> Dict[str, Any]:
        cleaned = text.strip()
        if cleaned.startswith("```"):
            cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
            cleaned = re.sub(r"\s*```$", "", cleaned)
        return json.loads(cleaned)

    def _validate_no_hallucinations(self, parsed: Dict[str, Any], allowed_skills: set, allowed_certs: set) -> None:
        """Throw HallucinationError if ungrounded items are found."""
        allowed_skills_lower = {s.lower() for s in allowed_skills}
        allowed_certs_lower = {c.lower() for c in allowed_certs}
        
        # Check gaps
        for gap in parsed.get("skill_gap_explanations", []):
            skill = gap.get("missing_skill", "")
            if skill and skill.lower() not in allowed_skills_lower:
                raise HallucinationError(f"Hallucinated skill: {skill}")
                
        # Check certs
        for cert in parsed.get("certification_explanations", []):
            c = cert.get("certification", "")
            if c and c.lower() not in allowed_certs_lower:
                raise HallucinationError(f"Hallucinated cert: {c}")

    def _generate_local_fallback(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Deterministic fallback if LLM is unavailable or hallucinates."""
        role = data.get("target_role", "Unknown")
        matched = data.get("matched_skills", [])
        missing = data.get("missing_skills", [])
        certs = data.get("certifications", [])
        match_score = data.get("match_score", 0)
        
        # Role explanation
        reason = f"Recommended because you possess {len(matched)} key skills aligning with the {role} profile."
        
        # Readiness
        if match_score >= 80:
            level = "Ready"
        elif match_score >= 50:
            level = "Advanced"
        elif match_score >= 20:
            level = "Intermediate"
        else:
            level = "Beginner"
            
        readiness_reason = f"You are currently at the {level} level for this role based on your {match_score}% match score."
        
        # Gaps
        gaps = []
        for s in missing:
            gaps.append({
                "missing_skill": s,
                "importance": f"{s} is a standard requirement for {role} positions.",
                "impact": f"Acquiring {s} will directly increase your match score."
            })
            
        # Certs
        cert_exps = []
        for c in certs:
            cert_exps.append({
                "certification": c,
                "reason": f"This certification validates core competencies for {role}."
            })
            
        return {
            "role_explanation": {
                "recommended_role": role,
                "similarity_score": data.get("similarity_score", 0),
                "reason": reason
            },
            "skill_gap_explanations": gaps,
            "certification_explanations": cert_exps,
            "readiness_assessment": {
                "readiness_level": level,
                "reason": readiness_reason
            }
        }
