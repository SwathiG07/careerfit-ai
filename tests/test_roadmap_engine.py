"""
Roadmap Engine Evaluation Tests

Tests dynamic duration, dependency ordering, hallucination protection,
and end-to-end pipeline integration.
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.retrieval_engine import RoleRetrievalEngine
from app.services.skill_gap_engine import SkillGapEngine
from app.services.roadmap_engine import RoadmapEngine


def safe(text):
    if not text:
        return ""
    return str(text).encode('ascii', 'replace').decode('ascii')


def print_roadmap(result):
    """Pretty print a roadmap result."""
    print(f"\n  Target Role: {safe(result['target_role'])}")
    print(f"  Duration: {result['roadmap_duration']} ({result['gap_category']} gap)")
    print(f"  Skills to Learn: {result['total_skills_to_learn']}")
    print(f"  Hallucination: {result['hallucination_check']}")

    print(f"\n  Weekly Plan:")
    for wp in result["weekly_plan"]:
        week_range = f"Week {wp['week']}" if wp['week'] == wp['end_week'] else f"Week {wp['week']}-{wp['end_week']}"
        print(f"    {week_range}: {safe(wp['focus'])}")

    print(f"\n  Milestones:")
    for m in result["milestones"]:
        print(f"    Week {m['week']}: {safe(m['milestone'])} - {safe(m['description'][:80])}")

    if result["recommended_certifications"]:
        print(f"\n  Certifications:")
        for c in result["recommended_certifications"]:
            print(f"    - {safe(c)}")


def run_tests():
    print("\n" + "#" * 70)
    print("  CAREERFIT AI -- ROADMAP ENGINE EVALUATION")
    print("#" * 70)

    retrieval = RoleRetrievalEngine(
        db_path=os.path.join("data", "chroma_db"),
        csv_path=os.path.join("data", "processed", "final_roles_kb.csv")
    )
    gap_engine = SkillGapEngine()
    roadmap = RoadmapEngine()

    total_tests = 0
    passed_tests = 0

    # Helper to run full pipeline
    def run_pipeline(candidate_skills, target_query):
        retrieved = retrieval.search_career_goal(target_query, top_k=1)
        top_role = retrieved[0] if retrieved else {}
        gap = gap_engine.analyze_single_role(candidate_skills, top_role)
        role_skills = [s.strip() for s in top_role.get("skills", "").split(",") if s.strip()]
        certs = [c.strip() for c in top_role.get("certifications", "").split(",") if c.strip()]
        return roadmap.generate_roadmap({
            "target_role": target_query,
            "candidate_skills": candidate_skills,
            "retrieved_role_skills": role_skills,
            "missing_skills": gap["missing_skills"],
            "certifications": certs,
        }), gap

    # ---- TEST 1: AI Engineer (large gap) ----
    print("\n\n" + "=" * 70)
    print("  TEST 1: AI Engineer - Large Gap")
    print("=" * 70)

    total_tests += 1
    result_1, gap_1 = run_pipeline(["Python", "SQL"], "AI Engineer")
    print_roadmap(result_1)

    # Validate: large gap should be 16-24 weeks
    weeks = int(result_1["roadmap_duration"].split()[0])
    if 16 <= weeks <= 24 and result_1["gap_category"] == "large":
        print(f"\n  [PASS] Duration {weeks} weeks is correct for large gap")
        passed_tests += 1
    else:
        print(f"\n  [FAIL] Duration {weeks} weeks, category {result_1['gap_category']}")

    # ---- TEST 2: Data Scientist (medium gap) ----
    print("\n\n" + "=" * 70)
    print("  TEST 2: Data Scientist - Medium Gap")
    print("=" * 70)

    total_tests += 1
    result_2, gap_2 = run_pipeline(
        ["Python", "R", "SQL", "Statistics", "Machine Learning", "Pandas"],
        "Data Scientist"
    )
    print_roadmap(result_2)

    weeks_2 = int(result_2["roadmap_duration"].split()[0])
    missing_count = result_2["total_skills_to_learn"]
    if missing_count <= 7:
        expected_cat = "medium" if missing_count > 3 else "small"
    else:
        expected_cat = "large"

    if result_2["gap_category"] == expected_cat:
        print(f"\n  [PASS] Category '{result_2['gap_category']}' correct for {missing_count} missing skills")
        passed_tests += 1
    else:
        print(f"\n  [FAIL] Category '{result_2['gap_category']}', expected '{expected_cat}'")

    # ---- TEST 3: Cloud Engineer ----
    print("\n\n" + "=" * 70)
    print("  TEST 3: Cloud Engineer")
    print("=" * 70)

    total_tests += 1
    result_3, _ = run_pipeline(
        ["AWS", "Linux", "Python", "Docker"],
        "Cloud Engineer"
    )
    print_roadmap(result_3)

    if "PASSED" in result_3["hallucination_check"]:
        print(f"\n  [PASS] Hallucination check passed")
        passed_tests += 1
    else:
        print(f"\n  [FAIL] {result_3['hallucination_check']}")

    # ---- TEST 4: DevOps Engineer ----
    print("\n\n" + "=" * 70)
    print("  TEST 4: DevOps Engineer")
    print("=" * 70)

    total_tests += 1
    result_4, _ = run_pipeline(["Git", "Linux", "Python"], "DevOps Engineer")
    print_roadmap(result_4)

    if "PASSED" in result_4["hallucination_check"]:
        print(f"\n  [PASS] Hallucination check passed")
        passed_tests += 1
    else:
        print(f"\n  [FAIL] {result_4['hallucination_check']}")

    # ---- TEST 5: UI/UX Developer (small gap) ----
    print("\n\n" + "=" * 70)
    print("  TEST 5: UI/UX Developer")
    print("=" * 70)

    total_tests += 1
    result_5, _ = run_pipeline(
        ["HTML", "CSS", "JavaScript", "Figma", "User Research", "Prototyping"],
        "UI/UX Developer"
    )
    print_roadmap(result_5)

    if "PASSED" in result_5["hallucination_check"]:
        print(f"\n  [PASS] Hallucination check passed")
        passed_tests += 1
    else:
        print(f"\n  [FAIL] {result_5['hallucination_check']}")

    # ---- TEST 6: Dependency Ordering ----
    print("\n\n" + "=" * 70)
    print("  TEST 6: Dependency Ordering Verification")
    print("=" * 70)

    total_tests += 1
    # Candidate knows nothing. Missing: Machine Learning, Deep Learning, LLM, LangChain
    # Expected order: ML -> DL -> LLM -> LangChain
    test_result = roadmap.generate_roadmap({
        "target_role": "LLM Engineer",
        "candidate_skills": ["Python"],
        "retrieved_role_skills": ["Python", "Machine Learning", "Deep Learning", "LLM", "LangChain"],
        "missing_skills": ["LangChain", "Deep Learning", "Machine Learning", "LLM"],
        "certifications": [],
    })

    plan_skills = []
    for wp in test_result["weekly_plan"]:
        plan_skills.extend(wp["skills"])

    print(f"  Input order:  LangChain, Deep Learning, Machine Learning, LLM")
    print(f"  Output order: {', '.join(plan_skills)}")

    # Verify ML comes before DL, DL before LLM, LLM before LangChain
    positions = {}
    for i, s in enumerate(plan_skills):
        positions[s.lower()] = i

    order_ok = True
    checks = [
        ("machine learning", "deep learning"),
        ("deep learning", "llm"),
        ("llm", "langchain"),
    ]
    for before, after in checks:
        if before in positions and after in positions:
            if positions[before] > positions[after]:
                print(f"  [!] {before} should come before {after}")
                order_ok = False

    if order_ok:
        print(f"\n  [PASS] Dependency ordering is correct")
        passed_tests += 1
    else:
        print(f"\n  [FAIL] Dependency ordering broken")

    # ---- TEST 7: Hallucination injection test ----
    print("\n\n" + "=" * 70)
    print("  TEST 7: Hallucination Injection Detection")
    print("=" * 70)

    total_tests += 1
    # Manually inject a fake skill into weekly_plan
    fake_plan = [{"week": 1, "end_week": 1, "skills": ["Python", "Quantum Computing"], "focus": "test"}]
    allowed = {"Python", "Docker", "AWS"}
    caught = roadmap._validate_grounding(fake_plan, allowed)

    if "Quantum Computing" in caught:
        print(f"  [PASS] Correctly caught injected skill: {caught}")
        passed_tests += 1
    else:
        print(f"  [FAIL] Did not catch injected skill")

    # ---- FINAL ----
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
