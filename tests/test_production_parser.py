"""
Production PDF Parser Tests

Evaluates the new section-aware, word-boundary grounded parser
against mock resumes to ensure precision and recall.
"""
import sys
import os
import asyncio

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.pdf_parser_service import PDFParserService


# Mock Resumes for Testing
RESUMES = {
    "AI_Engineer": {
        "text": """
JOHN DOE
AI Engineer | johndoe@email.com

SUMMARY
Passionate AI Engineer with 4 years of experience building scalable ML pipelines and deploying NLP models.

SKILLS
Programming: Python, C++
Frameworks: PyTorch, TensorFlow, FastAPI
Tools: Docker, Kubernetes, Git
Cloud: AWS (SageMaker, EC2)

EXPERIENCE
Machine Learning Engineer | TechCorp | 2020 - Present
- Developed a highly accurate GenAI chatbot using Large Language Models (LLMs) and LangChain.
- Optimized database queries in PostgreSQL, reducing latency by 40%.
- Deployed inference endpoints using AWS Lambda and Docker.

PROJECTS
Semantic Search Engine
- Built a semantic search engine using Hugging Face transformers and ChromaDB.
- Achieved 95% retrieval accuracy on proprietary datasets.
        """,
        "expected_skills": [
            "python", "c++", "pytorch", "tensorflow", "fastapi", "docker", "kubernetes", 
            "git", "amazon web services", "llm", "langchain", "postgresql", "hugging face", "chromadb",
            "machine learning", "natural language processing", "generative ai"
        ]
    },
    "Frontend_Dev": {
        "text": """
JANE SMITH
Frontend Developer

SKILLS
JavaScript, TypeScript, React.js, Vue, HTML, CSS, Tailwind

EXPERIENCE
UI Developer
- Built responsive web apps using React and Next.js.
- Implemented state management using Redux.
- Designed UI mockups in Figma before implementation.
- Wrote unit tests using Jest.
        """,
        "expected_skills": [
            "javascript", "typescript", "react", "vue", "html", "css", "tailwind", 
            "next.js", "redux", "figma", "jest", "ui/ux design"
        ]
    }
}


async def run_tests():
    print("\n" + "#" * 70)
    print("  CAREERFIT AI -- PRODUCTION PARSER EVALUATION")
    print("#" * 70)

    parser = PDFParserService()
    
    total_tests = 0
    passed_tests = 0
    
    for name, data in RESUMES.items():
        print(f"\nAnalyzing: {name}")
        total_tests += 1
        
        parsed = await parser.parse_structured(data["text"])
        
        extracted_skills = parsed.get("skills", [])
        
        # Extracted normalized names
        extracted_names = {s["skill"].lower() for s in extracted_skills}
        expected_names = {s.lower() for s in data["expected_skills"]}
        
        missed = expected_names - extracted_names
        false_positives = extracted_names - expected_names
        
        precision = len(extracted_names - false_positives) / len(extracted_names) if extracted_names else 0.0
        recall = len(extracted_names - false_positives) / len(expected_names) if expected_names else 0.0
        
        status = "PASS"
        
        # Assert no false positives (specifically checking Java/SQL substrings)
        if "java" in extracted_names and "java" not in expected_names:
            print("  [FAIL] Substring matching false positive detected ('Java' from 'JavaScript')")
            status = "FAIL"
            
        if "sql" in extracted_names and "sql" not in expected_names:
            print("  [FAIL] Substring matching false positive detected ('SQL' from 'PostgreSQL')")
            status = "FAIL"
            
        # Assert specific modern tech was found
        if missed:
            print(f"  [!] Missed skills: {missed}")
            # we don't necessarily fail on 1 missing if the recall is high, but let's check
            if recall < 0.8:
                status = "FAIL"
                
        if false_positives:
            print(f"  [!] Unmapped/False Positives: {false_positives}")
            
        print(f"  Expected: {len(expected_names)} | Extracted: {len(extracted_names)}")
        print(f"  Precision: {precision:.2f} | Recall: {recall:.2f}")
        
        print("\n  Deep Grounding Output:")
        for s in extracted_skills:
            print(f"    - {s['skill']:<25} | Conf: {s['confidence_score']:.2f} | Source: {s['source_section']}")

        if status == "PASS":
            print(f"\n  [{status}] {name} parsing successful.")
            passed_tests += 1
        else:
            print(f"\n  [{status}] {name} parsing failed requirements.")

    # ---- FINAL ----
    print("\n\n" + "#" * 70)
    print(f"  FINAL RESULTS: {passed_tests}/{total_tests} tests passed")
    print("#" * 70)


if __name__ == "__main__":
    asyncio.run(run_tests())
