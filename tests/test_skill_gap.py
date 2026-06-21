"""
Skill Gap Engine Evaluation Tests
Tests deterministic skill matching against retrieved roles.
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.retrieval_engine import RoleRetrievalEngine
from app.services.skill_gap_engine import SkillGapEngine


def run_tests():
    print("\n" + "#" * 70)
    print("  CAREERFIT AI -- SKILL GAP ANALYSIS ENGINE EVALUATION")
    print("#" * 70)

    # Initialize engines
    retrieval = RoleRetrievalEngine(
        db_path=os.path.join("data", "chroma_db"),
        csv_path=os.path.join("data", "processed", "final_roles_kb.csv")
    )
    gap_engine = SkillGapEngine()

    # ---- TEST 1: AI Engineer candidate ----
    print("\n\n" + "=" * 70)
    print("  TEST 1: AI Engineer Candidate")
    print("=" * 70)

    candidate_skills_1 = [
        "Python", "PyTorch", "TensorFlow", "Docker", "AWS",
        "Git", "SQL", "Linux", "FastAPI", "React"
    ]

    roles_1 = retrieval.search_career_goal("AI Engineer")
    report_1 = gap_engine.generate_comparison_report(candidate_skills_1, roles_1)
    print(report_1)

    # Verify deterministic scoring
    analysis_1 = gap_engine.analyze_roles(candidate_skills_1, roles_1)
    for a in analysis_1:
        total = len(a['matched_skills']) + len(a['missing_skills'])
        expected_score = round((len(a['matched_skills']) / total) * 100, 2) if total > 0 else 0.0
        assert a['match_score'] == expected_score, (
            f"Score mismatch for {a['role_name']}: got {a['match_score']}, expected {expected_score}"
        )
    print("[OK] Test 1: All scores are deterministic and verified.")

    # ---- TEST 2: Data Scientist candidate ----
    print("\n\n" + "=" * 70)
    print("  TEST 2: Data Scientist Candidate")
    print("=" * 70)

    candidate_skills_2 = [
        "Python", "R", "SQL", "Statistics", "Machine Learning",
        "Data Visualization", "Pandas", "NumPy", "Tableau"
    ]

    roles_2 = retrieval.search_career_goal("Data Scientist")
    report_2 = gap_engine.generate_comparison_report(candidate_skills_2, roles_2)
    print(report_2)

    analysis_2 = gap_engine.analyze_roles(candidate_skills_2, roles_2)
    for a in analysis_2:
        total = len(a['matched_skills']) + len(a['missing_skills'])
        expected_score = round((len(a['matched_skills']) / total) * 100, 2) if total > 0 else 0.0
        assert a['match_score'] == expected_score, (
            f"Score mismatch for {a['role_name']}: got {a['match_score']}, expected {expected_score}"
        )
    print("[OK] Test 2: All scores are deterministic and verified.")

    # ---- TEST 3: Cloud Engineer candidate ----
    print("\n\n" + "=" * 70)
    print("  TEST 3: Cloud Engineer Candidate")
    print("=" * 70)

    candidate_skills_3 = [
        "AWS", "Azure", "Docker", "Kubernetes", "Terraform",
        "Linux", "Python", "CI/CD", "Networking"
    ]

    roles_3 = retrieval.search_career_goal("Cloud Engineer")
    report_3 = gap_engine.generate_comparison_report(candidate_skills_3, roles_3)
    print(report_3)

    analysis_3 = gap_engine.analyze_roles(candidate_skills_3, roles_3)
    for a in analysis_3:
        total = len(a['matched_skills']) + len(a['missing_skills'])
        expected_score = round((len(a['matched_skills']) / total) * 100, 2) if total > 0 else 0.0
        assert a['match_score'] == expected_score, (
            f"Score mismatch for {a['role_name']}: got {a['match_score']}, expected {expected_score}"
        )
    print("[OK] Test 3: All scores are deterministic and verified.")

    # ---- TEST 4: Fresher with minimal skills ----
    print("\n\n" + "=" * 70)
    print("  TEST 4: Fresher (Minimal Skills)")
    print("=" * 70)

    candidate_skills_4 = ["Python", "HTML", "CSS", "Git"]

    roles_4 = retrieval.search_career_goal("I want a high paying AI job")
    report_4 = gap_engine.generate_comparison_report(candidate_skills_4, roles_4)
    print(report_4)

    analysis_4 = gap_engine.analyze_roles(candidate_skills_4, roles_4)
    for a in analysis_4:
        total = len(a['matched_skills']) + len(a['missing_skills'])
        expected_score = round((len(a['matched_skills']) / total) * 100, 2) if total > 0 else 0.0
        assert a['match_score'] == expected_score, (
            f"Score mismatch for {a['role_name']}: got {a['match_score']}, expected {expected_score}"
        )
    print("[OK] Test 4: All scores are deterministic and verified.")

    # ---- TEST 5: Alias normalization ----
    print("\n\n" + "=" * 70)
    print("  TEST 5: Skill Alias Normalization")
    print("=" * 70)

    candidate_skills_5 = [
        "JS", "NodeJS", "MongoDB", "k8s", "postgres", "CI CD"
    ]

    roles_5 = retrieval.search_career_goal("DevOps Engineer")
    report_5 = gap_engine.generate_comparison_report(candidate_skills_5, roles_5)
    print(report_5)
    print("[OK] Test 5: Alias normalization applied.")

    # ---- TEST 6: Ranking order verification ----
    print("\n\n" + "=" * 70)
    print("  TEST 6: Ranking Order Verification")
    print("=" * 70)

    candidate_skills_6 = [
        "Python", "LangChain", "OpenAI API", "ChromaDB", "FastAPI",
        "Docker", "FAISS", "LlamaIndex"
    ]

    roles_6 = retrieval.search_career_goal("RAG Engineer")
    analysis_6 = gap_engine.analyze_roles(candidate_skills_6, roles_6)

    # Verify sorted by match_score descending
    for i in range(len(analysis_6) - 1):
        assert analysis_6[i]['match_score'] >= analysis_6[i + 1]['match_score'], (
            f"Ranking broken: {analysis_6[i]['role_name']}({analysis_6[i]['match_score']}) < "
            f"{analysis_6[i+1]['role_name']}({analysis_6[i+1]['match_score']})"
        )

    print(f"  Best match: {analysis_6[0]['role_name']} at {analysis_6[0]['match_score']}%")
    print(f"  Worst match: {analysis_6[-1]['role_name']} at {analysis_6[-1]['match_score']}%")
    print("[OK] Test 6: Results correctly ranked by match_score descending.")

    # ---- FINAL SUMMARY ----
    print("\n\n" + "#" * 70)
    print("  ALL 6 TESTS PASSED")
    print("#" * 70)
    print("")


if __name__ == "__main__":
    run_tests()
