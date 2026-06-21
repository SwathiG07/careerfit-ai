"""
Skill Dependency Knowledge Base & Roadmap Validation Engine

Provides an industry-standard skill progression knowledge base and 
validates generated roadmaps for dependency correctness.
"""

import logging
from typing import Any, Dict, List, Set

logger = logging.getLogger(__name__)

# -------------------------------------------------------------------------
# Skill Dependency Knowledge Base
# -------------------------------------------------------------------------
SKILL_KB = {
    "python": {
        "prerequisites": [],
        "difficulty_level": "beginner",
        "category": "programming",
        "reasoning": "Python is a foundational programming language required for almost all modern data and AI tasks."
    },
    "statistics": {
        "prerequisites": [],
        "difficulty_level": "intermediate",
        "category": "mathematics",
        "reasoning": "Statistics is the mathematical foundation for understanding data distributions and model metrics."
    },
    "machine learning": {
        "prerequisites": ["python", "statistics"],
        "difficulty_level": "advanced",
        "category": "ai",
        "reasoning": "Machine Learning builds upon programming and statistical concepts to train predictive models."
    },
    "deep learning": {
        "prerequisites": ["machine learning", "python"],
        "difficulty_level": "expert",
        "category": "ai",
        "reasoning": "Deep Learning requires a solid understanding of basic machine learning principles before diving into neural networks."
    },
    "nlp": {
        "prerequisites": ["deep learning", "python"],
        "difficulty_level": "expert",
        "category": "ai",
        "reasoning": "Natural Language Processing utilizes deep learning architectures like Transformers."
    },
    "llm": {
        "prerequisites": ["deep learning", "nlp"],
        "difficulty_level": "expert",
        "category": "ai",
        "reasoning": "Large Language Models are advanced NLP systems built on massive deep learning foundations."
    },
    "langchain": {
        "prerequisites": ["llm", "python"],
        "difficulty_level": "intermediate",
        "category": "framework",
        "reasoning": "LangChain is a framework designed to build applications specifically powered by LLMs."
    },
    "rag": {
        "prerequisites": ["llm", "langchain", "vector databases"],
        "difficulty_level": "advanced",
        "category": "ai architecture",
        "reasoning": "Retrieval-Augmented Generation relies on LLMs, orchestration frameworks like LangChain, and Vector Databases for context retrieval."
    },
    "vector databases": {
        "prerequisites": ["python"],
        "difficulty_level": "intermediate",
        "category": "database",
        "reasoning": "Vector databases store embeddings and require basic programming knowledge to interact via APIs."
    },
    "chromadb": {
        "prerequisites": ["python", "vector databases"],
        "difficulty_level": "intermediate",
        "category": "database",
        "reasoning": "ChromaDB is a specific implementation of a vector database."
    },
    "linux": {
        "prerequisites": [],
        "difficulty_level": "beginner",
        "category": "os",
        "reasoning": "Linux is the foundational operating system for almost all deployment and cloud environments."
    },
    "docker": {
        "prerequisites": ["linux"],
        "difficulty_level": "intermediate",
        "category": "devops",
        "reasoning": "Docker relies on underlying Linux kernel features like cgroups and namespaces."
    },
    "kubernetes": {
        "prerequisites": ["docker"],
        "difficulty_level": "advanced",
        "category": "devops",
        "reasoning": "Kubernetes is a container orchestration system that manages Docker (or similar) containers."
    },
    "cloud fundamentals": {
        "prerequisites": ["linux"],
        "difficulty_level": "beginner",
        "category": "cloud",
        "reasoning": "Cloud environments abstract underlying hardware, but require OS fundamentals."
    },
    "aws": {
        "prerequisites": ["cloud fundamentals"],
        "difficulty_level": "intermediate",
        "category": "cloud",
        "reasoning": "AWS requires a general understanding of cloud computing principles."
    },
    "terraform": {
        "prerequisites": ["cloud fundamentals"],
        "difficulty_level": "advanced",
        "category": "devops",
        "reasoning": "Terraform provides Infrastructure as Code and requires knowledge of the cloud resources it provisions."
    },
    "sql": {
        "prerequisites": [],
        "difficulty_level": "beginner",
        "category": "database",
        "reasoning": "SQL is the foundational language for interacting with relational databases."
    },
    "data science": {
        "prerequisites": ["python", "statistics", "sql"],
        "difficulty_level": "advanced",
        "category": "data",
        "reasoning": "Data science combines programming, math, and data extraction techniques."
    },
    "pandas": {
        "prerequisites": ["python"],
        "difficulty_level": "intermediate",
        "category": "data",
        "reasoning": "Pandas is a Python library for data manipulation."
    },
    "html": {
        "prerequisites": [],
        "difficulty_level": "beginner",
        "category": "frontend",
        "reasoning": "HTML provides the basic structure of web pages."
    },
    "css": {
        "prerequisites": ["html"],
        "difficulty_level": "beginner",
        "category": "frontend",
        "reasoning": "CSS is used to style HTML documents."
    },
    "javascript": {
        "prerequisites": ["html", "css"],
        "difficulty_level": "intermediate",
        "category": "frontend",
        "reasoning": "JavaScript adds interactivity to styled HTML pages."
    },
    "react": {
        "prerequisites": ["javascript"],
        "difficulty_level": "advanced",
        "category": "frontend",
        "reasoning": "React is a JavaScript framework that requires strong JS fundamentals."
    },
    "ui/ux design": {
        "prerequisites": [],
        "difficulty_level": "beginner",
        "category": "design",
        "reasoning": "UI/UX principles are fundamental to designing user-centric interfaces."
    },
    "figma": {
        "prerequisites": ["ui/ux design"],
        "difficulty_level": "intermediate",
        "category": "design",
        "reasoning": "Figma is a tool used to implement UI/UX design principles."
    },
    "git": {
        "prerequisites": [],
        "difficulty_level": "beginner",
        "category": "tools",
        "reasoning": "Git is foundational version control used by all developers."
    },
    "ci/cd": {
        "prerequisites": ["git", "linux"],
        "difficulty_level": "intermediate",
        "category": "devops",
        "reasoning": "Continuous Integration/Deployment requires version control as a source of truth."
    }
}

