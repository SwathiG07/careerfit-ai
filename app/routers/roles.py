"""
CareerFit AI — Roles Router

GET /roles/search — Search for roles in the vector database
"""

from fastapi import APIRouter, Depends, Query, status
from app.services.retrieval_engine import RoleRetrievalEngine

router = APIRouter()

_role_retrieval_engine: RoleRetrievalEngine | None = None

def get_role_retrieval_engine() -> RoleRetrievalEngine:
    global _role_retrieval_engine
    if _role_retrieval_engine is None:
        _role_retrieval_engine = RoleRetrievalEngine()
    return _role_retrieval_engine

@router.get(
    "/roles/search",
    response_model=list[dict],
    status_code=status.HTTP_200_OK,
    summary="Search Recommended Roles",
)
async def search_roles(
    query: str = Query(..., description="The career goal or job description query"),
    mode: str = Query("career_goal", description="career_goal or job_description"),
    top_k: int = Query(5, description="Number of results to return"),
):
    engine = get_role_retrieval_engine()
    if mode == "career_goal":
        return engine.search_career_goal(query, top_k=top_k)
    else:
        return engine.search_job_description(query, top_k=top_k)


@router.get(
    "/roles/resolve",
    response_model=dict,
    status_code=status.HTTP_200_OK,
    summary="Intelligent Goal Resolution",
)
async def resolve_role(
    query: str = Query(..., description="User input custom role name"),
):
    engine = get_role_retrieval_engine()
    
    # Semantic search with exact match boosting
    results = engine.search_career_goal(query, top_k=5)
    
    if not results:
        return {"resolved": False, "query": query, "exact_match": None, "closest_roles": []}
        
    top_match = results[0]
    query_lower = query.lower().strip()
    role_name_lower = top_match.get("role_name", "").lower()
    
    # If the user query is literally inside the top role name or vice versa, 
    # or similarity score is extremely high (our boosting adds 1.0, so it'd be capped at 0.9999)
    # The boosting in retrieval_engine caps at 0.9999.
    is_exact = (
        role_name_lower == query_lower or 
        top_match.get("similarity_score", 0.0) >= 0.99
    )
    
    return {
        "resolved": is_exact,
        "query": query,
        "exact_match": top_match if is_exact else None,
        "closest_roles": results
    }
