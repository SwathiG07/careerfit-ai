# Deployment & Environment Guide

This guide details how to set up, deploy, and troubleshoot the CareerFit AI environment.

---

## 1. Environment Setup

Before starting, you must configure the environment variables.

1. Create a `.env` file in the root directory:
   ```bash
   cp .env.example .env
   ```

2. Populate the required values:
   ```ini
   # Database Configurations
   POSTGRES_USER=careerfit_user
   POSTGRES_PASSWORD=secure_password
   POSTGRES_DB=careerfit_db
   DATABASE_URL=postgresql+asyncpg://careerfit_user:secure_password@careerfit_db:5432/careerfit_db

   # API Keys
   GEMINI_API_KEY=your_google_gemini_api_key
   YOUTUBE_API_KEY=your_google_cloud_youtube_key

   # Service Links
   API_URL=http://careerfit_api:8000
   ```

---

## 2. Docker Deployment Guide (Production / Standard)

The recommended way to run CareerFit AI is via Docker.

**Prerequisites:**
* Docker
* Docker Compose

**Steps:**
1. Ensure Docker daemon is running.
2. From the project root, build and start the containers:
   ```bash
   docker-compose up -d --build
   ```
3. Verify the services are healthy:
   ```bash
   docker-compose ps
   ```
4. Access the application:
   * **Frontend:** `http://localhost:8501`
   * **Backend Docs:** `http://localhost:8000/docs`

---

## 3. Local Development Setup (Without Docker)

If you wish to develop without Docker containers (e.g., for faster debugging):

**Prerequisites:**
* Python 3.11+
* Local PostgreSQL Server

**Backend Setup:**
```bash
# Setup virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Update .env to point to localhost DB
# DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/careerfit_db

# Run FastAPI
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**Frontend Setup:**
```bash
# Open a new terminal
source venv/bin/activate
cd frontend

# Update .env (or environment variables) for API URL
# API_URL=http://localhost:8000

# Run Streamlit
streamlit run streamlit_app.py
```

---

## 4. Troubleshooting Guide

### Common Errors

1. **`ConnectionRefusedError` in Streamlit**
   * **Cause**: Frontend cannot reach the Backend.
   * **Solution**: Check if `careerfit_api` is running (`docker ps`). Ensure `API_URL` in `.env` is exactly `http://careerfit_api:8000` (when using Docker).

2. **`fpdf.errors.FPDFException: Not enough horizontal space`**
   * **Cause**: PDF generation failed due to a formatting overflow with bullet points.
   * **Solution**: Ensure you are using the latest rebuilt API container image, where the `pdf.set_x(10)` fix was implemented.

3. **`422 Unprocessable Entity` on Upload**
   * **Cause**: Pydantic schema validation failure.
   * **Solution**: Ensure the uploaded file is a standard PDF and that the `full_name` form field is provided.

4. **Empty Roles in Sidebar**
   * **Cause**: The `roles_master.csv` file was not successfully mounted or indexed.
   * **Solution**: Rebuild the frontend/backend to ensure `/app/data/processed/roles_master.csv` exists. Check API logs for ChromaDB indexing errors.

### Recovery Procedures

If the database or vector store enters an inconsistent state, you can completely wipe and restart the environment:

```bash
# 1. Stop and remove containers, networks, AND VOLUMES
docker-compose down -v

# 2. Rebuild and start from a clean slate
docker-compose up -d --build
```
*Note: This will delete all user data, parsed resumes, and cached AI responses.*
