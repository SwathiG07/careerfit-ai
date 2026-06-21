import asyncio
import json
import os
import sys

# Add project root to sys.path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.services.interview_engine import InterviewEngine
from app.services.retrieval_engine import RoleRetrievalEngine
from app.db.database import Base, engine

async def run_validation():
    # Initialize engine
    retrieval = RoleRetrievalEngine()
    engine_svc = InterviewEngine(retrieval)

    mock_resume = {
        "skills": ["Python", "Docker", "AWS"],
        "experience": [{"title": "Software Engineer"}],
        "projects": []
    }
    target_role = "Backend Developer"
    
    difficulties = ["Beginner", "Intermediate", "Advanced"]
    
    results = {}
    for diff in difficulties:
        print(f"\\n{'='*50}")
        print(f"Testing Difficulty: {diff}")
        print(f"{'='*50}")
        try:
            setup = await engine_svc.generate_interview_setup(
                parsed_resume=mock_resume,
                target_role=target_role,
                difficulty=diff,
                num_questions=2,
                gap_analysis=None,
                studio_analysis=None
            )
            print(f"Readiness Score generated: {setup.readiness_score}")
            for idx, q in enumerate(setup.questions):
                print(f"\\nQ{idx+1}: {q.question_text}")
                print(f"Focus Area: {q.focus_area}")
                print(f"Expected Concepts: {', '.join(q.expected_concepts)}")
        except Exception as e:
            print(f"Error: {e}")

if __name__ == "__main__":
    asyncio.run(run_validation())
