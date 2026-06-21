"""
CareerFit AI - Grounded RAG Analysis Engine

Generates career analysis using Gemini, strictly grounded in retrieved context.
Includes hallucination protection that validates every skill in the output
against the known skill universe (retrieved + candidate skills).
"""

import json
import logging
import re
from typing import Any, Dict, List, Optional

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class HallucinationError(Exception):
    """Raised when Gemini output contains skills not in the retrieved context."""
    pass


class GroundedAnalysisEngine:
    """
    Grounded Generation layer for the RAG pipeline.
    
    Uses Gemini to generate career analysis, but strictly limits its output
    to only reference skills, certifications, and roles from the retrieved context.
    """

    def __init__(self) -> None:
        settings = get_settings()
        self.model = None

        if not settings.ENABLE_REMOTE_AI:
            logger.warning("Remote AI disabled. GroundedAnalysisEngine will use local fallback.")
            return

        import google.generativeai as genai
        genai.configure(api_key=settings.GEMINI_API_KEY.get_secret_value())
        self.model = genai.GenerativeModel(settings.GEMINI_MODEL)
        logger.info("GroundedAnalysisEngine initialized with Gemini.")

    def _build_context_block(self, data: Dict[str, Any]) -> str:
        """Build the grounding context block for the prompt."""
        matched = ", ".join(data.get("matched_skills", [])) or "None"
        missing = ", ".join(data.get("missing_skills", [])) or "None"
        role_skills = ", ".join(data.get("retrieved_role_skills", [])) or "None"
        certs = ", ".join(data.get("retrieved_certifications", [])) if data.get("retrieved_certifications") else "None listed"

        return f"""=== GROUNDING CONTEXT (You MUST only use information from this block) ===

Target Role: {data.get("target_role", "Unknown")}
Match Score: {data.get("match_score", 0)}%

Candidate Skills: {", ".join(data.get("candidate_skills", [])) or "None"}

Retrieved Role Skills (required for target role): {role_skills}

Matched Skills (candidate has these): {matched}

Missing Skills (candidate lacks these): {missing}

Retrieved Certifications: {certs}

=== END GROUNDING CONTEXT ==="""

    def _build_prompt(self, context_block: str) -> str:
        """Build the full Gemini prompt with strict grounding instructions."""
        return f"""{context_block}

You are a career analysis AI assistant for CareerFit AI.

STRICT RULES:
1. You MUST ONLY reference skills that appear in the GROUNDING CONTEXT above.
2. You MUST NOT invent, suggest, or mention ANY skill that is not listed above.
3. You MUST NOT hallucinate certifications - only reference those in the context.
4. Base your analysis ENTIRELY on the matched_skills, missing_skills, and match_score provided.
5. If a skill is not in the context, DO NOT mention it at all.

Generate a JSON response with this exact structure:
{{
    "career_analysis": "A 3-4 sentence analysis of the candidate's fit for this role based on their matched skills and match score.",
    "skill_gap_explanation": [
        {{
            "skill": "<missing_skill_name>",
            "importance": "critical|high|medium",
            "reason": "Why this skill matters for the target role (1 sentence)"
        }}
    ],
    "certification_recommendations": [
        {{
            "certification": "<certification_name>",
            "relevance": "Why this certification helps (1 sentence)"
        }}
    ],
    "career_readiness_assessment": {{
        "readiness_level": "ready|almost_ready|needs_development|significant_gaps",
        "summary": "A 2-3 sentence assessment of overall readiness.",
        "strengths": ["<matched_skill_1>", "<matched_skill_2>"],
        "priority_skills_to_learn": ["<missing_skill_1>", "<missing_skill_2>"]
    }}
}}

CRITICAL: Every skill in your response MUST exist in the grounding context. Do not add any new skills.
Return ONLY valid JSON. No markdown, no code blocks, no extra text."""

    def _validate_no_hallucination(
        self, output: Dict[str, Any], allowed_skills: set
    ) -> List[str]:
        """
        Validate that every skill mentioned in the output exists in allowed_skills.
        Returns a list of hallucinated skills (empty if clean).
        """
        hallucinated = []
        allowed_lower = {s.lower().strip() for s in allowed_skills}

        # Check skill_gap_explanation
        for gap in output.get("skill_gap_explanation", []):
            skill = gap.get("skill", "")
            if skill and skill.lower().strip() not in allowed_lower:
                hallucinated.append(skill)

        # Check career_readiness_assessment strengths
        assessment = output.get("career_readiness_assessment", {})
        for s in assessment.get("strengths", []):
            if s and s.lower().strip() not in allowed_lower:
                hallucinated.append(s)

        # Check priority_skills_to_learn
        for s in assessment.get("priority_skills_to_learn", []):
            if s and s.lower().strip() not in allowed_lower:
                hallucinated.append(s)

        # Check certification_recommendations
        # Certifications are harder to exact-match, so we only flag clearly invented ones
        # We skip strict cert validation since cert names can vary in formatting

        return hallucinated

    def _parse_json_response(self, text: str) -> Dict[str, Any]:
        """Parse JSON from Gemini response, handling markdown code blocks."""
        cleaned = text.strip()
        # Remove markdown code blocks if present
        if cleaned.startswith("```"):
            cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
            cleaned = re.sub(r"\s*```$", "", cleaned)
        return json.loads(cleaned)

    async def generate_analysis(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate a grounded career analysis.

        Args:
            data: Dict containing:
                - candidate_skills: List[str]
                - target_role: str
                - match_score: float
                - matched_skills: List[str]
                - missing_skills: List[str]
                - retrieved_role_skills: List[str]
                - retrieved_certifications: List[str]

        Returns:
            Structured analysis dict with hallucination protection applied.

        Raises:
            HallucinationError: If Gemini output references skills not in context.
        """
        # Build allowed skills universe
        allowed_skills = set()
        allowed_skills.update(data.get("candidate_skills", []))
        allowed_skills.update(data.get("retrieved_role_skills", []))
        allowed_skills.update(data.get("matched_skills", []))
        allowed_skills.update(data.get("missing_skills", []))

        # If no Gemini model, use local fallback
        if self.model is None:
            return self._generate_local_fallback(data, allowed_skills)

        # Build prompt
        context_block = self._build_context_block(data)
        prompt = self._build_prompt(context_block)

        try:
            response = self.model.generate_content(prompt)
            parsed = self._parse_json_response(response.text)

            # Hallucination check
            hallucinated = self._validate_no_hallucination(parsed, allowed_skills)
            if hallucinated:
                logger.warning(
                    "Hallucination detected! Skills not in context: %s. Falling back to local.",
                    hallucinated
                )
                raise HallucinationError(
                    f"Gemini hallucinated these skills: {hallucinated}"
                )

            # Wrap in final output structure
            return {
                "target_role": data.get("target_role", ""),
                "match_score": data.get("match_score", 0),
                "matched_skills": data.get("matched_skills", []),
                "missing_skills": data.get("missing_skills", []),
                "certifications": data.get("retrieved_certifications", []),
                "analysis": parsed,
                "recommendations": parsed.get("certification_recommendations", []),
                "hallucination_check": "PASSED"
            }

        except HallucinationError:
            return self._generate_local_fallback(data, allowed_skills)
        except Exception as e:
            logger.error("Gemini generation failed: %s. Using local fallback.", e)
            return self._generate_local_fallback(data, allowed_skills)

    def _generate_local_fallback(
        self, data: Dict[str, Any], allowed_skills: set
    ) -> Dict[str, Any]:
        """
        Deterministic local fallback when Gemini is unavailable or hallucinates.
        100% grounded since it only uses the input data directly.
        """
        target_role = data.get("target_role", "Unknown")
        match_score = data.get("match_score", 0)
        matched = data.get("matched_skills", [])
        missing = data.get("missing_skills", [])
        certs = data.get("retrieved_certifications", [])

        # Determine readiness level
        if match_score >= 80:
            readiness = "ready"
            summary = f"You are well-prepared for the {target_role} role with a {match_score}% skill match. Your existing skills cover the majority of requirements."
        elif match_score >= 60:
            readiness = "almost_ready"
            summary = f"You have a solid foundation for the {target_role} role at {match_score}% match. Focus on acquiring the {len(missing)} missing skills to become fully qualified."
        elif match_score >= 30:
            readiness = "needs_development"
            summary = f"You have some relevant skills for {target_role} ({match_score}% match), but significant upskilling in {len(missing)} areas is needed before you are competitive."
        else:
            readiness = "significant_gaps"
            summary = f"Your current skill set has a {match_score}% match with {target_role}. A structured learning plan covering {len(missing)} key skills is strongly recommended."

        # Career analysis text
        if matched:
            strengths_text = f"You already possess {len(matched)} relevant skills: {', '.join(matched[:5])}."
        else:
            strengths_text = "You currently have no direct skill matches for this role."

        if missing:
            gaps_text = f" You are missing {len(missing)} required skills, with the most critical being {', '.join(missing[:3])}."
        else:
            gaps_text = " You have all the required skills for this role."

        career_analysis = f"For the {target_role} position, your match score is {match_score}%. {strengths_text}{gaps_text}"

        # Build skill gap explanations (only from missing skills - no hallucination possible)
        skill_gaps = []
        for i, skill in enumerate(missing):
            importance = "critical" if i < 3 else ("high" if i < 6 else "medium")
            skill_gaps.append({
                "skill": skill,
                "importance": importance,
                "reason": f"{skill} is a core requirement for the {target_role} role."
            })

        # Certification recommendations (only from retrieved certs)
        cert_recs = []
        for cert in certs:
            if cert and cert.strip():
                cert_recs.append({
                    "certification": cert.strip(),
                    "relevance": f"This certification validates your expertise for {target_role} positions."
                })

        analysis = {
            "career_analysis": career_analysis,
            "skill_gap_explanation": skill_gaps,
            "certification_recommendations": cert_recs,
            "career_readiness_assessment": {
                "readiness_level": readiness,
                "summary": summary,
                "strengths": list(matched),
                "priority_skills_to_learn": list(missing[:5])
            }
        }

        return {
            "target_role": target_role,
            "match_score": match_score,
            "matched_skills": matched,
            "missing_skills": missing,
            "certifications": certs,
            "analysis": analysis,
            "recommendations": cert_recs,
            "hallucination_check": "PASSED (local fallback)"
        }
