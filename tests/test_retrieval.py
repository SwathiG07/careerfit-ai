"""
Retrieval Engine Evaluation Tests
Tests semantic search quality for both Career Goal and Job Description modes.
"""
import sys
import os
import time

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.retrieval_engine import RoleRetrievalEngine


def safe(text):
    """Sanitize text for Windows cp1252 console output."""
    if not text:
        return ""
    return text.encode('ascii', 'replace').decode('ascii')


def print_results(query, results, mode, expected=None):
    """Pretty print search results."""
    print("\n" + "=" * 80)
    print(f"  MODE: {mode}")
    print(f"  QUERY: \"{safe(query)}\"")
    print("=" * 80)

    if not results:
        print("  [!] No results returned!")
        return False

    for i, r in enumerate(results, 1):
        score_pct = r['similarity_score'] * 100
        skills_text = safe(r['skills'][:100]) + ('...' if len(r['skills']) > 100 else '')
        certs_text = safe(r['certifications'][:80]) if r['certifications'] else 'N/A'
        print(f"\n  #{i}  {safe(r['role_name'])}")
        print(f"      Similarity: {score_pct:.1f}%")
        print(f"      Skills:     {skills_text}")
        print(f"      Certs:      {certs_text}")
        print(f"      Source:     {safe(r['source'])}")

    if expected:
        retrieved_roles = [r['role_name'].lower() for r in results]
        hits = []
        misses = []
        for exp in expected:
            found = any(exp.lower() in role for role in retrieved_roles)
            if found:
                hits.append(exp)
            else:
                misses.append(exp)

        print(f"\n  --- Evaluation ---")
        print(f"  [PASS] Found ({len(hits)}/{len(expected)}): {', '.join(hits) if hits else 'None'}")
        if misses:
            print(f"  [MISS] Missing: {', '.join(misses)}")
        return len(misses) == 0
    return True


def run_tests():
    print("\n" + "#" * 80)
    print("  CAREERFIT AI -- SEMANTIC RETRIEVAL ENGINE EVALUATION")
    print("#" * 80)

    engine = RoleRetrievalEngine(
        db_path=os.path.join("data", "chroma_db"),
        csv_path=os.path.join("data", "processed", "final_roles_kb.csv")
    )

    print("\n[*] Building ChromaDB index...")
    start = time.time()
    count = engine.build_index()
    elapsed = time.time() - start
    print(f"[OK] Indexed {count} roles in {elapsed:.2f}s")

    total_tests = 0
    passed_tests = 0

    # MODE A: Career Goal Tests
    career_goal_tests = [
        {
            "query": "AI Engineer",
            "expected": ["AI Engineer", "Machine Learning Engineer", "Generative AI Engineer"]
        },
        {
            "query": "LLM Engineer",
            "expected": ["LLM Engineer", "Generative AI Engineer"]
        },
        {
            "query": "Prompt Engineer",
            "expected": ["Prompt Engineer"]
        },
        {
            "query": "RAG Engineer",
            "expected": ["RAG Engineer"]
        },
        {
            "query": "MLOps Engineer",
            "expected": ["MLOps Engineer"]
        },
        {
            "query": "UI/UX Developer",
            "expected": ["UI", "UX", "Frontend"]
        },
        {
            "query": "Data Scientist",
            "expected": ["Data Scientist"]
        },
        {
            "query": "Cloud Engineer",
            "expected": ["Cloud"]
        },
        {
            "query": "DevOps Engineer",
            "expected": ["DevOps"]
        },
        {
            "query": "I want a high paying AI job",
            "expected": ["AI", "Machine Learning"]
        },
        {
            "query": "I want to work in cloud",
            "expected": ["Cloud"]
        },
        {
            "query": "I am interested in machine learning",
            "expected": ["Machine Learning"]
        },
        {
            "query": "I want to become Data Scientist",
            "expected": ["Data Scientist"]
        },
        {
            "query": "I want high package AI job",
            "expected": ["AI"]
        },
    ]

    print("\n\n" + "-" * 80)
    print("  MODE A: CAREER GOAL TESTS")
    print("-" * 80)

    for test in career_goal_tests:
        total_tests += 1
        results = engine.search_career_goal(test["query"])
        ok = print_results(test["query"], results, "Career Goal", test["expected"])
        if ok:
            passed_tests += 1

    # MODE B: Job Description Test
    print("\n\n" + "-" * 80)
    print("  MODE B: JOB DESCRIPTION TESTS")
    print("-" * 80)

    jd_test = {
        "query": """We are looking for a Machine Learning Engineer to join our AI team.
You will design and deploy ML models using Python, PyTorch, and TensorFlow.
Experience with AWS SageMaker, Docker, Kubernetes, and MLflow is required.
You should have strong knowledge of deep learning, NLP, and computer vision.
BS/MS in Computer Science or related field required.""",
        "expected": ["Machine Learning", "Deep Learning", "AI"]
    }

    total_tests += 1
    results = engine.search_job_description(jd_test["query"])
    ok = print_results("Full JD (ML Engineer)", results, "Job Description", jd_test["expected"])
    if ok:
        passed_tests += 1

    # FINAL SUMMARY
    print("\n\n" + "#" * 80)
    print(f"  FINAL RESULTS: {passed_tests}/{total_tests} tests passed")
    print("#" * 80)
    if passed_tests == total_tests:
        print("  ALL TESTS PASSED!")
    else:
        print(f"  {total_tests - passed_tests} test(s) had missing expected roles in top 5.")
    print("")


if __name__ == "__main__":
    run_tests()
