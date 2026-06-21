"""
Explainability Engine Evaluation Tests

Verifies deterministic metric explanation, dependency roadmap reasoning,
and qualitative summary extraction across multiple target roles.
"""
import sys
import os
import asyncio
import json

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.explainability_engine import ExplainabilityEngine
from app.services.retrieval_engine import RoleRetrievalEngine
from app.services.skill_gap_engine import SkillGapEngine
from app.services.roadmap_engine import RoadmapEngine

def safe(text):
    if not text:
        return ""
    return str(text).encode('ascii', 'replace').decode('ascii')


async def run_tests():
    print("\n" + "#" * 70)
    print("  CAREERFIT AI -- EXPLAINABILITY ENGINE EVALUATION")
    print("#" * 70)

    # Initialize engines
    retrieval = RoleRetrievalEngine(
        db_path=os.path.join("data", "chroma_db"),
        csv_path=os.path.join("data", "processed", "final_roles_kb.csv")
    )
    gap_engine = SkillGapEngine()
    roadmap_engine = RoadmapEngine()
    explain_engine = ExplainabilityEngine()

    total_tests = 0
    passed_tests = 0

    test_roles = [
        ("AI Engineer", ["Python", "SQL"]),
        ("Data Scientist", ["Python", "R"]),
        ("MLOps Engineer", ["Linux", "Python"]),
        ("DevOps Engineer", ["Linux"]),
        ("Cloud Engineer", ["Cloud Computing"]),
        ("UI/UX Developer", ["HTML", "CSS"])
    ]

    for role_query, candidate_skills in test_roles:
        total_tests += 1
        print("\n\n" + "=" * 70)
        print(f"  TEST: {role_query}")
        print("=" * 70)
        
        # 1. Retrieval
        retrieved = retrieval.search_career_goal(role_query, top_k=1)
        top_role = retrieved[0] if retrieved else {}
        
        # 2. Gap Analysis
        gap = gap_engine.analyze_single_role(candidate_skills, top_role)
        role_skills = [s.strip() for s in top_role.get("skills", "").split(",") if s.strip()]
        certs = [c.strip() for c in top_role.get("certifications", "").split(",") if c.strip()]
        
        # 3. Roadmap
        roadmap = roadmap_engine.generate_roadmap({
            "target_role": role_query,
            "candidate_skills": candidate_skills,
            "retrieved_role_skills": role_skills,
            "missing_skills": gap["missing_skills"],
            "certifications": certs,
        })
        
        roadmap_skills = []
        for wp in roadmap.get("weekly_plan", []):
            roadmap_skills.extend(wp.get("skills", []))
            
        # 4. Explainability
        explain_input = {
            "target_role": role_query,
            "similarity_score": top_role.get("similarity_score", 0),
            "match_score": gap["match_score"],
            "candidate_skills": candidate_skills,
            "matched_skills": gap["matched_skills"],
            "missing_skills": gap["missing_skills"],
            "roadmap_skills": roadmap_skills,
            "certifications": certs
        }
        
        output = await explain_engine.generate_full_explanation(explain_input)
        
        # Validation Checks
        status = "PASS"
        
        # A. Schema Check
        required_keys = ["role_explanation", "match_explanation", "skill_gap_explanations", "roadmap_explanations", "certification_explanations", "readiness_assessment"]
        missing_keys = [k for k in required_keys if k not in output]
        if missing_keys:
            status = "FAIL"
            print(f"  [FAIL] Missing keys: {missing_keys}")
            
        # B. Match Score Math Check
        match_exp = output.get("match_explanation", {}).get("explanation", "")
        if f" = {gap['match_score']}%" not in match_exp:
            status = "FAIL"
            print(f"  [FAIL] Match score explanation math is incorrect: {match_exp}")
            
        # Print Example Output
        print(f"  Match Score Explanation: {safe(match_exp)}")
        print(f"  Readiness Level: {output.get('readiness_assessment', {}).get('readiness_level')}")
        print(f"  Readiness Reason: {safe(output.get('readiness_assessment', {}).get('reason'))}")
        
        print("\n  Sample Roadmap Dependencies:")
        for r_exp in output.get("roadmap_explanations", [])[:2]:
            print(f"    - {r_exp['skill']}: {safe(r_exp['reason'])}")
            
        if status == "PASS":
            passed_tests += 1
            print(f"\n  [PASS] {role_query} Explainability generated successfully.")


    # ---- FINAL ----
    print("\n\n" + "#" * 70)
    print(f"  FINAL RESULTS: {passed_tests}/{total_tests} tests passed")
    print("#" * 70)


if __name__ == "__main__":
    asyncio.run(run_tests())
