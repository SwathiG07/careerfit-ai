# High-Level Architecture Diagram

This diagram illustrates the macro-level systems involved in CareerFit AI.

```mermaid
graph TD
    User([End User]) -->|HTTP / WebSockets| UI[Frontend: Streamlit UI]
    UI -->|REST API Calls| API[Backend: FastAPI Server]
    
    API -->|Read / Write| DB[(PostgreSQL Database)]
    API -->|Vector Retrieval| VectorStore[(ChromaDB)]
    API -->|Prompts / Generation| Gemini((Google Gemini API))
    API -->|Video Search| YouTube((YouTube Data API))
    API -->|File Storage| LocalFS[Local File System / Uploads]
```
