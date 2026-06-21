"""
Role Discovery Engine

Orchestrator for the "Career Goal Mode".
Takes a natural language query, retrieves relevant roles via semantic search,
and generates personalized explanations linking the query to the roles.
"""

import json
import logging
import re
from typing import Any, Dict, List

from app.core.config import get_settings
from app.services.retrieval_engine import RoleRetrievalEngine

logger = logging.getLogger(__name__)


class RoleDiscoveryEngine:
    """Service to discover and explain roles based on natural language queries."""

    def __init__(self, retrieval_engine: RoleRetrievalEngine = None):
        settings = get_settings()
        self.retrieval_engine = retrieval_engine or RoleRetrievalEngine()
        
        if not settings.ENABLE_REMOTE_AI:
            self.model = None
            return

        import google.generativeai as genai
        genai.configure(api_key=settings.GEMINI_API_KEY.get_secret_value())
        self.model = genai.GenerativeModel(settings.GEMINI_MODEL)
        logger.info("RoleDiscoveryEngine initialized with Gemini.")

    async def discover_roles(self, query: str, top_k: int = 3) -> Dict[str, Any]:
        """
        Execute semantic search for a career goal and generate explanations.
        
        Args:
            query: Natural language career goal (e.g., "I like AI and coding")
            top_k: Number of roles to retrieve
            
        Returns:
            Dict containing the query and the recommended roles.
        """
        # 1. Retrieve roles via ChromaDB
        retrieved_roles = self.retrieval_engine.search_career_goal(query, top_k=top_k)
        
        if not retrieved_roles:
            return {"query": query, "recommended_roles": []}

        # 2. Generate explanations
        if self.model:
            recommended_roles = await self._generate_explanations_with_llm(query, retrieved_roles)
        else:
            recommended_roles = self._generate_local_fallback(query, retrieved_roles)
            
        return {
            "query": query,
            "recommended_roles": recommended_roles
        }

    async def _generate_explanations_with_llm(self, query: str, roles: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Uses LLM to generate custom explanations linking the query to the roles."""
        
        # Prepare context
        roles_context = ""
        for i, r in enumerate(roles):
            roles_context += f"Role {i+1}: {r['role_name']}\nSkills: {r['skills']}\nSimilarity: {r['similarity_score']}\n\n"
            
        prompt = f"""You are a Career Advisor AI.
A user has provided the following natural language career goal/interest: "{query}"

We performed a semantic search and retrieved the following top matching roles from our database:
{roles_context}

Your task is to provide a brief, personalized explanation (1-2 sentences) for EACH role, explicitly connecting the user's input words to the role's actual responsibilities and skills.

Return ONLY valid JSON matching this exact structure:
{{
  "recommended_roles": [
    {{
      "role_name": "<Exact Role Name from context>",
      "explanation": "<Your personalized explanation here>"
    }}
  ]
}}
"""
        try:
            response = self.model.generate_content(prompt)
            text = response.text.strip()
            
            if text.startswith("```"):
                text = re.sub(r"^```(?:json)?\s*", "", text)
                text = re.sub(r"\s*```$", "", text)
                
            parsed = json.loads(text)
            llm_explanations = {r.get("role_name"): r.get("explanation", "") for r in parsed.get("recommended_roles", [])}
            
        except Exception as e:
            logger.error("Failed to generate role explanations via LLM: %s", e)
            llm_explanations = {}

        # Merge back with original retrieved data
        final_roles = []
        for r in roles:
            name = r["role_name"]
            skills_list = [s.strip() for s in r["skills"].split(",") if s.strip()]
            certs_list = [c.strip() for c in r["certifications"].split(",") if c.strip()]
            
            final_roles.append({
                "role_name": name,
                "similarity_score": r["similarity_score"],
                "skills": skills_list,
                "certifications": certs_list,
                "explanation": llm_explanations.get(name, f"This role closely matches your interest in '{query}'.")
            })
            
        return final_roles

    def _generate_local_fallback(self, query: str, roles: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Fallback mechanism if LLM is unavailable."""
        final_roles = []
        for r in roles:
            name = r["role_name"]
            skills_list = [s.strip() for s in r["skills"].split(",") if s.strip()]
            certs_list = [c.strip() for c in r["certifications"].split(",") if c.strip()]
            
            final_roles.append({
                "role_name": name,
                "similarity_score": r["similarity_score"],
                "skills": skills_list,
                "certifications": certs_list,
                "explanation": f"{name} is highly relevant to your goal because its required skills strongly align with your semantic query."
            })
            
        return final_roles
