"""
Grounded Analysis Engine Evaluation Tests

Tests hallucination protection and grounded generation.
"""
import sys
import os
import asyncio
import json

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.retrieval_engine import RoleRetrievalEngine
from app.services.skill_gap_engine import SkillGapEngine
from app.services.grounded_analysis_engine import GroundedAnalysisEngine, HallucinationError


def safe(text):
    if not text:
        return ""
    return str(text).encode('ascii', 'replace').decode('ascii')


def run_tests():
    print("\n" + "#" * 70)
    print("  CAREERFIT AI -- GROUNDED ANALYSIS ENGINE EVALUATION")
    print("#" * 70)

    # Initialize all engines
    retrieval = RoleRetrievalEngine(
        db_path=os.path.join("data", "chroma_db"),
        csv_path=os.path.join("data", "processed", "final_roles_kb.csv")
    )
    gap_engine = SkillGapEngine()
    analysis_engine = GroundedAnalysisEngine()

    total_tests = 0
    passed_tests = 0

    # ---- TEST 1: AI Engineer with minimal skills ----
    print("\n\n" + "=" * 70)
    print("  TEST 1: AI Engineer - Minimal Skills (Python, SQL)")
    print("=" * 70)

    candidate_skills = ["Python", "SQL"]
    target_role = "AI Engineer"

    # Step 1: Retrieve roles
    retrieved = retrieval.search_career_goal(target_role, top_k=1)
    top_role = retrieved[0] if retrieved else {}

    # Step 2: Gap analysis
    gap = gap_engine.analyze_single_role(candidate_skills, top_role)

    # Step 3: Build grounded input
    role_skills = [s.strip() for s in top_role.get("skills", "").split(",") if s.strip()]
    role_certs = [c.strip() for c in top_role.get("certifications", "").split(",") if c.strip()]

    analysis_input = {
        "candidate_skills": candidate_skills,
        "target_role": target_role,
        "match_score": gap["match_score"],
        "matched_skills": gap["matched_skills"],
        "missing_skills": gap["missing_skills"],
        "retrieved_role_skills": role_skills,
        "retrieved_certifications": role_certs,
    }

    result = asyncio.run(analysis_engine.generate_analysis(analysis_input))

    # Validate structure
    total_tests += 1
    required_keys = ["target_role", "match_score", "matched_skills", "missing_skills",
                     "certifications", "analysis", "recommendations", "hallucination_check"]
    missing_keys = [k for k in required_keys if k not in result]
    if missing_keys:
        print(f"  [FAIL] Missing keys: {missing_keys}")
    else:
        print(f"  [PASS] All required keys present")
        passed_tests += 1

    # Print result
    print(f"\n  Target Role: {safe(result.get('target_role'))}")
    print(f"  Match Score: {result.get('match_score')}%")
    print(f"  Matched: {result.get('matched_skills')}")
    print(f"  Missing: {result.get('missing_skills')}")
    print(f"  Hallucination Check: {result.get('hallucination_check')}")
    print(f"\n  Analysis:")
    analysis = result.get("analysis", {})
    print(f"    Career Analysis: {safe(str(analysis.get('career_analysis', ''))[:200])}")
    print(f"    Readiness: {analysis.get('career_readiness_assessment', {}).get('readiness_level', 'N/A')}")

    # ---- TEST 2: Hallucination validation ----
    print("\n\n" + "=" * 70)
    print("  TEST 2: Hallucination Protection - No extra skills")
    print("=" * 70)

    total_tests += 1

    # Build allowed skills universe
    allowed = set(candidate_skills)
    allowed.update(role_skills)
    allowed.update(gap["matched_skills"])
    allowed.update(gap["missing_skills"])
    allowed_lower = {s.lower() for s in allowed}

    # Check every skill in the output
    hallucinated = []
    for gap_item in analysis.get("skill_gap_explanation", []):
        skill = gap_item.get("skill", "")
        if skill and skill.lower() not in allowed_lower:
            hallucinated.append(skill)

    assessment = analysis.get("career_readiness_assessment", {})
    for s in assessment.get("strengths", []):
        if s and s.lower() not in allowed_lower:
            hallucinated.append(s)
    for s in assessment.get("priority_skills_to_learn", []):
        if s and s.lower() not in allowed_lower:
            hallucinated.append(s)

    if hallucinated:
        print(f"  [FAIL] Hallucinated skills found: {hallucinated}")
    else:
        print(f"  [PASS] Zero hallucinated skills - fully grounded")
        passed_tests += 1

    # ---- TEST 3: Full pipeline - Data Scientist ----
    print("\n\n" + "=" * 70)
    print("  TEST 3: Full Pipeline - Data Scientist")
    print("=" * 70)

    total_tests += 1
    candidate_2 = ["Python", "R", "SQL", "Statistics", "Machine Learning", "Pandas"]
    retrieved_2 = retrieval.search_career_goal("Data Scientist", top_k=1)
    top_2 = retrieved_2[0] if retrieved_2 else {}
    gap_2 = gap_engine.analyze_single_role(candidate_2, top_2)
    skills_2 = [s.strip() for s in top_2.get("skills", "").split(",") if s.strip()]
    certs_2 = [c.strip() for c in top_2.get("certifications", "").split(",") if c.strip()]

    input_2 = {
        "candidate_skills": candidate_2,
        "target_role": "Data Scientist",
        "match_score": gap_2["match_score"],
        "matched_skills": gap_2["matched_skills"],
        "missing_skills": gap_2["missing_skills"],
        "retrieved_role_skills": skills_2,
        "retrieved_certifications": certs_2,
    }

    result_2 = asyncio.run(analysis_engine.generate_analysis(input_2))
    print(f"  Target: {safe(result_2.get('target_role'))}")
    print(f"  Score: {result_2.get('match_score')}%")
    print(f"  Matched: {result_2.get('matched_skills')}")
    print(f"  Missing: {result_2.get('missing_skills')}")
    print(f"  Readiness: {result_2.get('analysis', {}).get('career_readiness_assessment', {}).get('readiness_level')}")
    print(f"  Hallucination: {result_2.get('hallucination_check')}")

    if "PASSED" in result_2.get("hallucination_check", ""):
        print(f"  [PASS] Data Scientist pipeline complete and grounded")
        passed_tests += 1
    else:
        print(f"  [FAIL] Hallucination check did not pass")

    # ---- TEST 4: Verify readiness levels ----
    print("\n\n" + "=" * 70)
    print("  TEST 4: Readiness Level Thresholds")
    print("=" * 70)

    total_tests += 1
    test_cases = [
        (90, "ready"),
        (65, "almost_ready"),
        (40, "needs_development"),
        (15, "significant_gaps"),
    ]

    all_ok = True
    for score, expected_level in test_cases:
        test_input = {
            "candidate_skills": ["Python"],
            "target_role": "Test Role",
            "match_score": score,
            "matched_skills": ["Python"],
            "missing_skills": ["Docker", "AWS"],
            "retrieved_role_skills": ["Python", "Docker", "AWS"],
            "retrieved_certifications": [],
        }
        res = asyncio.run(analysis_engine.generate_analysis(test_input))
        actual = res.get("analysis", {}).get("career_readiness_assessment", {}).get("readiness_level", "")
        status = "OK" if actual == expected_level else "FAIL"
        if status == "FAIL":
            all_ok = False
        print(f"  Score {score}% -> {actual} (expected {expected_level}) [{status}]")

    if all_ok:
        print(f"  [PASS] All readiness thresholds correct")
        passed_tests += 1
    else:
        print(f"  [FAIL] Some thresholds incorrect")

    # ---- TEST 5: Validate _validate_no_hallucination directly ----
    print("\n\n" + "=" * 70)
    print("  TEST 5: Direct Hallucination Validator")
    print("=" * 70)

    total_tests += 1

    # Simulate a hallucinated output
    fake_output = {
        "skill_gap_explanation": [
            {"skill": "Python", "importance": "high", "reason": "test"},
            {"skill": "Quantum Computing", "importance": "high", "reason": "invented"},
        ],
        "career_readiness_assessment": {
            "strengths": ["Python"],
            "priority_skills_to_learn": ["Blockchain", "Docker"]
        }
    }
    allowed_test = {"Python", "Docker", "AWS", "React"}
    caught = analysis_engine._validate_no_hallucination(fake_output, allowed_test)

    if "Quantum Computing" in caught and "Blockchain" in caught:
        print(f"  [PASS] Correctly caught hallucinated skills: {caught}")
        passed_tests += 1
    else:
        print(f"  [FAIL] Did not catch all hallucinated skills. Caught: {caught}")

    # ---- FINAL SUMMARY ----
    print("\n\n" + "#" * 70)
    print(f"  FINAL RESULTS: {passed_tests}/{total_tests} tests passed")
    print("#" * 70)
    if passed_tests == total_tests:
        print("  ALL TESTS PASSED!")
    else:
        print(f"  {total_tests - passed_tests} test(s) failed.")
    print("")


if __name__ == "__main__":
    run_tests()
