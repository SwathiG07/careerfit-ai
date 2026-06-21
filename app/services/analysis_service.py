"""
CareerFit AI — Analysis Service (Orchestrator)

Coordinates the full analysis pipeline:
  1. Fetch resume from DB
  2. Generate JD embedding
  3. Calculate semantic similarity score
  4. Extract matched skills
  5. Detect skill gaps (Gemini)
  6. Generate 90-day learning roadmap (Gemini)
  7. Persist all results to DB
"""

import logging
import re
import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import AnalysisStatus
from app.repositories.analysis_repository import AnalysisRepository
from app.repositories.resume_repository import ResumeRepository
from app.services.embedding_service import EmbeddingService
from app.services.matching_service import MatchingService
from app.services.retrieval_engine import RoleRetrievalEngine
from app.services.skill_gap_engine import SkillGapEngine
from app.services.grounded_analysis_engine import GroundedAnalysisEngine
from app.services.explainability_engine import ExplainabilityEngine
from app.services.roadmap_engine import RoadmapEngine
from app.services.roadmap_validator import RoadmapValidator
from app.schemas.analysis import AnalysisResponse, SkillGap, LearningRoadmap, RoadmapWeek

logger = logging.getLogger(__name__)


class AnalysisService:
    """
    Orchestrator service for the full analysis pipeline.

    Implements the Service Layer Pattern — all business logic lives
    here, keeping routers thin and repositories focused on data access.
    """

    def __init__(
        self,
        db: AsyncSession,
        embedding_service: EmbeddingService,
        matching_service: MatchingService,
        role_retrieval_engine: RoleRetrievalEngine,
        skill_gap_engine: SkillGapEngine,
        grounded_analysis_engine: GroundedAnalysisEngine,
        explainability_engine: ExplainabilityEngine,
        roadmap_engine: RoadmapEngine,
        roadmap_validator: RoadmapValidator,
        resource_engine = None,
    ) -> None:
        self.db = db
        self.resume_repo = ResumeRepository(db)
        self.analysis_repo = AnalysisRepository(db)
        self.embedding_service = embedding_service
        self.matching_service = matching_service
        self.role_retrieval_engine = role_retrieval_engine
        self.skill_gap_engine = skill_gap_engine
        self.grounded_analysis_engine = grounded_analysis_engine
        self.explainability_engine = explainability_engine
        self.roadmap_engine = roadmap_engine
        self.roadmap_validator = roadmap_validator
        self.resource_engine = resource_engine

    async def run_analysis(
        self,
        resume_id: uuid.UUID,
        job_description: str,
        analysis_mode: str = "job_description",
        roadmap_duration: int = 90,
    ) -> AnalysisResponse:
        """
        Execute the full resume analysis pipeline.

        Args:
            resume_id: UUID of the resume to analyze.
            job_description: Job description text or career goal.
            analysis_mode: 'job_description' or 'career_goal'.
            roadmap_duration: Custom duration for roadmap.

        Returns:
            Completed AnalysisResponse with all results.

        Raises:
            ValueError: If resume is not found.
        """
        # ── Step 1: Fetch Resume ──────────────────────────────
        resume = await self.resume_repo.get_by_id(resume_id)
        if resume is None:
            raise ValueError(f"Resume {resume_id} not found.")

        # ── Step 2: Create Analysis Record (PENDING) ──────────
        analysis = await self.analysis_repo.create(
            resume_id=resume.id,
            candidate_id=resume.candidate_id,
            job_description=job_description,
            analysis_mode=analysis_mode,
            status=AnalysisStatus.PROCESSING,
        )
        logger.info("Analysis %s created (PROCESSING)", analysis.id)

        try:
            # ── Step 3: Generate JD Embedding ─────────────────
            logger.info("Generating JD embedding...")
            jd_embedding = await self.embedding_service.generate_embedding(
                job_description
            )

            # ── Step 4: Ensure Resume Has Embedding ───────────
            resume_embedding = resume.embedding
            if resume_embedding is None:
                logger.info("Resume has no embedding, generating now...")
                resume_embedding = await self.embedding_service.generate_embedding(
                    resume.raw_text
                )
                await self.resume_repo.update_embedding(resume.id, resume_embedding)

            # ── Step 5: Extract Required Skills from JD ───────
            logger.info("Extracting required skills from knowledge base...")
            parsed_data = resume.parsed_data or {}
            resume_skills = parsed_data.get("skills", [])
            
            # Extract skill names if they are dicts (from the new parser) or strings (legacy)
            resume_skills_flat = []
            for s in resume_skills:
                if isinstance(s, dict):
                    resume_skills_flat.append(s.get("skill", ""))
                else:
                    resume_skills_flat.append(s)

            # Role Retrieval Engine
            if analysis_mode == "career_goal":
                retrieved_roles = self.role_retrieval_engine.search_career_goal(job_description, top_k=1)
            else:
                retrieved_roles = self.role_retrieval_engine.search_job_description(job_description, top_k=1)
            
            if not retrieved_roles:
                raise ValueError("No matching roles found in the knowledge base.")
            
            target_role_data = retrieved_roles[0]
            target_role = target_role_data.get("role_name", "Unknown Role")
            retrieved_role_skills_str = target_role_data.get("skills", "")
            
            # FALLBACK: If the DB returned 0 skills for some reason (e.g., custom role or malformed row), 
            # we must fallback to some common technical baseline to prevent "0 skills required" bug.
            if not retrieved_role_skills_str.strip():
                logger.warning(f"Role {target_role} returned 0 skills from DB! Using fallback skills.")
                retrieved_role_skills_str = "Python, SQL, Cloud Computing, System Design, Data Analysis, Software Engineering"
                
            retrieved_certs_str = target_role_data.get("certifications", "")

            # ── Step 6: Match and Calculate Exact Score (Skill Gap Engine) ───────
            gap_analysis = self.skill_gap_engine.analyze_single_role(
                candidate_skills=resume_skills_flat,
                role=target_role_data
            )
            similarity_score = gap_analysis.get("match_score", 0.0)
            matched_skills = gap_analysis.get("matched_skills", [])
            missing_skills = gap_analysis.get("missing_skills", [])

            logger.info("Exact Match Score: %.2f%%", similarity_score)

            # ── Step 7: Grounded Analysis Engine ───────────────────────
            grounded_data = {
                "candidate_skills": resume_skills_flat,
                "target_role": target_role,
                "match_score": similarity_score,
                "matched_skills": matched_skills,
                "missing_skills": missing_skills,
                "retrieved_role_skills": [s.strip() for s in retrieved_role_skills_str.split(",") if s.strip()],
                "retrieved_certifications": [c.strip() for c in retrieved_certs_str.split(",") if c.strip()]
            }
            grounded_analysis_result = await self.grounded_analysis_engine.generate_analysis(grounded_data)

            # ── Step 8: Generate Learning Roadmap ────────────
            logger.info("Generating %d-day learning roadmap...", roadmap_duration)
            roadmap_data = {
                "target_role": target_role,
                "candidate_skills": resume_skills_flat,
                "retrieved_role_skills": grounded_data["retrieved_role_skills"],
                "missing_skills": missing_skills,
                "certifications": grounded_data["retrieved_certifications"]
            }
            roadmap_result = self.roadmap_engine.generate_roadmap(roadmap_data)

            # ── Step 9: Roadmap Validation ────────────
            roadmap_validation = self.roadmap_validator.validate_roadmap(
                roadmap=roadmap_result,
                candidate_skills=resume_skills_flat,
                retrieved_skills=grounded_data["retrieved_role_skills"]
            )

            # ── Step 10: Explainability Engine ────────────
            explainability_data = {
                "target_role": target_role,
                "similarity_score": similarity_score,
                "match_score": similarity_score,
                "candidate_skills": resume_skills_flat,
                "matched_skills": matched_skills,
                "missing_skills": missing_skills,
                "roadmap_skills": [s for wp in roadmap_result.get("weekly_plan", []) for s in wp.get("skills", [])],
                "certifications": grounded_data["retrieved_certifications"]
            }
            explainability_result = await self.explainability_engine.generate_full_explanation(explainability_data)

            # ── Step 11: Format Outputs for AnalysisResponse ────────────
            gap_explanations = {
                gap.get("skill", "").lower(): gap.get("reason", "") 
                for gap in grounded_analysis_result.get("analysis", {}).get("skill_gap_explanation", [])
            }
            
            skill_gaps = []
            for skill in missing_skills:
                resources = self.resource_engine.get_resources_for_skill(skill) if self.resource_engine else {}
                skill_gaps.append({
                    "skill": skill,
                    "priority": "high",
                    "description": gap_explanations.get(skill.lower(), "Required for this role."),
                    "resources": resources
                })

            weekly_plan = roadmap_result.get("weekly_plan", [])
            weeks = []
            for wp in weekly_plan:
                week_skills = wp.get("skills", [])
                week_resources = {}
                if self.resource_engine:
                    for s in week_skills:
                        week_resources[s] = self.resource_engine.get_resources_for_skill(s)
                
                weeks.append({
                    "week": wp.get("week", 1),
                    "focus": wp.get("focus", ""),
                    "tasks": [f"Learn {s}" for s in week_skills],
                    "resources": week_resources,
                    "milestone": ""
                })
            
            learning_roadmap = {
                "title": f"{roadmap_result.get('roadmap_duration', '90 days')} Learning Roadmap for {target_role}",
                "summary": grounded_analysis_result.get("analysis", {}).get("career_readiness_assessment", {}).get("summary", ""),
                "duration_days": roadmap_duration,
                "weeks": weeks
            }

            match_breakdown = explainability_result

            # ── Step 10: Persist Results ──────────────────────
            updated = await self.analysis_repo.update_results(
                analysis_id=analysis.id,
                similarity_score=similarity_score,
                match_breakdown=match_breakdown,
                skill_gaps=skill_gaps,
                learning_roadmap=learning_roadmap,
                matched_skills=matched_skills,
                jd_embedding=jd_embedding,
                status=AnalysisStatus.COMPLETED,
            )

            if updated is None:
                raise RuntimeError(f"Analysis {analysis.id} could not be updated.")

            logger.info(
                "Analysis %s COMPLETED — score=%.2f%%, gaps=%d",
                analysis.id,
                similarity_score,
                len(skill_gaps),
            )

            return self._to_response(updated)

        except Exception as e:
            logger.error("Analysis %s FAILED: %s", analysis.id, e, exc_info=True)
            await self.analysis_repo.update_status(
                analysis.id, AnalysisStatus.FAILED
            )
            raise

    async def get_analysis(self, analysis_id: uuid.UUID) -> AnalysisResponse | None:
        """
        Retrieve an existing analysis by ID.

        Args:
            analysis_id: UUID of the analysis.

        Returns:
            AnalysisResponse if found, None otherwise.
        """
        analysis = await self.analysis_repo.get_by_id(analysis_id)
        if analysis is None:
            return None
        return self._to_response(analysis)

    async def get_candidate_analyses(
        self, candidate_id: uuid.UUID
    ) -> list[AnalysisResponse]:
        """
        Retrieve all analyses for a candidate.

        Args:
            candidate_id: UUID of the candidate.

        Returns:
            List of AnalysisResponse objects.
        """
        analyses = await self.analysis_repo.get_by_candidate_id(candidate_id)
        return [self._to_response(a) for a in analyses]

    @staticmethod
    def _extract_job_title(job_description: str) -> str:
        """
        Attempt to extract the job title from the first lines of a JD.

        Args:
            job_description: Raw JD text.

        Returns:
            Extracted job title or generic fallback.
        """
        lines = [ln.strip() for ln in job_description.splitlines() if ln.strip()]
        if lines:
            first = lines[0]
            if len(first) < 100 and len(first.split()) <= 8:
                return first
        return "the target role"

    @staticmethod
    def _to_response(analysis: Any) -> AnalysisResponse:
        """Convert an Analysis ORM object to an AnalysisResponse schema."""
        # Deserialize skill_gaps list
        raw_gaps = analysis.skill_gaps or []
        skill_gaps = [
            SkillGap(
                skill=g.get("skill", ""),
                priority=g.get("priority", "medium"),
                description=g.get("description", ""),
                resources=g.get("resources", []),
            )
            for g in raw_gaps
            if isinstance(g, dict)
        ]

        # Deserialize learning_roadmap
        raw_roadmap = analysis.learning_roadmap or {}
        weeks_data = raw_roadmap.get("weeks", [])
        roadmap_weeks = [
            RoadmapWeek(
                week=w.get("week", i + 1),
                focus=w.get("focus", ""),
                tasks=w.get("tasks", []),
                resources=w.get("resources", []),
                milestone=w.get("milestone", ""),
            )
            for i, w in enumerate(weeks_data)
            if isinstance(w, dict)
        ]
        learning_roadmap = LearningRoadmap(
            title=raw_roadmap.get("title", ""),
            summary=raw_roadmap.get("summary", ""),
            duration_days=raw_roadmap.get("duration_days", 90),
            weeks=roadmap_weeks,
        )

        return AnalysisResponse(
            id=analysis.id,
            resume_id=analysis.resume_id,
            candidate_id=analysis.candidate_id,
            analysis_mode=getattr(analysis, "analysis_mode", "job_description"),
            job_description=analysis.job_description,
            similarity_score=analysis.similarity_score,
            match_breakdown=getattr(analysis, "match_breakdown", None),
            skill_gaps=skill_gaps,
            learning_roadmap=learning_roadmap,
            matched_skills=analysis.matched_skills or [],
            status=analysis.status,
            created_at=analysis.created_at,
        )
