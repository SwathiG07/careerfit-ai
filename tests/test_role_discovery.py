"""
Role Discovery Engine Tests

Tests the semantic retrieval and explanation generation 
for natural language career goals.
"""
import sys
import os
import asyncio
import json

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.role_discovery_engine import RoleDiscoveryEngine

async def run_tests():
    print("\n" + "#" * 70)
    print("  CAREERFIT AI -- ROLE DISCOVERY EVALUATION")
    print("#" * 70)

    engine = RoleDiscoveryEngine()
    
    queries = [
        "I like AI and coding",
        "I want a high paying cloud career",
        "I enjoy designing interfaces"
    ]
    
    total_tests = 0
    passed_tests = 0
    
    for query in queries:
        total_tests += 1
        print(f"\n==================================================")
        print(f"  QUERY: \"{query}\"")
        print(f"==================================================")
        
        result = await engine.discover_roles(query, top_k=3)
        
        roles = result.get("recommended_roles", [])
        
        status = "PASS"
        if not roles:
            status = "FAIL"
            print("  [FAIL] No roles returned.")
        else:
            # Print the roles
            for i, r in enumerate(roles):
                print(f"  {i+1}. {r['role_name']} (Score: {r['similarity_score']})")
                print(f"     Skills: {', '.join(r['skills'][:5])}...")
                print(f"     Reason: {r['explanation']}\n")
                
            # Perform basic validation on results
            top_role_lower = roles[0]["role_name"].lower()
            
            if "ai" in query.lower() and not any(kw in top_role_lower for kw in ["ai", "machine learning", "data"]):
                status = "FAIL"
                print("  [FAIL] Expected AI/ML/Data roles for AI query.")
                
            if "cloud" in query.lower() and not any(kw in top_role_lower for kw in ["cloud", "devops", "aws", "infrastructure"]):
                status = "FAIL"
                print("  [FAIL] Expected Cloud/Devops roles for Cloud query.")
                
            if "design" in query.lower() and not any(kw in top_role_lower for kw in ["ui", "ux", "design", "frontend"]):
                status = "FAIL"
                print("  [FAIL] Expected UI/UX/Design roles for Design query.")
                
        if status == "PASS":
            passed_tests += 1
            print(f"  [PASS] Discovery successful for query.")
            
    # ---- FINAL ----
    print("\n\n" + "#" * 70)
    print(f"  FINAL RESULTS: {passed_tests}/{total_tests} tests passed")
    print("#" * 70)


if __name__ == "__main__":
    asyncio.run(run_tests())
