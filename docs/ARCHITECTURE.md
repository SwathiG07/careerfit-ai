# System Architecture Documentation

## 1. High-Level Architecture Diagram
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

## 2. Component Architecture Diagram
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

## 3. Data Flow Diagram
How data moves through the core system upon a new user uploading a resume.

```mermaid
flowchart LR
    A[PDF Upload] --> B[PyPDF2/pdfplumber Parser]
    B --> C[Raw Text Extraction]
    C --> D[Gemini Schema Extraction]
    D --> E[JSON Resume Profile]
    E --> F[Database Persistence]
    E --> G[Embedding Generation]
    G --> H[ChromaDB Vector Matching]
```

## 4. Request Lifecycle Diagram
A standard API request lifecycle (e.g., fetching an analysis).

```mermaid
sequenceDiagram
    participant C as Client (Streamlit)
    participant R as Router (FastAPI)
    participant S as Service
    participant Repo as Repository
    participant DB as PostgreSQL
    
    C->>R: GET /analysis/{id}
    R->>S: get_analysis(id)
    S->>Repo: fetch_by_id(id)
    Repo->>DB: SELECT * FROM analysis WHERE id = ?
    DB-->>Repo: Async Record Data
    Repo-->>S: ORM Model
    S-->>R: Pydantic Schema
    R-->>C: 200 OK (JSON)
```

## 5. Resume Processing Pipeline Diagram
The exact pipeline used when a user uploads a PDF.

```mermaid
flowchart TD
    Start([Upload PDF]) --> Val[Validate File Size & Type]
    Val --> Store[Save to /uploads]
    Store --> Read[Read bytes using PyMuPDF/pdfplumber]
    Read --> Clean[Clean special characters & whitespace]
    Clean --> Prompt[Construct Gemini Extraction Prompt]
    Prompt --> Gemini[Call gemini-2.0-flash]
    Gemini --> Parse[Parse JSON Output]
    Parse --> DB[Save Resume Entity to DB]
    DB --> End([Return Parsed Schema to UI])
```

## 6. Role Discovery Pipeline Diagram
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

## 7. Interview Lab Pipeline Diagram
The flow for generating dynamic interview questions.

```mermaid
flowchart TD
    A[Target Role] --> B{Interview Type?}
    B -->|Technical| C[Extract Missing Skills]
    B -->|Behavioral| D[Extract Resume Weaknesses]
    C --> E[Construct Scenario Prompt]
    D --> E
    E --> F[Gemini Generation]
    F --> G[Return 5 Targeted Questions]
    G --> H[User Submits Answer]
    H --> I[Gemini Evaluates Answer vs STAR Method]
    I --> J[Return Score & Feedback]
```

## 8. Executive Report Generation Pipeline
How the final PDF is compiled and styled.

```mermaid
sequenceDiagram
    participant UI as Streamlit
    participant API as Report Router
    participant Eng as ExecutiveReportEngine
    participant FPDF as PDFReportService
    
    UI->>API: POST /report/download (JSON Data)
    API->>Eng: Validate payload
    Eng->>FPDF: generate_executive_pdf(data_dict)
    FPDF->>FPDF: Setup FPDF2 Instance
    FPDF->>FPDF: set_auto_page_break(auto=True)
    FPDF->>FPDF: render_career_summary()
    FPDF->>FPDF: render_gap_analysis()
    Note over FPDF: Uses hanging indents & multi_cell for wrapping
    FPDF->>FPDF: render_roadmap()
    FPDF->>API: Return PDF Bytes
    API->>UI: 200 OK (application/pdf)
```