# Expand aliases directly in KB lookups
ALIASES = {
    "k8s": "kubernetes",
    "tf": "terraform",
    "js": "javascript",
    "ts": "typescript",
    "py": "python",
    "node": "node.js",
    "genai": "generative ai",
    "gen ai": "generative ai",
    "large language models": "llm",
    "natural language processing": "nlp"
}

def normalize_kb_skill(skill: str) -> str:
    s = skill.lower().strip()
    return ALIASES.get(s, s)


class RoadmapValidator:
    """
    Validates generated roadmaps against the Skill Dependency Knowledge Base.
    """

    def __init__(self):
        self.kb = SKILL_KB

    def validate_roadmap(
        self, roadmap: Dict[str, Any], candidate_skills: List[str], retrieved_skills: List[str]
    ) -> Dict[str, Any]:
        """
        Validates a generated roadmap.

        Args:
            roadmap: Output from RoadmapEngine.generate_roadmap()
            candidate_skills: Starting skills of the candidate.
            retrieved_skills: Allowed skills from the target role.

        Returns:
            Validation report dict.
        """
        learned_skills = {normalize_kb_skill(s) for s in candidate_skills}
        allowed_universe = {normalize_kb_skill(s) for s in (candidate_skills + retrieved_skills)}
        
        violations = []
        missing_prereqs = []
        hallucinations = []
        explanations = []
        
        weekly_plan = roadmap.get("weekly_plan", [])
        
        # Extract the chronological sequence of skills
        sequence_map = {}
        for wp in weekly_plan:
            week = wp["week"]
            for skill in wp["skills"]:
                s_norm = normalize_kb_skill(skill)
                # Keep the earliest week if it appears multiple times
                if s_norm not in sequence_map:
                    sequence_map[s_norm] = week
                    
        ordered_skills = sorted(sequence_map.keys(), key=lambda k: sequence_map[k])
        
        # Validation Loop
        score = 100
        
        for skill_norm in ordered_skills:
            week = sequence_map[skill_norm]
            
            # 1. Hallucination check
            if skill_norm not in allowed_universe and skill_norm not in self.kb:
                hallucinations.append(skill_norm)
                score -= 10
                
            # 2. Dependency logic
            kb_entry = self.kb.get(skill_norm)
            if kb_entry:
                prereqs = [normalize_kb_skill(p) for p in kb_entry["prerequisites"]]
                for p in prereqs:
                    # Is the prereq missing entirely?
                    if p not in learned_skills and p not in sequence_map:
                        missing_prereqs.append({
                            "skill": skill_norm,
                            "missing_prerequisite": p
                        })
                        score -= 5
                    
                    # Is the prereq scheduled *after* or in the same week (if strict)?
                    # For a learning plan, same week is acceptable if it's a tight schedule, 
                    # but strictly, it should be before. We'll penalize if it's strictly AFTER.
                    elif p in sequence_map and sequence_map[p] > week:
                        violations.append({
                            "skill": skill_norm,
                            "prerequisite": p,
                            "skill_week": week,
                            "prerequisite_week": sequence_map[p]
                        })
                        score -= 10
                        
                # Add reasoning explanation if it has prereqs
                if prereqs:
                    explanations.append(
                        f"{skill_norm.title()} appears after {', '.join(prereqs).title()} because: {kb_entry['reasoning']}"
                    )
            
            # Add to learned set for subsequent checks
            learned_skills.add(skill_norm)

        # Cap score at 0
        score = max(0, score)
        
        status = "PASS" if score >= 80 and not hallucinations else "FAIL"

        return {
            "roadmap_score": score,
            "dependency_violations": violations,
            "missing_prerequisites": missing_prereqs,
            "hallucinated_skills": hallucinations,
            "validation_status": status,
            "ordered_skills": ordered_skills,
            "explanations": explanations
        }

    def generate_validation_report(self, validation_data: Dict[str, Any]) -> str:
        """Formats the validation result into a readable report."""
        lines = []
        lines.append("=" * 60)
        lines.append("  ROADMAP VALIDATION REPORT")
        lines.append("=" * 60)
        lines.append(f"  Score: {validation_data['roadmap_score']}/100")
        lines.append(f"  Status: {validation_data['validation_status']}")
        
        if validation_data['hallucinated_skills']:
            lines.append(f"\n  [!] HALLUCINATIONS DETECTED:")
            for h in validation_data['hallucinated_skills']:
                lines.append(f"      - {h} (Not in retrieved context or KB)")
                
        if validation_data['missing_prerequisites']:
            lines.append(f"\n  [!] MISSING PREREQUISITES:")
            for mp in validation_data['missing_prerequisites']:
                lines.append(f"      - {mp['skill']} requires {mp['missing_prerequisite']}")
                
        if validation_data['dependency_violations']:
            lines.append(f"\n  [!] ORDERING VIOLATIONS:")
            for v in validation_data['dependency_violations']:
                lines.append(f"      - {v['skill']} (Week {v['skill_week']}) is scheduled before its prerequisite {v['prerequisite']} (Week {v['prerequisite_week']})")
                
        lines.append("\n  [i] DEPENDENCY REASONING:")
        for exp in validation_data['explanations']:
            lines.append(f"      * {exp}")
            
        lines.append("=" * 60)
        return "\n".join(lines)
