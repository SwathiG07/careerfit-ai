# Phase 6.3: Role Discovery Engine — Walkthrough

## What Was Built

### Centralized Role Discovery Service
Created [role_discovery_engine.py](file:///c:/Users/SWATHI/Documents/Projects/CareerFit%20AI/careerfit-ai/app/services/role_discovery_engine.py) — an orchestrator for **"Career Goal Mode"** that allows users to input natural language career goals and receive matching role recommendations.

## Architecture

```mermaid
graph LR
    A["User Query<br/>e.g. 'I like AI and coding'"] --> B["RoleDiscoveryEngine"]
    B --> C["RoleRetrievalEngine<br/>(ChromaDB Semantic Search)"]
    C --> D["Top-K Roles<br/>+ Similarity Scores"]
    D --> E{LLM Available?}
    E -->|Yes| F["Gemini generates<br/>personalized explanations"]
    E -->|No| G["Local fallback<br/>generic explanations"]
    F --> H["Final Output JSON"]
    G --> H
```

## Key Features

1. **Semantic Role Retrieval** — Uses ChromaDB with `all-MiniLM-L6-v2` embeddings and `final_roles_kb.csv` to find the most relevant roles for any natural language query.
2. **LLM-Powered Explanations** — When Gemini is available, generates personalized 1-2 sentence explanations connecting the user's words to the role's responsibilities.
3. **Local Fallback** — When LLM is unavailable, provides a deterministic template-based explanation.
4. **Structured Output** — Every result includes: `role_name`, `similarity_score`, `skills[]`, `certifications[]`, `explanation`.

## Output Schema

```json
{
  "query": "I like AI and coding",
  "recommended_roles": [
    {
      "role_name": "AI Agent Developer",
      "similarity_score": 0.5558,
      "skills": ["Docker", "FastAPI", "LangChain", "..."],
      "certifications": ["AWS Certified", "..."],
      "explanation": "AI Agent Developer is highly relevant..."
    }
  ]
}
```

## Test Results — 3/3 PASSED ✅

| Query | #1 Role | #2 Role | #3 Role | Status |
|---|---|---|---|---|
| "I like AI and coding" | AI Agent Developer (0.56) | Game AI Programmer (0.53) | AI Research Engineer (0.52) | ✅ |
| "I want a high paying cloud career" | Cloud Administrator (0.57) | Cloud Engineer (0.55) | Cloud AI Engineer (0.54) | ✅ |
| "I enjoy designing interfaces" | UI Designer (0.53) | AI UX Designer (0.50) | UX Designer (0.48) | ✅ |

## Files Changed

| File | Action |
|---|---|
| [role_discovery_engine.py](file:///c:/Users/SWATHI/Documents/Projects/CareerFit%20AI/careerfit-ai/app/services/role_discovery_engine.py) | NEW — 139 lines |
| [test_role_discovery.py](file:///c:/Users/SWATHI/Documents/Projects/CareerFit%20AI/careerfit-ai/tests/test_role_discovery.py) | NEW — 80 lines |

## Cumulative System Status

| Phase | Component | Status |
|---|---|---|
| 6.1 | Skill Normalization Service | ✅ Complete |
| 6.1B | Resume Skill Extraction Audit | ✅ Complete |
| 6.1C | Production Resume Intelligence Layer | ✅ Complete |
| 6.2 | Explainability Engine | ✅ Complete |
| 6.3 | Role Discovery Engine | ✅ Complete |
