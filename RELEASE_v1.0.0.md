# Release Notes: CareerFit AI v1.0.0

**Release Title:** CareerFit AI v1.0.0 – AI-Powered Career Intelligence Platform

## Overview
We are thrilled to announce the official v1.0.0 release of CareerFit AI! This release transforms the standard, confusing career transition process into a highly structured, data-driven experience. Built entirely on a microservice architecture, CareerFit AI combines large language models with local semantic search to provide personalized career coaching at scale.

## Major Features
* **Intelligent Resume Parsing:** Deep extraction of unstructured PDF data into strict, database-ready JSON using Google Gemini 2.0 Flash.
* **Semantic Role Discovery:** Title-agnostic career matching. By leveraging `sentence-transformers` and ChromaDB, the platform matches a candidate's abilities against 200+ tech roles using cosine similarity.
* **AI Gap Analysis & Roadmap Generation:** Instantly identifies missing skills and generates a granular, 12-week upskilling curriculum.
* **Dynamic Resource Curation:** Automatically fetches the highest quality YouTube tutorials for the exact skills missing from the candidate's repertoire.
* **ATS Resume Studio:** Interactive tool to rewrite and optimize resume bullet points using the Google XYZ format.
* **Interview Lab:** Simulated technical and behavioral interview environments that score answers against the STAR method in real-time.
* **Executive PDF Export:** Compiles all analyses, roadmaps, and scores into a beautifully formatted, offline-ready PDF report.

## Technical Stack
* **Frontend:** Streamlit
* **Backend:** FastAPI (Async)
* **Database:** PostgreSQL via Asyncpg
* **Vector Store:** ChromaDB
* **Embeddings:** HuggingFace `all-MiniLM-L6-v2`
* **LLM:** Google Gemini 2.0 Flash API
* **External APIs:** YouTube Data API v3
* **Containerization:** Docker & Docker Compose

## Known Limitations
* **PDF Parsing Constraints:** Highly graphic or multi-column PDFs with complex layouts may occasionally result in missed text during extraction. Standard ATS-friendly layouts are recommended.
* **Cold Start Latency:** The initial generation of the 12-week learning roadmap and fetching of YouTube links can take 5-10 seconds due to sequential API calls.
* **Local Caching:** ChromaDB and the HuggingFace models are cached locally. On completely fresh Docker deployments on new machines, the initial container boot will take slightly longer as the 80MB embedding model is downloaded.
