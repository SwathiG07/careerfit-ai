# System Flow Diagram

A deeper look into the Clean Architecture structure of the FastAPI backend.

```mermaid
graph TD
    subgraph FastAPI Application
        Routers[API Routers] --> Services[Service Layer]
        Services --> Repos[Repository Layer]
        Services --> External[External Adapters]
        Repos --> Models[SQLAlchemy Models]
        Models --> DB_Engine[Asyncpg Engine]
    end
    
    External --> GeminiAdapter[Gemini Integration]
    External --> Embedder[Sentence Transformers]
    External --> ChromaAdapter[ChromaDB Client]
```
