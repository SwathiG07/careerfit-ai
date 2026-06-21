"""
CareerFit AI — Production PDF Parser Service

Extracts and structures text from uploaded resume PDFs.
Features section-aware parsing, strict word boundary grounding,
and centralized skill normalization to prevent false positives.
"""

import json
import logging
import re
from pathlib import Path
from typing import Any, Dict, List, Tuple

from app.core.config import get_settings
from app.utils.text_cleaner import (
    clean_text,
    extract_email,
    extract_phone,
    extract_name_from_text,
)
from app.services.skill_normalization_service import SkillNormalizationService

logger = logging.getLogger(__name__)


# Comprehensive Modern Technology Dictionary
MODERN_TECH_DICTIONARY = [
    # AI / ML
    "Machine Learning", "Deep Learning", "NLP", "Natural Language Processing",
    "Computer Vision", "LLM", "Large Language Models", "Generative AI", "RAG",
    "Reinforcement Learning",
    
    # AI Frameworks & Tooling
    "TensorFlow", "PyTorch", "Keras", "Scikit-Learn", "Hugging Face", 
    "LangChain", "LlamaIndex", "LangGraph", "ChromaDB", "Pinecone",
    "Weaviate", "FAISS", "Qdrant", "MLflow", "Weights & Biases",
    "OpenAI API", "Gemini API", "Anthropic API",
    
    # Languages
    "Python", "JavaScript", "TypeScript", "Java", "C++", "C#", "Go", 
    "Rust", "Ruby", "PHP", "Swift", "Kotlin", "R", "Scala", "SQL",
    "HTML", "CSS", "Bash", "Shell",
    
    # Web / Backend Frameworks
    "React", "Vue", "Angular", "Next.js", "Node.js", "Express", "Django",
    "Flask", "FastAPI", "Spring Boot", "Ruby on Rails", "ASP.NET",
    
    # Web / Frontend Tools
    "Redux", "Tailwind", "Bootstrap", "SASS", "Webpack", "Vite", "Jest", 
    "Cypress", "Figma", "UI/UX",
    
    # Cloud & DevOps
    "AWS", "Amazon Web Services", "GCP", "Google Cloud", "Azure", "Microsoft Azure",
    "Docker", "Kubernetes", "Terraform", "Ansible", "Jenkins", "GitHub Actions",
    "GitLab CI", "CI/CD", "Linux", "Git",
    
    # Data Engineering & Databases
    "PostgreSQL", "MySQL", "MongoDB", "Redis", "Elasticsearch", "Cassandra",
    "Snowflake", "BigQuery", "Redshift", "Apache Spark", "Hadoop", "Kafka",
    "Airflow", "Pandas", "NumPy", "GraphQL", "REST APIs", "gRPC"
]


