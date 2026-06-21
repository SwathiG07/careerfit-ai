# API Reference Documentation

CareerFit AI exposes a RESTful backend built with FastAPI. All endpoints return JSON unless otherwise specified.

---

## 1. System Health

### `GET /health`
Checks the health of the API and database.
* **Method**: `GET`
* **Request Body**: None
* **Example Response**:
  ```json
  {
    "status": "healthy",
    "app": "CareerFit AI",
    "version": "1.0.0",
    "environment": "development",
    "database": "healthy"
  }
  ```
* **Error Handling**: `503 Service Unavailable` if the database cannot be reached.

---

## 2. Resume Management

### `POST /resumes/upload`
Uploads a PDF resume, parses its contents via Gemini, and persists it to the database.
* **Method**: `POST`
* **Content-Type**: `multipart/form-data`
* **Request Body**:
  * `file`: (Binary PDF)
  * `full_name`: string
  * `email`: string
  * `phone`: string (optional)
* **Example Response**:
  ```json
  {
    "candidate_id": "c1a2b3c4...",
    "resume_id": "r5d6e7f8...",
    "parsed_data": {
      "skills": ["Python", "Docker", "AWS"],
      "experience": [...],
      "education": [...]
    }
  }
  ```
* **Error Handling**: 
  * `400 Bad Request`: If the file is not a PDF.
  * `413 Payload Too Large`: If the PDF exceeds 10MB.

---

## 3. Role Discovery

### `GET /roles/search`
Queries the ChromaDB vector store to find tech roles that closely match a provided comma-separated list of skills.
* **Method**: `GET`
* **Query Parameters**:
  * `skills` (string): e.g., "Python, FastApi, Docker"
  * `top_k` (int, default=5): Number of roles to return.
* **Example Response**:
  ```json
  {
    "roles": [
      {
        "role": "Backend Engineer",
        "description": "Develops server-side logic...",
        "similarity_score": 0.89
      }
    ]
  }
  ```

---

## 4. Gap Analysis & Roadmaps

### `POST /analysis`
Performs an AI gap analysis comparing a stored resume against a target role, generating skill gaps and a 90-day learning roadmap.
* **Method**: `POST`
* **Request Body**:
  ```json
  {
    "resume_id": "uuid-string",
    "job_description": "Machine Learning Engineer..."
  }
  ```
* **Example Response**:
  ```json
  {
    "id": "a1b2c3d4...",
    "similarity_score": 75.5,
    "skill_gaps": [
      {"skill": "PyTorch", "priority": "high", "reasoning": "Core to ML."}
    ],
    "learning_roadmap": {
      "weeks": [
        {"week": 1, "focus": "Deep Learning Basics", "resources": [...]}
      ]
    }
  }
  ```
* **Error Handling**: `404 Not Found` if `resume_id` does not exist.

### `GET /analysis/{id}`
Retrieves a previously generated analysis by UUID.
* **Method**: `GET`
* **Response Schema**: Same as `POST /analysis`.

---

## 5. Resume Studio

### `POST /studio/rewrite`
Optimizes a single resume bullet point for a target role using ATS keyword optimization.
* **Method**: `POST`
* **Request Body**:
  ```json
  {
    "original_bullet": "Made an API for the company.",
    "target_role": "Backend Developer",
    "tone": "professional"
  }
  ```
* **Example Response**:
  ```json
  {
    "rewritten_bullet": "Architected and deployed a scalable RESTful API...",
    "ats_keywords_added": ["RESTful", "scalable", "deployed"],
    "improvement_score": 90
  }
  ```

---

## 6. Interview Lab

### `POST /interview/questions`
Generates 5 tailored interview questions based on the candidate's resume gaps or weaknesses.
* **Method**: `POST`
* **Request Body**:
  ```json
  {
    "target_role": "Data Scientist",
    "interview_type": "technical",
    "context_data": "Candidate is missing PyTorch experience."
  }
  ```
* **Example Response**:
  ```json
  {
    "questions": [
      "Can you explain the difference between a tensor and an array?",
      "..."
    ]
  }
  ```

### `POST /interview/evaluate`
Evaluates a candidate's answer using the STAR method.
* **Method**: `POST`
* **Request Body**:
  ```json
  {
    "question": "Tell me about a time you failed.",
    "answer": "I missed a deadline once, but I fixed it."
  }
  ```
* **Example Response**:
  ```json
  {
    "score": 40,
    "feedback": "Your answer lacks the Action and Result components of the STAR method...",
    "suggested_answer": "In my previous role..."
  }
  ```

---

## 7. Executive Reporting

### `POST /report/generate`
Aggregates data from all platform features into a single Pydantic schema for the frontend.
* **Method**: `POST`
* **Request Body**: (Aggregation of candidate data, analysis data, studio data, and interview data).
* **Response**: A compiled JSON `ExecutiveCareerReport` object.

### `POST /report/download`
Converts a compiled Executive Report JSON object into a downloadable PDF.
* **Method**: `POST`
* **Request Body**: `ExecutiveCareerReport` (JSON)
* **Response Schema**: `application/pdf` binary stream.
* **Example Output**: A file prompt to download `career_report.pdf`.
* **Error Handling**: `500 Internal Server Error` if FPDF rendering fails.
