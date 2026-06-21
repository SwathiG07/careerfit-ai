# Database & Storage Documentation

CareerFit AI utilizes a hybrid data storage architecture:
1. **PostgreSQL** for relational data (Candidates, Resumes, Analyses).
2. **ChromaDB** for vector embeddings and semantic role matching.

---

## 1. PostgreSQL Schema

### Tables & Relationships

* **`candidates`**: Stores core user identity.
* **`resumes`**: Stores parsed JSON representations of uploaded PDFs. A candidate can have multiple resumes.
* **`analyses`**: Stores the results of an AI gap analysis against a specific target role. A resume can have multiple analyses.

### Entity Relationship Diagram (ERD)

```mermaid
erDiagram
    CANDIDATES {
        uuid id PK
        string email UK
        string full_name
        datetime created_at
        datetime updated_at
    }
    
    RESUMES {
        uuid id PK
        uuid candidate_id FK
        string original_filename
        jsonb parsed_data "Skills, Exp, Edu, Projects"
        datetime created_at
    }
    
    ANALYSES {
        uuid id PK
        uuid resume_id FK
        string target_role
        float similarity_score
        jsonb gap_data "Missing skills & priorities"
        jsonb roadmap_data "Week-by-week plan"
        datetime created_at
    }
    
    CANDIDATES ||--o{ RESUMES : "owns"
    RESUMES ||--o{ ANALYSES : "generates"
```

### Indexing Strategy
* **Primary Keys**: UUIDs with automatic `gen_random_uuid()` indexing for fast point lookups.
* **Foreign Keys**: B-Tree indexes on `candidate_id` and `resume_id` to optimize cascading lookups and joins.
* **JSONB Fields**: GIN (Generalized Inverted Index) compatibility available for `parsed_data` and `gap_data` to allow for deep JSON querying if needed.
* **Uniqueness**: Unique B-Tree index on `candidates.email`.

### Persistence Strategy
* Handled via **SQLAlchemy 2.0 (Async)** mapping.
* Connected using **asyncpg** for non-blocking I/O.
* Database schema migrations are version-controlled using **Alembic**.

---

## 2. ChromaDB Documentation (Vector Store)

### Purpose
ChromaDB serves as the localized vector database used to instantly discover and recommend roles based on a candidate's extracted skill profile.

### Collections
* **Collection Name**: `roles_collection`
* **Contents**: 200+ technology and product roles (e.g., Software Engineer, Data Scientist, DevOps Architect).
* **Metadata stored**: `{ "role": "Machine Learning Engineer", "description": "Builds and deploys ML models", "skills": "Python, TensorFlow, PyTorch, SQL" }`

### Embedding Generation
* **Model**: `all-MiniLM-L6-v2` via the `sentence-transformers` library.
* **Dimension**: 384 dimensions.
* **Process**: The string representing the candidate's skills is passed through the model to generate a 384-length float array.

### Storage Structure
* **Persistence Directory**: `/app/data/chroma_db` (mapped to a Docker Volume).
* Uses SQLite under the hood to store metadata and HNSW (Hierarchical Navigable Small World) graphs to store the vector embeddings for rapid Approximate Nearest Neighbor (ANN) search.

### Semantic Retrieval Flow (Role Recommendation)
1. **Input**: Candidate's resume is parsed, extracting a flat list of technical skills.
2. **Embedding**: Skills are joined into a single string: `"Python, Java, React, SQL..."`.
3. **Encoding**: The `EmbeddingsService` converts the string into a vector.
4. **Querying**: ChromaDB is queried with `collection.query(query_embeddings=[vector], n_results=5)`.
5. **Output**: The closest 5 matching roles are returned based on Cosine Similarity/L2 distance.
