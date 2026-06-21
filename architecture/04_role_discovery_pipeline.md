# Role Discovery Pipeline

How the system searches the Role Catalog for matches.

```mermaid
flowchart LR
    A[Parsed Resume Skills] --> B[Format as String Profile]
    B --> C[SentenceTransformers all-MiniLM-L6-v2]
    C --> D[Generate 384-dimensional Vector]
    D --> E[Query ChromaDB]
    E --> F[Cosine Similarity Calculation]
    F --> G[Return Top K Roles]
```
