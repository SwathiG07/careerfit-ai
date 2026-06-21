"""
Skill Normalization Service
Centralized service for canonicalizing skills across the pipeline.
Resolves abbreviations, aliases, case differences, and punctuation formatting.
"""

import logging
import re
from typing import Any, Dict

logger = logging.getLogger(__name__)

# Canonical mapping of known aliases and abbreviations to their standard forms
CANONICAL_MAPPINGS = {
    # Cloud
    "aws": "amazon web services",
    "amazon web services": "amazon web services",
    "gcp": "google cloud",
    "google cloud platform": "google cloud",
    "google cloud": "google cloud",
    "azure": "microsoft azure",
    "microsoft azure": "microsoft azure",
    "azure devops": "microsoft azure",
    
    # AI/ML
    "ml": "machine learning",
    "machine learning": "machine learning",
    "dl": "deep learning",
    "deep learning": "deep learning",
    "nlp": "natural language processing",
    "natural language processing": "natural language processing",
    "cv": "computer vision",
    "computer vision": "computer vision",
    "llm": "llm",
    "llms": "llm",
    "large language model": "llm",
    "large language models": "llm",
    "genai": "generative ai",
    "gen ai": "generative ai",
    "generative ai": "generative ai",
    "rl": "reinforcement learning",
    "reinforcement learning": "reinforcement learning",
    "rag": "rag",
    "retrieval augmented generation": "rag",
    
    # Frameworks
    "pytorch framework": "pytorch",
    "pytorch": "pytorch",
    "tensorflow framework": "tensorflow",
    "tf framework": "tensorflow",
    "tensorflow": "tensorflow",
    "scikit-learn": "scikit-learn",
    "scikit learn": "scikit-learn",
    "sklearn": "scikit-learn",
    "langchain framework": "langchain",
    "langchain": "langchain",
    
    # Programming Languages
    "js": "javascript",
    "javascript": "javascript",
    "ts": "typescript",
    "typescript": "typescript",
    "py": "python",
    "python": "python",
    
    # Web / Node
    "node": "node.js",
    "node.js": "node.js",
    "nodejs": "node.js",
    "react.js": "react",
    "reactjs": "react",
    "react": "react",
    "vue.js": "vue",
    "vuejs": "vue",
    "vue js": "vue",
    "vue": "vue",
    "angular.js": "angular",
    "angularjs": "angular",
    "angular": "angular",
    "next.js": "next.js",
    "nextjs": "next.js",
    "next": "next.js",
    "express.js": "express",
    "expressjs": "express",
    "express": "express",
    "fastapi framework": "fastapi",
    "fastapi": "fastapi",
    
    # Databases
    "mongo": "mongodb",
    "mongodb": "mongodb",
    "postgres": "postgresql",
    "postgresql": "postgresql",
    "sql server": "sql server",
    "mysql": "mysql",
    "sqlite": "sqlite",
    "sql": "sql",
    
    # DevOps
    "k8s": "kubernetes",
    "kubernetes": "kubernetes",
    "tf": "terraform",
    "terraform": "terraform",
    "docker": "docker",
    "docker containerization": "docker",
    "ci/cd": "ci/cd",
    "ci cd": "ci/cd",
    "cicd": "ci/cd",
    "continuous integration": "ci/cd",
    "continuous deployment": "ci/cd",
    
    # Design
    "ux": "ui/ux design",
    "ui": "ui/ux design",
    "ui/ux": "ui/ux design",
    "ux/ui": "ui/ux design",
    "user experience": "ui/ux design",
    "user interface": "ui/ux design",
    
    # APIs
    "rest api": "rest apis",
    "rest apis": "rest apis",
    "restful": "rest apis",
    "graphql": "graphql",
}


class SkillNormalizationService:
    """
    Normalizes skills using standard lexical cleaning and canonical mapping.
    """
    
    def __init__(self):
        self.mappings = CANONICAL_MAPPINGS

    def normalize(self, skill: str) -> Dict[str, Any]:
        """
        Takes a raw skill string and returns its canonical normalized form.
        
        Args:
            skill: The raw skill string from a resume or dataset.
            
        Returns:
            Dict containing:
                - original_skill: The exact input.
                - normalized_skill: The canonical resolved form.
                - confidence_score: High (direct alias) or Medium (fallback regex).
        """
        if not skill or not isinstance(skill, str):
            return {
                "original_skill": skill,
                "normalized_skill": "",
                "confidence_score": 0.0
            }

        original_skill = skill.strip()
        
        # 1. Lexical Cleaning
        cleaned = original_skill.lower()
        # Remove trailing periods if not part of a known acronym (like node.js)
        # But wait, node.js is in mappings, so we can just regex generic spaces
        cleaned = re.sub(r'\s+', ' ', cleaned)
        cleaned = cleaned.strip()

        # 2. Direct Mapping Check
        if cleaned in self.mappings:
            return {
                "original_skill": original_skill,
                "normalized_skill": self.mappings[cleaned],
                "confidence_score": 1.0  # High confidence - direct hit
            }

        # 3. Strip special punctuation for fallback (e.g. "React.js!" -> "react js")
        fallback_cleaned = re.sub(r'[^\w\s\.]', ' ', cleaned)
        fallback_cleaned = re.sub(r'\s+', ' ', fallback_cleaned).strip()
        
        if fallback_cleaned in self.mappings:
            return {
                "original_skill": original_skill,
                "normalized_skill": self.mappings[fallback_cleaned],
                "confidence_score": 0.9  # Good confidence, punctuation stripped
            }

        # 4. Return lexical default if no mapping found
        return {
            "original_skill": original_skill,
            "normalized_skill": cleaned,
            "confidence_score": 0.7  # Medium confidence (just lowercase, no mapping)
        }
