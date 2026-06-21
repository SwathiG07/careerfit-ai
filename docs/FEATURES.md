# Feature Documentation

This document outlines the core features of CareerFit AI, detailing their purpose, data flows, internal logic, and technical dependencies.

---

## 1. Resume Upload
* **Purpose**: To provide a secure, simple entry point for users to submit their professional history via a standard PDF.
* **Inputs**: Binary `.pdf` file (max 10MB), User Identity (Name, Email).
* **Outputs**: Temporarily saved physical file in the `/app/uploads` volume, preparing it for the parsing queue.
* **Internal Logic**: The FastAPI router validates the MIME type (`application/pdf`) and file size before streaming the chunks to the local disk asynchronously.
* **Dependencies**: `python-multipart` for handling form data, FastAPI file `UploadFile` class.

## 2. Resume Parsing
* **Purpose**: To convert unstructured, visually formatted PDF text into a highly structured JSON profile.
* **Inputs**: Path to the saved PDF file.
* **Outputs**: A Pydantic schema representing `skills`, `experience`, `education`, and `projects`.
* **Internal Logic**: 
  1. `PyMuPDF` reads the PDF and extracts raw text.
  2. The text is cleaned of null characters.
  3. The raw text is passed to Google Gemini 2.0 Flash with a strict `system_prompt` demanding a JSON response matching the `ResumeParsed` schema.
  4. The result is saved to the PostgreSQL `resumes` table.
* **Dependencies**: `PyMuPDF` (or `pdfplumber`), `google-generativeai` (Gemini SDK), `pydantic`.

## 3. Executive Dashboard
* **Purpose**: The central hub in the Streamlit UI where the user can view their overall ATS scores, profile summaries, and access all sub-tools.
* **Inputs**: The `parsed_data` from the active resume, plus any completed `analysis` data.
* **Outputs**: Visual metrics, radar charts, and score cards.
* **Internal Logic**: Uses `st.columns`, `st.metric`, and `plotly` to render data dynamically based on the Streamlit `st.session_state`.
* **Dependencies**: `streamlit`, `plotly`.

## 4. Smart Role Discovery
* **Purpose**: To recommend tech roles to a candidate based purely on their existing skill set, removing title bias.
* **Inputs**: The extracted list of technical skills from the candidate's resume.
* **Outputs**: A ranked list of Top 5 matching roles with similarity scores.
* **Internal Logic**:
  1. The skills list is flattened into a string.
  2. `SentenceTransformers` encodes the string into a 384-dimensional vector.
  3. ChromaDB executes a cosine-similarity search against 250+ pre-indexed roles.
  4. The results are normalized into a percentage score.
* **Dependencies**: `chromadb`, `sentence-transformers`, `all-MiniLM-L6-v2`.

## 5. Gap Analysis
* **Purpose**: To evaluate exactly what a candidate is missing to qualify for their chosen target role.
* **Inputs**: The parsed resume JSON + the text of the Target Role (or Job Description).
* **Outputs**: A categorized list of `skill_gaps` (High, Medium, Low priority) and `matched_skills`.
* **Internal Logic**: 
  Gemini is prompted to act as an expert technical recruiter. It compares the candidate's extracted skills against the industry standard requirements for the target role, explicitly defining why a skill is missing and its importance.
* **Dependencies**: `google-generativeai`.

## 6. Learning Roadmap
* **Purpose**: To translate the identified "Skill Gaps" into an actionable, timeline-based curriculum.
* **Inputs**: The `skill_gaps` generated from the Gap Analysis.
* **Outputs**: A 4-to-12 week schedule.
* **Internal Logic**: Gemini segments the missing skills into logical learning weeks (e.g., "Week 1: Fundamentals", "Week 2: Advanced Concepts").
* **Dependencies**: `google-generativeai`.

## 7. Resources Engine
* **Purpose**: To attach real, free learning materials to the AI-generated learning roadmap.
* **Inputs**: The "focus topic" for a given week on the roadmap.
* **Outputs**: Hyperlinks and titles of relevant YouTube tutorials.
* **Internal Logic**: Uses the `google-api-python-client` to execute queries against the YouTube Data API v3, filtering for high-quality, relevant tutorials for the specific tech skill.
* **Dependencies**: `google-api-python-client` (YouTube API).

## 8. Resume Studio
* **Purpose**: To help candidates rewrite their resume bullet points to better match the target role and pass ATS filters.
* **Inputs**: Original bullet point text, Target Role.
* **Outputs**: A rewritten bullet point featuring stronger action verbs and integrated keywords.
* **Internal Logic**: An interactive chat-like interface in Streamlit that calls a dedicated Gemini prompt. It enforces the "Google XYZ format" (Accomplished [X] as measured by [Y], by doing [Z]).
* **Dependencies**: `streamlit`, `google-generativeai`.

## 9. Interview Lab
* **Purpose**: To provide a safe, simulated environment to practice interview questions tailored to the candidate's specific weaknesses.
* **Inputs**: User's target role, identified skill gaps (for technical), or resume weaknesses (for behavioral).
* **Outputs**: Generated questions, and real-time evaluation scores (0-100) of the user's answers.
* **Internal Logic**: 
  1. *Generation*: Gemini formulates questions based on the exact topics the candidate is weakest in.
  2. *Evaluation*: When the user submits an answer, Gemini grades it based on technical accuracy or the behavioral STAR method (Situation, Task, Action, Result).
* **Dependencies**: `streamlit`, `google-generativeai`.

## 10. Executive Career Report
* **Purpose**: To aggregate all of the candidate's interactions, analyses, and roadmaps into a single cohesive data structure.
* **Inputs**: Session state data (Resume, Gap Analysis, Roadmap, Interview Scores, Studio rewrites).
* **Outputs**: `ExecutiveCareerReport` Pydantic model.
* **Internal Logic**: The `ExecutiveReportEngine` extracts data from various independent dictionaries and normalizes it into a unified schema, ensuring no null values break the PDF compiler.
* **Dependencies**: `pydantic`.

## 11. PDF Generation
* **Purpose**: To export the Executive Career Report into a professional, shareable, offline format.
* **Inputs**: `ExecutiveCareerReport` dictionary.
* **Outputs**: Binary `application/pdf` stream.
* **Internal Logic**: 
  Uses `fpdf2`. It programmatically draws the layout, handles page breaks automatically, and utilizes `multi_cell` combined with dynamic X-coordinate manipulation to render clean hanging-indent bullet points for long text wrapping.
* **Dependencies**: `fpdf2`.
