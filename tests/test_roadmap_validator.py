"""
Roadmap Validator Evaluation Tests

Evaluates generated roadmaps against the Skill Dependency Knowledge Base.
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.retrieval_engine import RoleRetrievalEngine
from app.services.skill_gap_engine import SkillGapEngine
from app.services.roadmap_engine import RoadmapEngine
from app.services.roadmap_validator import RoadmapValidator


def run_tests():
    print("\n" + "#" * 70)
    print("  CAREERFIT AI -- ROADMAP VALIDATOR EVALUATION")
    print("#" * 70)

    # Initialize all engines
    retrieval = RoleRetrievalEngine(
        db_path=os.path.join("data", "chroma_db"),
        csv_path=os.path.join("data", "processed", "final_roles_kb.csv")
    )
    gap_engine = SkillGapEngine()
    roadmap_engine = RoadmapEngine()
    validator = RoadmapValidator()

    total_tests = 0
    passed_tests = 0

    def run_validation_test(role_query, candidate_skills):
        retrieved = retrieval.search_career_goal(role_query, top_k=1)
        top_role = retrieved[0] if retrieved else {}
        gap = gap_engine.analyze_single_role(candidate_skills, top_role)
        role_skills = [s.strip() for s in top_role.get("skills", "").split(",") if s.strip()]
        
        roadmap = roadmap_engine.generate_roadmap({
            "target_role": role_query,
            "candidate_skills": candidate_skills,
            "retrieved_role_skills": role_skills,
            "missing_skills": gap["missing_skills"],
            "certifications": [],
        })
        
        validation = validator.validate_roadmap(roadmap, candidate_skills, role_skills)
        report = validator.generate_validation_report(validation)
        return validation, report

    test_roles = [
        ("AI Engineer", ["Python", "SQL"]),
        ("Data Scientist", ["Python"]),
        ("MLOps Engineer", ["Linux", "Python"]),
        ("DevOps Engineer", ["Linux"]),
        ("Cloud Engineer", ["Cloud Computing"]),
        ("UI/UX Developer", ["HTML", "CSS"])
    ]

    for role, candidate_skills in test_roles:
        total_tests += 1
        print("\n\n" + "=" * 70)
        print(f"  TEST: {role}")
        print("=" * 70)
        
        validation, report = run_validation_test(role, candidate_skills)
        print(report)
        
        if validation["validation_status"] == "PASS":
            print(f"  [PASS] {role} roadmap passed validation.")
            passed_tests += 1
        else:
            print(f"  [FAIL] {role} roadmap failed validation.")

    # ---- INJECTION TEST (Fake violation) ----
    print("\n\n" + "=" * 70)
    print("  TEST: Order Violation Detection")
    print("=" * 70)
    total_tests += 1
    
    # Manually craft a bad roadmap where Deep Learning is taught BEFORE Machine Learning
    bad_roadmap = {
        "weekly_plan": [
            {"week": 1, "skills": ["Deep Learning"]},
            {"week": 2, "skills": ["Machine Learning"]}
        ]
    }
    bad_validation = validator.validate_roadmap(bad_roadmap, ["Python"], ["Deep Learning", "Machine Learning"])
    bad_report = validator.generate_validation_report(bad_validation)
    print(bad_report)
    
    if len(bad_validation["dependency_violations"]) > 0:
        print("  [PASS] Successfully detected dependency violation.")
        passed_tests += 1
    else:
        print("  [FAIL] Did not detect ordering violation.")

    # ---- FINAL ----
    print("\n\n" + "#" * 70)
    print(f"  FINAL RESULTS: {passed_tests}/{total_tests} tests passed")
    print("#" * 70)


if __name__ == "__main__":
    run_tests()
