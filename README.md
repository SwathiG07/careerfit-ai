<div align="center">
  <h1>🚀 CareerFit AI</h1>
  <p><strong>An Intelligent, End-to-End Career Transition & Upskilling Platform</strong></p>
  <p><i>Powered by FastAPI, PostgreSQL, ChromaDB Semantic Search, and Google Gemini 2.0</i></p>
</div>

---

## 📖 Project Overview
**CareerFit AI** is a production-grade, containerized AI platform designed to eliminate the guesswork from career transitions. By strictly enforcing structured LLM outputs and leveraging localized vector search, the platform evaluates a candidate's unstructured PDF resume against a catalog of 200+ tech roles, pinpointing exact skill gaps and generating highly customized, dynamic 90-day learning roadmaps.

## ⚠️ The Problem
Job seekers face significant challenges when pivoting tech careers:
1. **The ATS Black Hole:** Applicants do not understand why they fail Applicant Tracking Systems (ATS) filters.
2. **Title Bias:** Job hunting relies heavily on exact title matches rather than underlying skill competencies.
3. **Overwhelming Resources:** The internet is flooded with tutorials, making it nearly impossible to find a structured, granular, and targeted curriculum.

## 💡 The Solution
CareerFit AI solves this by introducing **Title-Agnostic Career Matching**. It completely bypasses job titles, extracting a user's raw abilities and mapping them geometrically in a vector space (using ChromaDB) against industry standards. It then acts as an automated, personalized career coach, utilizing Google Gemini to highlight specific gaps, curate YouTube tutorials, rewrite ATS bullet points, and simulate technical interviews.

---

## ✨ Key Features
* **Intelligent PDF Resume Parsing:** Extracts skills, experience, and education from complex PDFs into strict JSON schemas.
* **Semantic Role Discovery:** Cosine-similarity vector search to find optimal tech roles based on current abilities.
* **Granular Gap Analysis:** High/Medium/Low priority gap identification with AI reasoning.
* **Dynamic 90-Day Roadmap:** Week-by-week curriculum mapped dynamically to real YouTube tutorials.
* **ATS Resume Studio:** Interactive tool to rewrite bullet points using the Google XYZ format.
* **Interactive Interview Lab:** Real-time simulated technical/behavioral interviews graded against the STAR method.
* **Executive PDF Export:** Compiles all data into a professional, downloadable FPDF report.

---

## 🛠️ Technical Highlights & Recruiter Guide

This project was architected to demonstrate deep full-stack engineering, strict data validation, and practical Applied AI. 

### Why This Project Stands Out:
* **True Full-Stack Microservices:** This is not a thin wrapper around OpenAI. It features a complete asynchronous FastAPI backend, a highly interactive Streamlit UI, and an ACID-compliant PostgreSQL database.
* **Local Semantic Search:** Instead of relying entirely on external LLMs for search, it utilizes a local HuggingFace embedding model (`all-MiniLM-L6-v2`) and ChromaDB. This drastically reduces latency and API costs while demonstrating proficiency with Vector Databases.
* **Unstructured to Structured Pipeline:** Handling unstructured PDF text is notoriously brittle. This system enforces strict Pydantic models through Gemini to ensure predictable, database-ready JSON ingestion.
* **Asynchronous I/O:** The entire backend utilizes asynchronous Python (`async`/`await`) with `asyncpg` to prevent the event loop from blocking during heavy database or AI I/O operations.
* **Production-Ready Containerization:** The complete stack (UI, API, DB, Vector Store) is orchestrated using Docker Compose with dedicated persistent volumes and isolated bridge networks.

### Technology Stack
* **Frontend:** Streamlit, Plotly
* **Backend:** Python 3.11, FastAPI, Pydantic, Uvicorn
* **Database:** PostgreSQL, Asyncpg, SQLAlchemy, Alembic
* **Vector Store:** ChromaDB
* **Machine Learning:** Google Gemini 2.0 Flash, SentenceTransformers (`all-MiniLM-L6-v2`)
* **Infrastructure:** Docker, Docker Compose
* **Document Processing:** PyMuPDF, FPDF2

---

## 🏗️ Architecture

*(For detailed architectural diagrams, please see the `docs/architecture/` folder)*

```mermaid
graph TD
    User([End User]) -->|HTTP| UI[Streamlit UI]
    UI -->|REST API| API[FastAPI Backend]
    
    API -->|Asyncpg| DB[(PostgreSQL)]
    API -->|Vector Search| VectorStore[(ChromaDB)]
    API -->|Prompting| Gemini((Google Gemini API))
    API -->|Video Fetch| YouTube((YouTube Data API))
```

---

## 🚀 Docker Setup (Recommended)

1. **Clone the repository:**
   ```bash
   git clone https://github.com/SwathiG07/careerfit-ai.git
   cd careerfit-ai
   ```

2. **Configure Environment Variables:**
   ```bash
   cp .env.example .env
   # Add your GEMINI_API_KEY and YOUTUBE_API_KEY
   ```

3. **Deploy the Stack:**
   ```bash
   docker-compose up -d --build
   ```

4. **Access the App:**
   * Frontend: `http://localhost:8501`
   * API Docs: `http://localhost:8000/docs`

---

## 💻 Local Setup (Without Docker)

If you prefer to run the environment locally for debugging:

```bash
# 1. Setup Virtual Environment
python -m venv venv
source venv/bin/activate

# 2. Install Dependencies
pip install -r requirements.txt

# 3. Start the Backend (Requires a local Postgres instance)
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# 4. Start the Frontend (New Terminal)
cd frontend
streamlit run streamlit_app.py
```

---

## 📂 Folder Structure

```text
careerfit-ai/
├── app/                  # FastAPI Backend (Routers, Services, DB Models)
├── frontend/             # Streamlit UI & Components
├── data/                 # ChromaDB Vector Store & Raw CSVs
├── docs/                 # Extensive Project Documentation
├── architecture/         # System Flow & Pipeline Diagrams
├── screenshots/          # Application Screenshots
├── tests/                # Testing suite & mock data
├── docker-compose.yml    # Infrastructure Orchestration
├── Dockerfile.api        # Backend Container
└── Dockerfile.streamlit  # Frontend Container
```

---

## 🔮 Future Improvements
* **OAuth2 Authentication:** Implement secure user login via Google/GitHub to manage long-term candidate profiles.
* **Streaming Responses:** Convert FastAPI endpoints to return Server-Sent Events (SSE) so the Streamlit UI streams AI generation in real-time, improving UX.
* **Cloud Deployment:** Migrate from local Docker Compose to AWS ECS (Fargate) with a managed Amazon RDS PostgreSQL instance.

## 🎓 Lessons Learned
* **LLMs Require Guardrails:** Early iterations of the resume parser failed because the LLM would occasionally return markdown wrappers around the JSON. Implementing strict Pydantic validation loops was critical for stability.
* **Vector Dimensionality:** Transitioning to `all-MiniLM-L6-v2` provided a perfect balance; it generated 384-dimensional vectors that were incredibly fast to query locally without sacrificing semantic accuracy for tech roles.
* **Container Persistence:** Understanding exactly how Docker volumes map file ownership was essential when persisting the ChromaDB SQLite files across container restarts.
