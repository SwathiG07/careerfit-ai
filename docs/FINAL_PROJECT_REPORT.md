# Final Project Report

## 1. Final Architecture Summary
CareerFit AI is a robust, containerized, multi-tier application.
* **Frontend Layer**: Streamlit provides a highly interactive, stateful web interface.
* **Backend Layer**: FastAPI handles high-concurrency RESTful requests using asynchronous Python (`async`/`await`).
* **Database Layer**: PostgreSQL (via asyncpg and SQLAlchemy) provides ACID-compliant relational storage for user profiles and historical analyses.
* **AI & Search Layer**: A hybrid approach utilizing Google Gemini 2.0 Flash for generative tasks (gap analysis, roadmap creation, interview simulation) and ChromaDB with `sentence-transformers` for local, fast semantic vector search.

## 2. Features Implemented
* **PDF Resume Parsing**: Deep extraction of unstructured data into strict JSON schemas.
* **Semantic Role Discovery**: Title-agnostic career matching based on technical skills.
* **AI Gap Analysis**: Granular identification of missing competencies.
* **Dynamic Roadmaps**: Actionable, week-by-week upskilling plans.
* **Resource Engine**: Automated YouTube tutorial curation via API.
* **Resume Studio**: ATS-focused bullet point optimization.
* **Interview Lab**: Simulated technical and behavioral interview environments.
* **PDF Export**: Professional generation of multi-page offline reports.

## 3. Technical Challenges Solved
1. **Unstructured Data Parsing**: PDF resumes come in thousands of formats. Solving this required utilizing an LLM (Gemini) strictly constrained by a Pydantic schema to guarantee predictable database writes.
2. **Title Bias in Job Hunting**: Standard text searches fail when matching skills to roles. Solving this required implementing a local vector database (ChromaDB) to map semantic similarities between a candidate's abilities and industry requirements.
3. **PDF Generation Overflow**: Generating dynamic PDFs with FPDF resulted in X-coordinate creeping and layout crashes on large datasets. Solved by implementing strict margin resets and algorithmic bullet-point wrapping.
4. **Asynchronous I/O**: Ensuring the FastAPI server didn't block during heavy AI generation required careful implementation of `asyncpg` and avoiding blocking operations in the event loop.

## 4. Key Engineering Decisions
* **Choosing ChromaDB over pgvector**: While Postgres could handle vectors via `pgvector`, utilizing ChromaDB kept the vector storage localized, file-based, and significantly simpler to initialize within the Docker environment without requiring custom Postgres images.
* **Using Streamlit**: Opted for Streamlit over React/Vue to drastically accelerate UI development, allowing focus to remain heavily on the AI logic and backend architecture while still delivering a professional dashboard.
* **Docker Containerization**: Enforced Docker from day one. This eliminated "it works on my machine" errors and ensured seamless orchestration between the UI, API, and Database.

## 5. Lessons Learned
* **LLM Prompts are Code**: Generative AI requires treating prompts like strict functions. Providing negative constraints (what *not* to do) is just as important as positive instructions.
* **State Management is Critical**: In Streamlit, managing complex data structures across multiple interactive pages required a deep understanding of `st.session_state` to prevent data loss on re-renders.
* **Logging Saves Hours**: Implementing robust, verbose logging in the FastAPI backend was the only way to effectively trace 500 Internal Server Errors back to their source when interacting with asynchronous LLM streams and third-party APIs.

## 6. Production Readiness Assessment
CareerFit AI is currently at an **MVP (Minimum Viable Product) Production Stage**.
* **Scalability**: The Dockerized architecture allows for horizontal scaling of the FastAPI backend.
* **Performance**: Vector searches are near-instantaneous. LLM generation times are acceptable but could be optimized via streaming responses.
* **Next Steps for Enterprise**: Implement OAuth2 user authentication, connect to a managed PostgreSQL instance (e.g., AWS RDS), and deploy the containers to a managed orchestration service (e.g., AWS ECS or Kubernetes).
