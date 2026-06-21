"""
Skill Normalization Service Tests
Validates abbreviation, alias, punctuation, and case normalization.
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.skill_normalization_service import SkillNormalizationService


def run_tests():
    print("\n" + "#" * 70)
    print("  CAREERFIT AI -- SKILL NORMALIZATION EVALUATION")
    print("#" * 70)

    normalizer = SkillNormalizationService()
    
    total_tests = 0
    passed_tests = 0

    test_cases = [
        # Cloud
        ("AWS", "amazon web services", 1.0),
        (" Amazon Web Services ", "amazon web services", 1.0),
        ("GCP", "google cloud", 1.0),
        ("Microsoft Azure", "microsoft azure", 1.0),
        
        # AI/ML
        ("NLP", "natural language processing", 1.0),
        ("ML", "machine learning", 1.0),
        ("DL", "deep learning", 1.0),
        ("Large Language Models", "llm", 1.0),
        ("Gen AI", "generative ai", 1.0),
        ("RAG", "rag", 1.0),
        
        # Frameworks & Formatting
        ("PyTorch Framework", "pytorch", 1.0),
        ("TensorFlow Framework", "tensorflow", 1.0),
        ("React.js", "react", 1.0),
        ("Node.js", "node.js", 1.0),
        ("FastAPI Framework", "fastapi", 1.0),
        ("LangChain Framework", "langchain", 1.0),
        ("Scikit-Learn", "scikit-learn", 1.0),
        
        # DevOps
        ("Docker Containerization", "docker", 1.0),
        ("K8s", "kubernetes", 1.0),
        ("CI/CD", "ci/cd", 1.0),
        ("TF", "terraform", 1.0),
        
        # Punctuation / Edge Cases
        ("React.js!", "react", 0.9),
        ("Vue JS", "vue", 0.7), # vue js isn't explicitly mapped, so fallback
        ("Unknown Skill", "unknown skill", 0.7),
        ("   SQL Server   ", "sql server", 1.0),
    ]

    for raw, expected_norm, expected_conf in test_cases:
        total_tests += 1
        result = normalizer.normalize(raw)
        actual_norm = result["normalized_skill"]
        actual_conf = result["confidence_score"]
        
        status = "PASS"
        err_msg = ""
        if actual_norm != expected_norm:
            status = "FAIL"
            err_msg += f" Expected '{expected_norm}' got '{actual_norm}'."
        
        # for float comparison
        if abs(actual_conf - expected_conf) > 0.01:
            status = "FAIL"
            err_msg += f" Expected conf {expected_conf} got {actual_conf}."
            
        print(f"  [{status}] {raw:<25} -> {actual_norm:<30} ({actual_conf}){err_msg}")
        
        if status == "PASS":
            passed_tests += 1

    # Test integration into SkillGapEngine
    from app.services.skill_gap_engine import SkillGapEngine
    
    print("\n  ---- GAP ENGINE INTEGRATION ----")
    gap_engine = SkillGapEngine()
    total_tests += 1
    
    # We pass 'ML' and 'AWS', role expects 'Machine Learning' and 'Amazon Web Services'
    candidate = ["ML", "AWS", "React.js"]
    role = {
        "role_name": "Test Role",
        "skills": "Machine Learning, Amazon Web Services, React",
        "certifications": ""
    }
    
    gap_result = gap_engine.analyze_single_role(candidate, role)
    if gap_result["match_score"] == 100.0 and len(gap_result["missing_skills"]) == 0:
        print(f"  [PASS] Gap Engine correctly resolved all aliases (Score: {gap_result['match_score']}%)")
        passed_tests += 1
    else:
        print(f"  [FAIL] Gap Engine integration failed: {gap_result}")

    # ---- FINAL ----
    print("\n\n" + "#" * 70)
    print(f"  FINAL RESULTS: {passed_tests}/{total_tests} tests passed")
    print("#" * 70)


if __name__ == "__main__":
    run_tests()
