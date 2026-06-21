# CareerFit AI - Executive Project Overview

## Project Vision
CareerFit AI aims to democratize career transitions and upskilling by providing an intelligent, personalized, and data-driven platform. We envision a world where anyone can seamlessly transition into a new tech role with a clear, actionable roadmap, eliminating the guesswork from career growth.

## Problem Statement
Job seekers and professionals looking to transition careers face significant challenges:
1. **The ATS Black Hole:** Applicants often don't know why their resumes fail Applicant Tracking Systems (ATS) filters.
2. **Skill Misalignment:** It's difficult to pinpoint exactly which technical and soft skills are missing for a target role.
3. **Overwhelming Resources:** The internet is flooded with learning materials, making it hard to find a structured, targeted curriculum.
4. **Interview Anxiety:** Candidates lack personalized, role-specific environments to practice technical and behavioral questions.

## Solution Overview
CareerFit AI is an end-to-end, AI-powered Resume Intelligence Platform that analyzes a candidate's existing resume against a specific target role. By leveraging advanced natural language processing (Google Gemini 2.0 Flash) and local semantic search (ChromaDB + SentenceTransformers), the platform extracts skills, identifies gaps, curates a 90-day learning roadmap using free YouTube resources, and generates professional PDF reports. 

The system goes a step further by providing an "Interview Lab" for simulated behavioral and technical prep, and a "Resume Studio" to actively rewrite and optimize resume bullet points.

## Key Features
* **Intelligent PDF Resume Parsing:** Automatically extracts deeply structured data (skills, experience, education, projects) from complex PDF formats.
* **Smart Role Discovery:** Utilizes vector similarity search (`all-MiniLM-L6-v2` in ChromaDB) to match candidate profiles against a curated catalog of 200+ tech roles.
* **Granular Skill Gap Analysis:** Gemini AI evaluates the extracted resume against the target role to pinpoint exactly what is missing and assigns priority levels (High/Medium/Low).
* **Personalized 90-Day Roadmap:** Generates a structured week-by-week upskilling plan, dynamically fetching real, high-quality YouTube tutorial links for missing skills.
* **Interactive Interview Lab:** Simulates real-world technical and behavioral interviews tailored specifically to the candidate's target role and identified weak areas.
* **ATS Resume Studio:** Recommends actionable rewrites for existing resume bullet points to maximize ATS keyword matches.
* **Executive PDF Career Reports:** Compiles the entire analysis into a beautifully formatted, downloadable PDF for offline reference.

## Business Value
* **For Candidates:** Saves hundreds of hours of research, provides immediate actionable feedback, and significantly increases interview conversion rates.
* **For EdTech/Coaching Businesses:** Scales personalized career coaching, allowing counselors to serve 10x more clients by automating the initial gap analysis and curriculum generation.
* **For Recruiters:** Acts as a technical screening assistant, instantly evaluating how closely a candidate aligns with a complex Job Description.

## User Journey
1. **Onboarding:** The user uploads their current resume (PDF) and enters their Target Role (e.g., "Machine Learning Engineer").
2. **Extraction & Matching:** CareerFit AI parses the PDF, calculates a similarity score against the target role using Vector Search, and visually displays ATS Readiness.
3. **Discovery:** The user reviews their *Skill Gaps* categorized by priority, helping them understand where they fall short.
4. **Action:** The user accesses the *Learning Roadmap* to find curated YouTube tutorials corresponding to their missing skills.
5. **Optimization:** In the *Resume Studio*, the user applies AI-driven suggestions to rewrite their experience bullet points.
6. **Preparation:** The user navigates to the *Interview Lab* to practice targeted questions to bridge their specific knowledge gaps.
7. **Export:** Finally, the user generates an *Executive Career Report* PDF, taking their personalized career strategy offline.