class PDFParserService:
    """
    Production-grade service for extracting text and structures from resumes.
    """

    def __init__(self) -> None:
        settings = get_settings()
        self.normalizer = SkillNormalizationService()
        
        if not settings.ENABLE_REMOTE_AI:
            self.model = None
            return

        import google.generativeai as genai
        genai.configure(api_key=settings.GEMINI_API_KEY.get_secret_value())
        self.model = genai.GenerativeModel("gemini-2.5-flash")
        logger.info("PDFParserService initialized with model: gemini-2.5-flash")

    def extract_text(self, file_path: str) -> str:
        """Extract raw text from a PDF file using PyPDF2."""
        path = Path(file_path)
        if not path.exists():
            raise ValueError(f"PDF file not found: {file_path}")

        raw_parts: list[str] = []
        try:
            import fitz  # PyMuPDF
            with fitz.open(path) as doc:
                for page in doc:
                    page_text = page.get_text() or ""
                    raw_parts.append(page_text)
        except Exception as e:
            raise ValueError(f"Failed to parse PDF: {e}") from e

        combined = "\n".join(raw_parts)
        cleaned = clean_text(combined)

        if not cleaned.strip():
            raise ValueError("PDF appears to be empty or image-only (no extractable text).")

        self.validate_resume(cleaned)

        return cleaned

    def validate_resume(self, text: str) -> None:
        """
        Resume Validation Layer.
        Checks if the document contains standard resume keywords to prevent parsing non-resumes.
        """
        text_lower = text.lower()
        
        # Group resume concepts into synonym categories for robust validation
        synonym_groups = [
            ["experience", "employment", "work history", "internship", "professional experience", "work experience"],
            ["skills", "technologies", "technical skills", "competencies", "tools", "platforms", "programming"],
            ["education", "university", "college", "degree", "bachelor", "master", "phd", "academic", "cgpa", "gpa"],
            ["projects", "portfolio", "academic projects", "personal projects"],
            ["summary", "objective", "intro", "about me", "profile", "professional summary", "about"],
            ["achievements", "certifications", "awards", "honors", "publications", "extracurricular"]
        ]
        
        # Count how many distinct synonym categories are found in the text
        matched_categories = 0
        for group in synonym_groups:
            if any(synonym in text_lower for synonym in group):
                matched_categories += 1
        
        # Require at least 2 distinct resume sections/concepts to validate
        if matched_categories < 2:
            raise ValueError("Validation Failed: The uploaded document does not appear to be a valid resume. It lacks standard resume sections (e.g., Experience, Skills, Education).")

    def _detect_sections(self, text: str) -> Dict[str, str]:
        """
        Segment the raw text into standard resume sections.
        """
        # A simple heuristic split based on ALL CAPS headers or known keywords
        sections = {
            "Skills": "",
            "Experience": "",
            "Projects": "",
            "Education": "",
            "Summary": ""
        }
        
        text_lower = text.lower()
        
        # Regex to find content after a header until the next likely header or EOF
        patterns = {
            "Skills": r"(?:skills|technologies|technical skills)\n(.*?)(?=\n[A-Z][A-Z\s]+|\Z)",
            "Experience": r"(?:experience|employment|work history)\n(.*?)(?=\n[A-Z][A-Z\s]+|\Z)",
            "Projects": r"(?:projects|personal projects)\n(.*?)(?=\n[A-Z][A-Z\s]+|\Z)",
            "Summary": r"(?:summary|profile|about me)\n(.*?)(?=\n[A-Z][A-Z\s]+|\Z)",
        }
        
        for sec, pattern in patterns.items():
            match = re.search(pattern, text_lower, re.DOTALL)
            if match:
                sections[sec] = match.group(1).strip()
                
        return sections

    def _ground_skill(self, text: str, skill: str, sections: Dict[str, str]) -> Dict[str, Any]:
        """
        Validates if a skill exists in the text using exact word boundaries.
        Determines the source section and assigns a confidence score.
        """
        # Escape special characters for regex (e.g., C++, Node.js)
        # But handle word boundaries carefully for symbols
        escaped_skill = re.escape(skill)
        
        # We need a custom boundary logic because \b fails on symbols like ++ or #
        # We look for whitespace or punctuation around the word
        pattern = r'(?<![a-zA-Z0-9_])' + escaped_skill + r'(?![a-zA-Z0-9_])'
        
        regex = re.compile(pattern, re.IGNORECASE)
        
        # Priority check: Skills -> Experience -> Projects -> Summary -> Global
        if regex.search(sections["Skills"]):
            return {"skill": skill, "confidence_score": 0.98, "source_section": "Skills Section", "source_text": "Found in explicit skills list."}
        elif regex.search(sections["Experience"]):
            return {"skill": skill, "confidence_score": 0.90, "source_section": "Experience Section", "source_text": "Found in work experience."}
        elif regex.search(sections["Projects"]):
            return {"skill": skill, "confidence_score": 0.85, "source_section": "Projects Section", "source_text": "Found in project description."}
        elif regex.search(sections["Summary"]):
            return {"skill": skill, "confidence_score": 0.80, "source_section": "Summary Section", "source_text": "Found in professional summary."}
        
        # Fallback to global text
        if regex.search(text):
            return {"skill": skill, "confidence_score": 0.70, "source_section": "Uncategorized Text", "source_text": "Found scattered in text."}
            
        return None

    def _extract_grounded_skills(self, text: str, initial_candidates: List[str] = None) -> List[Dict[str, Any]]:
        """
        Extracts skills and strictly grounds them in the resume text.
        """
        sections = self._detect_sections(text)
        
        # Base dictionary search
        search_list = set(MODERN_TECH_DICTIONARY)
        if initial_candidates:
            search_list.update(initial_candidates)
            
        grounded_skills = []
        seen_normalized = set()
        
        for candidate in search_list:
            grounded = self._ground_skill(text, candidate, sections)
            if grounded:
                # Normalize it
                norm_result = self.normalizer.normalize(grounded["skill"])
                canonical_name = norm_result["normalized_skill"]
                
                # Prevent duplicates (e.g., extracting both 'AWS' and 'Amazon Web Services')
                if canonical_name and canonical_name not in seen_normalized:
                    grounded["skill"] = canonical_name
                    grounded_skills.append(grounded)
                    seen_normalized.add(canonical_name)
                    
        return grounded_skills

    async def parse_structured(self, raw_text: str) -> dict[str, Any]:
        """
        Parse the resume and extract deeply structured info, 
        ensuring skills are grounded and normalized.
        """
        settings = get_settings()
        
        parsed = {
            "name": extract_name_from_text(raw_text) or "",
            "email": extract_email(raw_text) or "",
            "phone": extract_phone(raw_text) or "",
            "summary": "",
            "skills": [],
            "experience": [],
            "projects": [],
            "education": [],
            "certifications": []
        }
        
        llm_candidate_skills = []

        if settings.ENABLE_REMOTE_AI and self.model:
            try:
                llm_parsed = await self._parse_with_gemini(raw_text)
                logger.info(f"Raw Gemini Output: {json.dumps(llm_parsed)}")
                
                # Merge non-skill fields
                for k in ["name", "email", "phone", "summary", "experience", "projects", "education", "certifications"]:
                    if llm_parsed.get(k):
                        parsed[k] = llm_parsed[k]
                        
                llm_candidate_skills = llm_parsed.get("skills", [])
            except Exception as e:
                logger.warning("Gemini parsing failed (%s), using regex fallback for skills.", e)

        # Always run Grounded Skill Extraction (Hallucination Protection)
        parsed["skills"] = self._extract_grounded_skills(raw_text, initial_candidates=llm_candidate_skills)
        
        # FINAL STRICT VALIDATION: If zero skills, zero experience, and zero projects are extracted, it's a fake resume
        if not parsed["skills"] and not parsed["experience"] and not parsed["projects"]:
            raise ValueError("Validation Failed: No skills, work experience, or projects could be extracted. Please upload a valid resume.")
            
        return parsed

    async def _parse_with_gemini(self, raw_text: str) -> dict[str, Any]:
        """Use Gemini to extract the overall structure."""
        import google.generativeai as genai
        prompt = f"""You are an expert resume parser.
Extract structured information from this resume.
Scan the ENTIRE resume (Summary, Skills, Experience, Projects) for technical skills.

Return ONLY valid JSON with this exact structure. YOU MUST EXTRACT AND POPULATE ALL ARRAYS WITH ACTUAL DATA FROM THE RESUME. Do not leave arrays empty if the resume contains experience, projects, education, or certifications:
{{
  "name": "",
  "email": "",
  "phone": "",
  "summary": "",
  "skills": ["skill1", "skill2"],
  "experience": [
    {{
      "title": "",
      "company": "",
      "duration": "",
      "description": ""
    }}
  ],
  "projects": [
    {{
      "name": "",
      "description": "",
      "technologies": ["tech1"]
    }}
  ],
  "education": [
    {{
      "degree": "",
      "institution": "",
      "year": ""
    }}
  ],
  "certifications": [
    {{
      "name": "",
      "provider": ""
    }}
  ]
}}

Resume:
{raw_text[:6000]}
"""
        response = self.model.generate_content(
            prompt,
            generation_config=genai.types.GenerationConfig(response_mime_type="application/json")
        )
        text = response.text.strip()

        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)

        return json.loads(text)
