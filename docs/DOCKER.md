# Docker Architecture & Operations Documentation

CareerFit AI is entirely containerized to ensure identical behavior across development, testing, and production environments.

---

## 1. Container Architecture Diagram

```mermaid
graph TD
    subgraph Docker Host
        subgraph Network: careerfit_network [Bridge Network]
            UI[careerfit_frontend<br/>Port: 8501]
            API[careerfit_api<br/>Port: 8000]
            DB[(careerfit_db<br/>Port: 5432)]
            
            UI -->|HTTP| API
            API -->|TCP/Asyncpg| DB
        end
        
        Vol1[(Volume: db_data)] -.-> DB
        Vol2[(Volume: uploads)] -.-> API
        Vol3[(Volume: chroma_db)] -.-> API
        Vol4[(Volume: hf_cache)] -.-> API
    end
    
    User((End User)) -->|Browser: 8501| UI
```

---

## 2. Docker Compose Structure

The platform is orchestrated via `docker-compose.yml`.

### Services
1. **`careerfit_db`**: 
   * **Image**: `postgres:15-alpine`
   * **Purpose**: Runs the relational database.
   * **Healthcheck**: Uses `pg_isready` to ensure the DB is accepting connections before the API starts.

2. **`careerfit_api`**: 
   * **Build**: `./backend` (or root `Dockerfile.api`)
   * **Purpose**: FastAPI backend server.
   * **Dependencies**: Depends on `careerfit_db` being `healthy`.
   * **Healthcheck**: Uses `curl` against `/health` endpoint.

3. **`careerfit_frontend`**: 
   * **Build**: `./frontend` (or root `Dockerfile.frontend`)
   * **Purpose**: Streamlit UI.
   * **Dependencies**: Depends on `careerfit_api` being `healthy`.

---

## 3. Volumes

Persistent data is managed through local Docker volumes to ensure data survives container restarts:
* **`db_data`**: Mapped to `/var/lib/postgresql/data` in the `careerfit_db` container. Stores PostgreSQL tables.
* **`uploads`**: Mapped to `/app/uploads` in the `careerfit_api` container. Stores temporarily uploaded PDF resumes.
* **`chroma_db`**: Mapped to `/app/data/chroma_db` in the `careerfit_api` container. Persists the Vector Store.
* **`hf_cache`**: Mapped to `/app/.hf_cache` in the `careerfit_api` container. Caches the SentenceTransformer models (e.g., `all-MiniLM-L6-v2`) so they aren't re-downloaded on every container restart.

---

## 4. Networking

All containers are placed on a custom bridge network named `careerfit_network`.
* **DNS Resolution**: Containers resolve each other by their service names. 
* **Example**: The frontend connects to the backend using `http://careerfit_api:8000`. The backend connects to the database using `postgresql+asyncpg://user:pass@careerfit_db:5432/dbname`.

---

## 5. Environment Variables

Environment variables are passed into the containers via a `.env` file at the root directory.

**Key Variables:**
* `POSTGRES_USER` / `POSTGRES_PASSWORD` / `POSTGRES_DB`
* `DATABASE_URL` (Asyncpg connection string)
* `GEMINI_API_KEY` (Required for LLM generation)
* `YOUTUBE_API_KEY` (Required for Roadmap resources)
* `API_URL` (Used by the frontend to reach the backend)

---

## 6. Build Process

The project uses Multi-Stage Dockerfiles to keep image sizes small.

### API Dockerfile (`Dockerfile.api`)
1. **Base**: `python:3.11-slim`
2. **Dependencies**: Installs build-essential and PostgreSQL libraries.
3. **Pip**: Installs PyTorch (CPU-only to save space) and `requirements.txt`.
4. **Security**: Creates a non-root `careerfit` user and group.
5. **Permissions**: Asserts ownership of `/app/data` and `/app/uploads` to the `careerfit` user.
6. **Execution**: Runs `uvicorn` as the non-root user.

### Frontend Dockerfile (`Dockerfile.frontend`)
1. **Base**: `python:3.11-slim`
2. **Dependencies**: Installs `streamlit` and `requests`.
3. **Execution**: Exposes port 8501 and runs `streamlit run app.py`.

---

## 7. Deployment Process

To deploy the entire stack from scratch:

```bash
# 1. Ensure .env is populated
cp .env.example .env

# 2. Build images and start containers in the background
docker-compose up -d --build

# 3. Verify health
docker ps

# 4. View logs if necessary
docker-compose logs -f
```
