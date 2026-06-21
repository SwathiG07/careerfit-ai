# Portfolio & Presentation Guide

This document contains copy-and-paste ready materials to help you present CareerFit AI on your resume, LinkedIn, GitHub, and in live interviews.

---

## 1. Resume Project Description
*(Add this under a "Projects" or "Experience" section)*

**CareerFit AI - Intelligent Career Transition Platform**
* **Tech Stack:** Python, FastAPI, Streamlit, PostgreSQL, ChromaDB, Docker, Google Gemini 2.0 Flash.
* Architected an end-to-end AI platform that parses PDF resumes, calculates vector-based skill similarities against 200+ tech roles, and generates personalized 90-day learning roadmaps.
* Engineered a semantic search engine using `sentence-transformers` and ChromaDB to match candidate profiles to optimal tech roles without title bias.
* Integrated Gemini API and YouTube Data API to automatically generate dynamic interview simulations and curate high-quality tutorial resources.
* Containerized the microservice architecture using Docker Compose, establishing robust asynchronous PostgreSQL database connections and localized vector storage.

---

## 2. LinkedIn Project Description

🚀 **Just launched CareerFit AI!** 🚀

I built an end-to-end AI platform designed to eliminate the guesswork from career transitions. CareerFit AI analyzes your PDF resume against a catalog of tech roles and tells you *exactly* what you need to learn. 

**What it does:**
🔹 Parses unstructured PDF resumes into structured JSON using LLMs.
🔹 Uses Vector Similarity Search (ChromaDB + SentenceTransformers) to match your current skills to 200+ real tech roles.
🔹 Generates a granular skill gap analysis and a personalized 90-day learning roadmap using Google Gemini.
🔹 Fetches real, high-quality YouTube tutorials for your missing skills.
🔹 Provides an interactive "Interview Lab" to practice behavioral and technical questions.

**How I built it:**
I architected the backend with **FastAPI** and **PostgreSQL (Asyncpg)**, keeping everything highly concurrent. The AI logic is powered by **Google Gemini 2.0 Flash**, and the UI is built entirely in **Streamlit**. The entire system is containerized with **Docker** for seamless deployment.

Check out the code here: [GitHub Link]

#AI #MachineLearning #Python #FastAPI #Docker #CareerGrowth #EdTech

---

## 3. GitHub Project Description (Repository 'About' section)

An AI-powered career transition platform. Extracts resume data, performs semantic role matching via ChromaDB, and generates personalized 90-day learning roadmaps with Gemini 2.0. Built with FastAPI, Streamlit, and Docker.

---

## 4. The Elevator Pitch (30 Seconds)
"I built CareerFit AI, an intelligent platform that helps people transition into tech. Instead of blindly applying for jobs, a user uploads their resume, and the system uses vector search to analyze their skills against 200 different roles. It then uses generative AI to pinpoint their exact skill gaps, builds a custom 12-week learning roadmap, and fetches the best YouTube tutorials to teach them those missing skills. It's essentially an automated career coach built with FastAPI, PostgreSQL, ChromaDB, and Google Gemini."

---

## 5. Technical Explanation (2 Minutes)
"CareerFit AI is a microservice application containerized with Docker. The frontend is built in Streamlit, which communicates via REST with a FastAPI backend. 

When a user uploads a PDF resume, I use PyMuPDF to extract the raw text, and then prompt Gemini 2.0 Flash to strictly output a JSON schema representing the candidate's skills and experience. I save that to an asynchronous PostgreSQL database. 

To help users find roles, I built a local semantic search engine. I take their extracted skills, pass them through a HuggingFace SentenceTransformer model to create a 384-dimensional vector, and query a local ChromaDB instance that holds embeddings for over 200 tech roles. This returns the roles mathematically closest to their current abilities.

Once they pick a target role, I run a gap analysis using Gemini to compare their resume against the industry requirements. It generates a roadmap and dynamically hits the YouTube Data API to find tutorials for the exact skills they are missing. Finally, I use FPDF to compile all this data into a downloadable Executive Career Report PDF."

---

## 6. Recruiter Explanation (Non-Technical)
"I built a web application called CareerFit AI. It’s a tool that helps job seekers figure out what tech job they are best suited for based on their current resume. They upload their resume, and the AI matches them to a job. Then, it tells them exactly what skills they are missing and gives them a week-by-week study plan with free YouTube videos to help them learn those skills. It even lets them practice interview questions. I built the entire thing from scratch, handling the database, the AI integration, and the user interface."
