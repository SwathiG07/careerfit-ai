import json
import logging
import random
from typing import Any, Dict, List

from app.core.config import get_settings
from app.schemas.interview import (
    InterviewSetupResponse,
    GeneratedQuestion,
    AnswerEvaluation,
    InterviewReportResponse,
    QAPair,
    ReadinessBreakdown
)
from app.services.retrieval_engine import RoleRetrievalEngine
from app.services.interview_bank import get_bank_questions
from app.services.llm_service import LLMService, LLMProviderError

logger = logging.getLogger(__name__)

GEMINI_RECOVERABLE_ERRORS = ()
def _is_gemini_failure(exc: Exception) -> bool:
    return False


class InterviewEngine:
    def __init__(self, retrieval_engine: RoleRetrievalEngine):
        self.retrieval_engine = retrieval_engine
        self.llm = LLMService()

    # ─── SETUP ───────────────────────────────────────────────────

    async def generate_interview_setup(
        self, 
        parsed_resume: Dict[str, Any], 
        target_role: str, 
        difficulty: str,
        num_questions: int,
        gap_analysis: Dict[str, Any] = None,
        studio_analysis: Dict[str, Any] = None
    ) -> InterviewSetupResponse:
        # Try LLM first
        try:
            return await self._setup_with_llm(
                parsed_resume, target_role, difficulty,
                num_questions, gap_analysis, studio_analysis
            )
        except LLMProviderError as e:
            logger.warning("LLM providers failed during setup, using local fallback: %s", e)
        except Exception as e:
            logger.error("Unexpected error during setup, using local fallback: %s", e, exc_info=True)

        # Local fallback
        logger.info("Running Interview setup in local fallback mode.")
        return self._setup_local_fallback(parsed_resume, target_role, difficulty, num_questions, gap_analysis)

    async def _setup_with_llm(self, parsed_resume, target_role, difficulty, num_questions, gap_analysis, studio_analysis) -> InterviewSetupResponse:
        bank_questions = get_bank_questions(target_role, difficulty)
        bank_context = ""
        if bank_questions:
            bank_context = "Suggested baseline questions for this role:\n" + "\n".join([f"- {q}" for q in bank_questions])

        prompt = f"""You are an expert technical interviewer preparing an interview for a candidate.
Target Role: {target_role}
Difficulty: {difficulty}

Candidate Resume:
{json.dumps(parsed_resume, indent=2)}

Candidate Skill Gaps:
{json.dumps(gap_analysis, indent=2) if gap_analysis else "Not provided."}

Resume Studio Feedback (Weaknesses/Keywords):
{json.dumps(studio_analysis, indent=2) if studio_analysis else "Not provided."}

{bank_context}

Your Task:
1. Calculate a Readiness Score (0-100) based on the resume's match for the target role. Adjust this down for higher difficulty levels.
2. Generate exactly {num_questions} interview questions tailored to the candidate's resume, missing skills, and the target role.
3. **Strict Difficulty Tuning ({difficulty})**:
   - Beginner: Focus ONLY on fundamental concepts, definitions, and basic syntax. Do NOT ask about system design or complex scenarios.
   - Intermediate: Focus ONLY on practical, scenario-based problem solving and debugging. Avoid basic definitions and avoid high-level architecture.
   - Advanced: Focus ONLY on high-level architecture, system design, scalability, and technical leadership. Do NOT ask basic definitions or simple scenario questions.
4. **Diversity**: Ensure questions cover a mix of Technical, Behavioral, Situational, and Culture Fit.

Return ONLY a valid JSON object matching this EXACT schema:
{{
  "readiness_score": <int 0-100>,
  "readiness_breakdown": {{
    "technical_skills": <int 0-100>,
    "projects": <int 0-100>,
    "resume_quality": <int 0-100>,
    "missing_skills": <int 0-100>,
    "certifications": <int 0-100>
  }},
  "questions": [
    {{
      "question_text": "<string>",
      "focus_area": "<string (e.g. Missing Skill, Resume Experience, Fundamentals)>",
      "expected_concepts": ["<string>"],
      "suggested_answer": "<string (an ideal 2-3 sentence answer)>"
    }}
  ]
}}
"""
        data = await self.llm.generate_json(prompt)
        return InterviewSetupResponse(**data)

    def _setup_local_fallback(self, parsed_resume, target_role, difficulty, num_questions, gap_analysis) -> InterviewSetupResponse:
        """Generate questions from the local interview bank + role KB."""
        # Get bank questions
        bank_qs = get_bank_questions(target_role, difficulty)
        
        # If bank doesn't cover this role, generate generic questions from the KB
        if not bank_qs:
            search_results = self.retrieval_engine.search_career_goal(goal_query=target_role, top_k=1)
            role_skills_raw = ""
            if search_results and len(search_results) > 0:
                role_skills_raw = str(search_results[0].get("skills", ""))
            role_skills = [s.strip() for s in role_skills_raw.split(",") if s.strip()][:5]
            bank_qs = [f"Explain your experience with {skill}." for skill in role_skills]
            if not bank_qs:
                bank_qs = [
                    f"Tell me about your background and why you're interested in becoming a {target_role}.",
                    f"What technical skills do you consider most important for a {target_role}?",
                    f"Describe a challenging project you've worked on.",
                ]

        # Select up to num_questions
        selected = bank_qs[:num_questions]
        while len(selected) < num_questions and bank_qs:
            selected.append(random.choice(bank_qs))

        questions = []
        for q_text in selected:
            questions.append(GeneratedQuestion(
                question_text=q_text,
                focus_area="Fundamentals",
                expected_concepts=["Relevant technical knowledge", "Clear communication"],
                suggested_answer="(AI-powered suggested answers unavailable — local mode)"
            ))

        # Heuristic readiness
        resume_skills = parsed_resume.get("skills", [])
        skill_count = len(resume_skills) if isinstance(resume_skills, list) else 0
        project_count = len(parsed_resume.get("projects", []))
        base_score = min(90, 30 + skill_count * 5 + project_count * 10)
        if difficulty == "Advanced":
            base_score = max(20, base_score - 20)
        elif difficulty == "Beginner":
            base_score = min(95, base_score + 10)

        return InterviewSetupResponse(
            readiness_score=base_score,
            readiness_breakdown=ReadinessBreakdown(
                technical_skills=min(100, skill_count * 10),
                projects=min(100, project_count * 25),
                resume_quality=50,
                missing_skills=max(10, 100 - skill_count * 8),
                certifications=30
            ),
            questions=questions
        )

    # ─── EVALUATE ────────────────────────────────────────────────

    async def evaluate_answer(
        self,
        question: str,
        candidate_answer: str,
        expected_concepts: List[str],
        difficulty: str
    ) -> AnswerEvaluation:
        try:
            return await self._evaluate_with_llm(question, candidate_answer, expected_concepts, difficulty)
        except LLMProviderError as e:
            logger.warning("LLM providers failed during evaluation, using local fallback: %s", e)
        except Exception as e:
            logger.error("Unexpected error during evaluation, using local fallback: %s", e, exc_info=True)

        return self._evaluate_local_fallback(candidate_answer, expected_concepts)

    async def _evaluate_with_llm(self, question, candidate_answer, expected_concepts, difficulty) -> AnswerEvaluation:
        prompt = f"""You are evaluating an interview candidate's answer.
Difficulty Level: {difficulty}
Question: {question}
Expected Concepts: {', '.join(expected_concepts)}

Candidate's Answer: {candidate_answer}

Task:
Evaluate the answer across 4 dimensions (0-10 scale), provide overall score (0-100), actionable feedback, and optionally a relevant follow-up question if they missed something or you want to probe deeper.

Return ONLY a valid JSON object:
{{
  "technical_accuracy": <int 0-10>,
  "communication": <int 0-10>,
  "completeness": <int 0-10>,
  "problem_solving": <int 0-10>,
  "overall_score": <int 0-100>,
  "feedback": "<string: actionable feedback and exactly how they should have answered>",
  "follow_up_question": "<string: a relevant follow-up question probing deeper into their weak points, or null if answer was perfect>"
}}
"""
        data = await self.llm.generate_json(prompt)
        return AnswerEvaluation(**data)

    def _evaluate_local_fallback(self, candidate_answer: str, expected_concepts: List[str]) -> AnswerEvaluation:
        """Heuristic evaluation based on answer length and keyword matching."""
        answer_lower = candidate_answer.lower()
        word_count = len(candidate_answer.split())

        # Check concept coverage
        concepts_found = sum(1 for c in expected_concepts if c.lower() in answer_lower)
        concept_ratio = concepts_found / max(len(expected_concepts), 1)

        # Heuristic scores
        completeness = min(10, max(2, int(concept_ratio * 10)))
        communication = min(10, max(3, word_count // 15))
        technical = min(10, max(2, int(concept_ratio * 8) + (2 if word_count > 30 else 0)))
        problem_solving = min(10, max(2, completeness - 1))
        overall = int((technical + communication + completeness + problem_solving) * 2.5)

        feedback = "Local evaluation mode (AI quota unavailable). "
        if concept_ratio > 0.6:
            feedback += "Your answer covers key concepts well."
        elif concept_ratio > 0.3:
            feedback += "Your answer partially covers expected concepts. Try to elaborate more."
        else:
            feedback += "Your answer could benefit from more detail on the expected topics."

        return AnswerEvaluation(
            technical_accuracy=technical,
            communication=communication,
            completeness=completeness,
            problem_solving=problem_solving,
            overall_score=overall,
            feedback=feedback,
            follow_up_question=None
        )

    # ─── REPORT ──────────────────────────────────────────────────

    async def generate_final_report(
        self,
        target_role: str,
        difficulty: str,
        transcript: List[QAPair],
        overall_readiness: int
    ) -> InterviewReportResponse:
        try:
            return await self._report_with_llm(target_role, difficulty, transcript, overall_readiness)
        except LLMProviderError as e:
            logger.warning("LLM providers failed during report, using local fallback: %s", e)
        except Exception as e:
            logger.error("Unexpected error during report, using local fallback: %s", e, exc_info=True)

        return self._report_local_fallback(target_role, difficulty, transcript, overall_readiness)

    async def _report_with_llm(self, target_role, difficulty, transcript, overall_readiness) -> InterviewReportResponse:
        t_text = ""
        avg_score = 0
        evaluated_count = 0
        for i, qa in enumerate(transcript):
            t_text += f"\nQ{i+1}: {qa.question}\nA: {qa.answer}\n"
            if qa.evaluation:
                t_text += f"Score: {qa.evaluation.overall_score}/100\n"
                avg_score += qa.evaluation.overall_score
                evaluated_count += 1
        if evaluated_count > 0:
            avg_score = int(avg_score / evaluated_count)

        prompt = f"""You are the lead interviewer writing a final debrief report.
Target Role: {target_role}
Difficulty: {difficulty}
Initial Resume Readiness Score: {overall_readiness}/100
Average Interview Score: {avg_score}/100

Interview Transcript:
{t_text}

Task:
Based on their performance in the interview, define their strong areas, weak areas, and a recommended learning focus. Also adjust their final readiness score.

Return ONLY a valid JSON object matching this EXACT schema:
{{
  "total_questions": {len(transcript)},
  "average_score": {avg_score},
  "weak_areas": ["<string>"],
  "strong_areas": ["<string>"],
  "recommended_learning_focus": "<string>",
  "final_readiness_score": <int 0-100>
}}
"""
        data = await self.llm.generate_json(prompt)
        return InterviewReportResponse(**data)

    def _report_local_fallback(self, target_role, difficulty, transcript, overall_readiness) -> InterviewReportResponse:
        """Generate a final report from transcript data without AI."""
        avg_score = 0
        evaluated_count = 0
        strong = set()
        weak = set()

        for qa in transcript:
            if qa.evaluation:
                avg_score += qa.evaluation.overall_score
                evaluated_count += 1
                if qa.evaluation.overall_score >= 60:
                    strong.add(qa.question[:60])
                else:
                    weak.add(qa.question[:60])

        if evaluated_count > 0:
            avg_score = int(avg_score / evaluated_count)

        final_score = int((overall_readiness * 0.4) + (avg_score * 0.6)) if evaluated_count > 0 else overall_readiness

        return InterviewReportResponse(
            total_questions=len(transcript),
            average_score=avg_score,
            weak_areas=list(weak)[:5] if weak else [f"Review core {target_role} concepts"],
            strong_areas=list(strong)[:5] if strong else ["Interview completed"],
            recommended_learning_focus=f"Focus on strengthening {target_role} fundamentals and practicing technical communication.",
            final_readiness_score=final_score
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
